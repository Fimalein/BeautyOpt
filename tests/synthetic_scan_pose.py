"""Check public MediaPipe pose matrices against the existing synthetic camera views."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from scan_pose import relative_angles
from local_photo_surface import create_detector,read_image
p=argparse.ArgumentParser()
p.add_argument("--renders",type=Path,required=True)
p.add_argument("--model",type=Path,required=True)
a=p.parse_args()
for bad in (np.zeros((4,4)),np.diag([1,1,-1,1]),np.diag([2,1,1,1])):
    try:relative_angles(bad,np.eye(4))
    except ValueError:pass
    else:raise AssertionError("Invalid transform accepted")
assert np.allclose(relative_angles(np.diag([2,2,2,1]),np.eye(4)),[0,0])
with create_detector(a.model) as detector:
    for case in ("neutral","mixed"):
        matrices={}
        for yaw in (-20,0,20):
            result=detector.detect(read_image(a.renders/(case+"_"+str(yaw)+".png")))
            assert len(result.face_landmarks)==len(result.facial_transformation_matrixes)==1
            matrices[yaw]=result.facial_transformation_matrixes[0]
        rows=[]
        for yaw,m in matrices.items():
            y,pitch=relative_angles(m,matrices[0])
            rows.append({"camera_yaw_deg":yaw,"relative_yaw_deg":y,"relative_pitch_deg":pitch})
        # Diagnostic gate: distinguish the two side views, not calibrated angle accuracy.
        side=[r["relative_yaw_deg"] for r in rows if r["camera_yaw_deg"]]
        assert side[0]*side[1]<0 and all(8<=abs(y)<=40 for y in side)
        print("SCAN_POSE "+json.dumps({"case":case,"rows":rows,"synthetic_only":True},allow_nan=False))
