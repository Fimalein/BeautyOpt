"""Synthetic-only MediaPipe inference probe, reusing the existing local photo proxy code."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import runpy
import time

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--renders",type=Path,required=True)
p.add_argument("--model",type=Path,required=True)
args=p.parse_args()
helper=runpy.run_path(str(ROOT/"tools/photo_targets.py"))
assert hashlib.sha256(args.model.read_bytes()).hexdigest()==helper["EXPECTED_SHA256"]
import mediapipe as mp
import numpy as np
options=mp.tasks.vision.FaceLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path=str(args.model),delegate=mp.tasks.BaseOptions.Delegate.CPU),
    running_mode=mp.tasks.vision.RunningMode.IMAGE,num_faces=2,
    min_face_detection_confidence=.7,min_face_presence_confidence=.7)
rows=[]
with mp.tasks.vision.FaceLandmarker.create_from_options(options) as detector:
    for case in ("neutral","mixed"):
        for yaw in (-20,0,20):
            image=mp.Image.create_from_file(str(args.renders/(case+"_"+str(yaw)+".png")))
            t=time.monotonic()
            result=detector.detect(image)
            elapsed=time.monotonic()-t
            row={"case":case,"yaw_deg":yaw,"faces":len(result.face_landmarks),"seconds":elapsed,
                 "finite_478":False,"frontal_proxy_gate":None}
            if len(result.face_landmarks)==1:
                points=np.array([[v.x,v.y,v.z] for v in result.face_landmarks[0]])
                row["finite_478"]=bool(points.shape==(478,3) and np.isfinite(points).all())
                if row["finite_478"]:
                    again=detector.detect(image)
                    if len(again.face_landmarks)==1:
                        second=np.array([[v.x,v.y,v.z] for v in again.face_landmarks[0]])
                        if second.shape==points.shape and np.isfinite(second).all():
                            row["repeat_max_abs_normalized"]=float(np.max(np.abs(second-points)))
                    if yaw==0:
                        try:
                            helper["targets_from_landmarks"](points[:,:2],image.width,image.height)
                            row["frontal_proxy_gate"]=True
                        except ValueError:
                            row["frontal_proxy_gate"]=False
            rows.append(row)
            print("SYNTHETIC_LANDMARKER "+json.dumps(row,sort_keys=True,allow_nan=False))
print("SYNTHETIC_LANDMARKER_SUMMARY "+json.dumps({"images":len(rows),
    "single_face_finite_count":sum(r["finite_478"] for r in rows),
    "frontal_proxy_gate_pass":sum(r["frontal_proxy_gate"] is True for r in rows),
    "mediapipe":mp.__version__,"real_photo_validation":False,"fit_executed":False},sort_keys=True))
# Detection failure is an experimental outcome, not a CI infrastructure failure.
