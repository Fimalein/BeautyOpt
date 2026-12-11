"""Synthetic probe of the existing MediaPipe metric face geometry graph.

Version-specific Python packet access; not a stable public Tasks API.
No custom landmark triangulation or normalized-depth approximation.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
import mediapipe as mp

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from local_photo_surface import create_detector,extract_surface
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--renders",type=Path,required=True)
p.add_argument("--model",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
args=p.parse_args()
surfaces={}
topology=None
with create_detector(args.model) as detector:
    for case in ("neutral","mixed"):
        for yaw in (-20,0,20):
            image=mp.Image.create_from_file(str(args.renders/(case+"_"+str(yaw)+".png")))
            count,v,f=extract_surface(detector,image)
            row={"case":case,"yaw_deg":yaw,"faces":count,"valid_surface":False}
            if count==1:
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
