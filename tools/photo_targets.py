"""Local-only experimental photo targets; no uploads or automatic downloads."""
import argparse
import hashlib
import json
import math
from pathlib import Path

# MediaPipe Face Mesh topology; coordinates converted to pixels before rotation.
INDICES = (10,152,33,133,159,145,362,263,386,374)
EXPECTED_SHA256 = "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"

def targets_from_landmarks(points, width, height):
    if len(points) != 478 or min(width,height) < 256:
        raise ValueError("Require 478 landmarks and image dimensions >= 256 px")
    p = {i:(float(points[i][0])*width,float(points[i][1])*height) for i in INDICES}
    if any(not math.isfinite(x) or not 0<=x<=width or not 0<=y<=height or not math.isfinite(y) for x,y in p.values()):
        raise ValueError("Nonfinite or cropped landmark")
    def sub(a,b): return (a[0]-b[0],a[1]-b[1])
    def norm(a): return math.hypot(*a)
    def dot(a,b): return a[0]*b[0]+a[1]*b[1]
    vertical=sub(p[152],p[10]); length=norm(vertical)
    if length < 120 or vertical[1]<=0:
        raise ValueError("Face too small or upside down")
    roll=math.degrees(math.atan2(vertical[0],vertical[1]))
    if abs(roll)>20: raise ValueError("Head roll exceeds provisional gate")
    uy=(vertical[0]/length,vertical[1]/length); ux=(uy[1],-uy[0])
    def local(i):
        q=sub(p[i],p[10]);return (dot(q,ux),dot(q,uy))
    p={i:local(i) for i in INDICES}
    # Screen-left and screen-right, not anatomical left and right.
    left=sub(p[133],p[33]); right=sub(p[263],p[362])
    wl,wr=norm(left),norm(right)
    if min(wl,wr)<15 or not .67<=wl/wr<=1.5 or left[0]<=0 or right[0]<=0 or p[362][0]<=p[133][0]:
        raise ValueError("Degenerate eyes or strong apparent asymmetry")
    def aperture(upper,lower,axis,w):
        dy=sub(p[lower],p[upper]);return dot(dy,(-axis[1]/w,axis[0]/w))/w
    al,ar=aperture(159,145,left,wl),aperture(386,374,right,wr)
    if not .08<=al<=.65 or not .08<=ar<=.65:
        raise ValueError("Eye opening outside provisional neutral-photo gate")
    tilt=(math.degrees(math.atan2(left[1],left[0]))-math.degrees(math.atan2(right[1],right[0])))/2
    gap=norm(sub(p[362],p[133]))/((wl+wr)/2)
    if not .25<=gap<=2.5 or abs(tilt)>30:
        raise ValueError("Eye spacing or tilt outside provisional gate")
    return {"schemaVersion":1,"source":"mediapipe-eye-proxy-v1",
            "targets":{"eyeGapRatio":gap,"eyeAperture":(al+ar)/2,"eyeTilt":tilt}}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image",type=Path,required=True)
    parser.add_argument("--model",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True,help="New JSON in private/; contains sensitive derived features")
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    private=(root/"private").resolve()
    output=args.output.resolve()
    if not output.is_relative_to(private) or output.suffix.lower()!=".json":
        parser.error("Output must be a new .json under repository private/")
    if output.exists(): parser.error("Refusing to overwrite output")
    if args.model.stat().st_size>20*1024*1024 or hashlib.sha256(args.model.read_bytes()).hexdigest()!=EXPECTED_SHA256:
        parser.error("Unexpected model SHA-256; only reviewed float16/1 candidate accepted")
    if args.image.stat().st_size>20*1024*1024:
        parser.error("Image exceeds 20 MiB")
    import mediapipe as mp
    from PIL import Image, ImageOps
    import numpy as np
    with Image.open(args.image) as src:
        if src.width*src.height>40_000_000: parser.error("Image exceeds 40 MP")
        rgb=np.ascontiguousarray(np.asarray(ImageOps.exif_transpose(src).convert("RGB")))
    image=mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb)
    options=mp.tasks.vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(args.model)),
        running_mode=mp.tasks.vision.RunningMode.IMAGE,num_faces=2,
        min_face_detection_confidence=.7,min_face_presence_confidence=.7)
    with mp.tasks.vision.FaceLandmarker.create_from_options(options) as detector:
        result=detector.detect(image)
    if len(result.face_landmarks)!=1: parser.error("Exactly one detected face is required")
    targets=targets_from_landmarks([(p.x,p.y) for p in result.face_landmarks[0]],image.width,image.height)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("x",encoding="utf-8") as f:
        json.dump(targets,f,indent=2,allow_nan=False)
    print("Created private targets JSON. Keep it local; no image or landmarks exported.")

if __name__=="__main__":
    main()
