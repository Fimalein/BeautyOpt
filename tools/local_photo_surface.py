"""Experimental CPU photo-to-face-surface CLI using existing MediaPipe and Trimesh or Blender.
No downloads, hosted inference, or full-head identity reconstruction.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from photo_targets import EXPECTED_SHA256
from blender_shape_bridge import private_new

def create_detector(model):
    import mediapipe as mp
    if mp.__version__!="0.10.21":
        raise ValueError("Require MediaPipe 0.10.21 for the reviewed internal API")
    if model.stat().st_size>20*1024*1024 or hashlib.sha256(model.read_bytes()).hexdigest()!=EXPECTED_SHA256:
        raise ValueError("Unexpected model checksum")
    options=mp.tasks.vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model),delegate=mp.tasks.BaseOptions.Delegate.CPU),
        running_mode=mp.tasks.vision.RunningMode.IMAGE,num_faces=2,
        min_face_detection_confidence=.7,min_face_presence_confidence=.7,
        output_facial_transformation_matrixes=True)
    return mp.tasks.vision.FaceLandmarker.create_from_options(options)

def extract_surface(detector,image):
    import numpy as np
    from mediapipe.python import packet_creator,packet_getter
    rect=detector.convert_to_normalized_rect(None,image,roi_allowed=False)
    packets=detector._process_image_data({"image_in":packet_creator.create_image(image),
        "norm_rect_in":packet_creator.create_proto(rect.to_pb2())})
    packet=packets["face_geometry"]
    geometries=[] if packet.is_empty() else packet_getter.get_proto_list(packet)
    if len(geometries)!=1:
        return len(geometries),None,None
    mesh=geometries[0].mesh
    raw=np.asarray(mesh.vertex_buffer,dtype=np.float32)
    indices=np.asarray(mesh.index_buffer,dtype=np.int64)
    if mesh.vertex_type!=0 or mesh.primitive_type!=0 or raw.size!=468*5 or indices.size!=898*3:
        raise ValueError("Unexpected face mesh format")
    v=raw.reshape(-1,5)[:,:3].copy()
    f=indices.reshape(-1,3)
    if not np.isfinite(raw).all() or f.min()<0 or f.max()>=len(v):
        raise ValueError("Invalid mesh values")
    if np.any((f[:,0]==f[:,1])|(f[:,0]==f[:,2])|(f[:,1]==f[:,2])):
        raise ValueError("Repeated triangle vertex")
    area=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)
    if not np.isfinite(area).all() or not (area>0).all():
        raise ValueError("Degenerate face mesh")
    return 1,v,f.astype(np.int32)

def read_image(path):
    import mediapipe as mp
    import numpy as np
    from PIL import Image,ImageOps
    if path.stat().st_size>20*1024*1024:raise ValueError("Image exceeds 20 MiB")
    with Image.open(path) as src:
        if src.format not in ("JPEG","PNG") or src.width*src.height>40_000_000 or min(src.size)<256 or getattr(src,"n_frames",1)!=1:
            raise ValueError("Require single JPEG/PNG, dimensions >=256 and <=40 MP")
        rgb=np.ascontiguousarray(np.asarray(ImageOps.exif_transpose(src).convert("RGB")))
    return mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb)

def export_trimesh(v,f,output):
    import trimesh
    import numpy as np
    if trimesh.__version__!="4.6.8":
        raise ValueError("Require reviewed Trimesh 4.6.8")
    # Metric face geometry already follows Y-up; convert centimeters to meters.
    mesh=trimesh.Trimesh(vertices=np.asarray(v,dtype=np.float32)*.01,
                         faces=f,process=False)
    # Preserve source triangle indexing. No repair, smoothing or rescaling.
    payload=trimesh.exchange.gltf.export_glb(mesh,include_normals=False)
    if not 20<=len(payload)<=40*1024*1024 or struct.unpack_from("<III",payload)!=(0x46546c67,2,len(payload)):
        raise ValueError("Invalid exported GLB")
    with output.open("xb") as dst:
        dst.write(payload)

def convert(image_path,model,blender,output):
    import numpy as np
    if blender is not None and not blender.is_file():raise ValueError("Specify trusted installed Blender executable")
    with create_detector(model) as detector:
        count,v,f=extract_surface(detector,read_image(image_path))
    if count!=1:raise ValueError("Exactly one detected face required")
    if blender is None:
        export_trimesh(v,f,output)
        print("Created private face-surface GLB (Trimesh, geometry only).")
        return
    private=(ROOT/"private").resolve()
    # Reuse existing exporter. Temporary NPZ and GLB never leave private/.
    with tempfile.TemporaryDirectory(prefix="photo-surface-",dir=private) as tmp:
        temp=Path(tmp)
        mesh=temp/"surface.npz";glb=temp/"surface.glb"
        np.savez(mesh,vertices=v*.01,faces=f)
        command=[str(blender),"--background","--factory-startup","--offline-mode",
                 "--disable-autoexec","--python-exit-code","1","--python",
                 str(ROOT/"tools/decoded_mesh_glb.py"),"--","--mesh",str(mesh),
                 "--axes","gltf-y-up","--output",str(glb)]
        result=subprocess.run(command,cwd=ROOT,stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL,timeout=180)
        if result.returncode or not glb.is_file() or not 20<=glb.stat().st_size<=40*1024*1024:
            raise ValueError("Blender GLB conversion failed")
        with glb.open("rb") as src:
            magic,version,size=struct.unpack("<III",src.read(12))
            if (magic,version,size)!=(0x46546c67,2,glb.stat().st_size):
                raise ValueError("Invalid exported GLB header")
            src.seek(0)
            with output.open("xb") as dst:
                shutil.copyfileobj(src,dst)
    print("Created private face-surface GLB (468 vertices before export, geometry only).")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("image","model","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--blender",type=Path,help="Optional legacy Blender exporter; default Trimesh")
    a=p.parse_args()
    try:
        output=private_new(a.output,".glb")
        convert(a.image.resolve(strict=True),a.model.resolve(strict=True),a.blender.resolve(strict=True) if a.blender else None,output)
    except (ValueError,OSError,RuntimeError,subprocess.SubprocessError):
        p.exit(1,"Photo surface conversion failed. Check image, model checksum, pinned dependencies, exporter and output path.\n")
if __name__=="__main__":main()
