"""Synthetic probe of the existing MediaPipe metric face geometry graph.

Version-specific Python packet access; not a stable public Tasks API.
No custom landmark triangulation or normalized-depth approximation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import numpy as np
import mediapipe as mp
from mediapipe.python import packet_creator, packet_getter

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--renders",type=Path,required=True)
p.add_argument("--model",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
args=p.parse_args()
assert mp.__version__=="0.10.21"
expected=runpy.run_path(str(ROOT/"tools/photo_targets.py"))["EXPECTED_SHA256"]
assert hashlib.sha256(args.model.read_bytes()).hexdigest()==expected
opts=mp.tasks.vision.FaceLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path=str(args.model),delegate=mp.tasks.BaseOptions.Delegate.CPU),
    running_mode=mp.tasks.vision.RunningMode.IMAGE,num_faces=2,
    min_face_detection_confidence=.7,min_face_presence_confidence=.7,
    output_facial_transformation_matrixes=True)
surfaces={}
topology=None
with mp.tasks.vision.FaceLandmarker.create_from_options(opts) as detector:
    for case in ("neutral","mixed"):
        for yaw in (-20,0,20):
            image=mp.Image.create_from_file(str(args.renders/(case+"_"+str(yaw)+".png")))
            rect=detector.convert_to_normalized_rect(None,image,roi_allowed=False)
            packets=detector._process_image_data({"image_in":packet_creator.create_image(image),
                "norm_rect_in":packet_creator.create_proto(rect.to_pb2())})
            packet=packets["face_geometry"]
            geometries=[] if packet.is_empty() else packet_getter.get_proto_list(packet)
            row={"case":case,"yaw_deg":yaw,"faces":len(geometries),"valid_surface":False}
            if len(geometries)==1:
                geometry=geometries[0]
                mesh=geometry.mesh
                assert mesh.vertex_type==0 and mesh.primitive_type==0
                raw=np.array(mesh.vertex_buffer,dtype=np.float32)
                indices=np.array(mesh.index_buffer,dtype=np.int32)
                assert raw.size==468*5 and indices.size%3==0
                v=raw.reshape(-1,5)[:,:3].copy()
                f=indices.reshape(-1,3)
                assert np.isfinite(raw).all() and len(f)>0 and f.min()>=0 and f.max()<len(v)
                assert not np.any((f[:,0]==f[:,1])|(f[:,0]==f[:,2])|(f[:,1]==f[:,2]))
                area=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)
                assert np.isfinite(area).all() and (area>0).all()
                if topology is None:topology=f.copy()
                else:assert np.array_equal(topology,f)
                surfaces[case,yaw]=v
                row.update(valid_surface=True,vertices=len(v),triangles=len(f))
                if case=="neutral" and yaw==0:
                    # Official metric convention uses centimeters and y up; convert to meters.
                    assert not args.output.exists()
                    np.savez(args.output,vertices=v*.01,faces=f)
            print("MP_SURFACE "+json.dumps(row,sort_keys=True))
def relative(a,b):
    # Mesh is already pose aligned by the upstream geometry pipeline.
    den=np.linalg.norm(b[33]-b[263])
    assert den>0
    return float(100*np.sqrt(np.mean(np.sum((a-b)**2,axis=1)))/den)
changes={}
for case in ("neutral","mixed"):
    if (case,0) in surfaces:
        for yaw in (-20,20):
            if (case,yaw) in surfaces:
                changes[case+"_"+str(yaw)]=relative(surfaces[case,yaw],surfaces[case,0])
print("MP_SURFACE_SUMMARY "+json.dumps({"usable":len(surfaces),"view_disagreement_pct_outer_eye":changes,
    "front_mesh_written":args.output.is_file(),"personal_photo":False,"absolute_accuracy_validated":False},
    sort_keys=True,allow_nan=False))
