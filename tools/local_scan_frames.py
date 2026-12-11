"""Local CPU video-to-representative face surfaces, not multi-view reconstruction.

Uses OpenCV decode, public MediaPipe pose matrices, and the already tested
metric face surface extractor. No saved image frames or network calls.
"""
import argparse
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from local_photo_surface import create_detector,extract_surface
from scan_pose import relative_angles
from blender_shape_bridge import private_new

# Signed relative yaw/pitch; not anatomical left/right until camera convention tested.
BINS=(
    ("front",0,0,8,8),("yaw_pos20",20,0,9,12),("yaw_neg20",-20,0,9,12),
    ("yaw_pos35",35,0,7,12),("yaw_neg35",-35,0,7,12),
    ("pitch_pos15",0,15,12,7),("pitch_neg15",0,-15,12,7))
MAX_SECONDS=60
MAX_FRAMES=7200
MAX_BYTES=32*1024*1024
SAMPLE_HZ=5

def choose_bin(yaw,pitch):
    choices=[]
    for name,y,p,dy,dp in BINS:
        if abs(yaw-y)<=dy and abs(pitch-p)<=dp:
            choices.append((((yaw-y)/dy)**2+((pitch-p)/dp)**2,name))
    if not choices:return None
    return min(choices)

def quality(frame,landmarks):
    import cv2
    import numpy as np
    h,w=frame.shape[:2]
    p=np.asarray([(q.x,q.y,q.z) for q in landmarks],dtype=float)
    if p.shape!=(478,3) or not np.isfinite(p).all():return None
    xy=p[:468,:2]
    lo=xy.min(axis=0);hi=xy.max(axis=0)
    if np.any(lo<.01) or np.any(hi>.99):return None
    x0,y0=np.floor(lo*[w,h]).astype(int);x1,y1=np.ceil(hi*[w,h]).astype(int)
    if min(x1-x0,y1-y0)<100:return None
    mouth=np.linalg.norm((p[61,:2]-p[291,:2])*[w,h])
    if mouth<10 or np.linalg.norm((p[13,:2]-p[14,:2])*[w,h])/mouth>.12:return None
    gray=cv2.cvtColor(frame[y0:y1,x0:x1],cv2.COLOR_BGR2GRAY)
    gray=cv2.resize(gray,(160,160),interpolation=cv2.INTER_AREA)
    sharp=float(cv2.Laplacian(gray,cv2.CV_64F).var())
    if not math.isfinite(sharp) or sharp<10:return None
    return sharp

def collect(video,model):
    import cv2
    import mediapipe as mp
    import numpy as np
    if video.suffix.lower() not in (".webm",".mp4") or video.stat().st_size>MAX_BYTES:
        raise ValueError("Require trusted local WebM/MP4 <=32 MiB")
    cap=cv2.VideoCapture(str(video))
    selected={};reference=None;topology=None;decoded=0
    try:
        if not cap.isOpened():raise ValueError("Video decode failed")
        fps=float(cap.get(cv2.CAP_PROP_FPS))
        if not math.isfinite(fps) or not 1<=fps<=120:raise ValueError("Unsupported frame rate")
        # Metadata can be inaccurate; also enforce decoded-frame count and size.
        count=float(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if math.isfinite(count) and count>0 and count/fps>MAX_SECONDS+1:
            raise ValueError("Video exceeds duration limit")
        stride=max(1,round(fps/SAMPLE_HZ))
        with create_detector(model) as detector:
            while True:
                ok,frame=cap.read()
                if not ok:break
                decoded+=1
                if decoded>MAX_FRAMES or decoded/fps>MAX_SECONDS+1:
                    raise ValueError("Decoded frame limit exceeded")
                if frame.ndim!=3 or frame.shape[2]!=3 or min(frame.shape[:2])<256 or max(frame.shape[:2])>1920:
                    raise ValueError("Unsupported frame dimensions")
                if (decoded-1)%stride:continue
                image=mp.Image(image_format=mp.ImageFormat.SRGB,
                    data=np.ascontiguousarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)))
                result=detector.detect(image)
                if len(result.face_landmarks)!=1 or len(result.facial_transformation_matrixes)!=1:continue
                sharp=quality(frame,result.face_landmarks[0])
                if sharp is None:continue
                matrix=result.facial_transformation_matrixes[0]
                try:
                    if reference is None:
                        # The recording must begin facing forward; reject obvious off-axis reference.
                        y,p=relative_angles(matrix,np.eye(4))
                        if abs(y)>15 or abs(p)>25:continue
                        reference=matrix.copy()
                    yaw,pitch=relative_angles(matrix,reference)
                except ValueError:continue
                choice=choose_bin(yaw,pitch)
                if choice is None:continue
                distance,name=choice
                # Prefer target proximity; bounded sharpness is only a tie-breaking term.
                score=distance-.05*min(sharp/100,1)
                if name in selected and score>=selected[name][0]:continue
                n,v,f=extract_surface(detector,image)
                if n!=1:continue
                if topology is None:topology=f.copy()
                elif not np.array_equal(topology,f):raise ValueError("Inconsistent triangle topology")
                selected[name]=(score,(decoded-1)/fps,yaw,pitch,sharp,v)
    finally:cap.release()
    if "front" not in selected:raise ValueError("No acceptable frontal reference")
    names=[n for n,*_ in BINS if n in selected]
    # Preserve missing coverage; do not fabricate unobserved directions.
    return {
        "schema_version":np.array(1,dtype=np.int32),
        "directions":np.asarray(names,dtype="U16"),
        "vertices_cm":np.stack([selected[n][5] for n in names]),
        "faces":topology,
        "timestamp_s":np.asarray([selected[n][1] for n in names],dtype=np.float64),
        "relative_angles_deg":np.asarray([[selected[n][2],selected[n][3]] for n in names]),
        "sharpness_proxy":np.asarray([selected[n][4] for n in names])
    }

def main():
    import numpy as np
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("video","model","output"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    try:
        output=private_new(a.output,".npz")
        bundle=collect(a.video.resolve(strict=True),a.model.resolve(strict=True))
        with output.open("xb") as out:np.savez_compressed(out,**bundle)
    except (OSError,ValueError,RuntimeError):
        p.exit(1,"Video analysis failed. Check local video, frontal start, image quality and model setup.\n")
    print("Created private representative-surface bundle. Not a fused 3D model.")

if __name__=="__main__":main()
