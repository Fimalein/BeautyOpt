"""Use pinned FaceFit solver with synthetic MPFB oracle and actual detected 2D points."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import numpy as np
import mediapipe as mp

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
for name in ("fixture","renders","model","solver"):
    p.add_argument("--"+name,type=Path,required=True)
args=p.parse_args()
helper=runpy.run_path(str(ROOT/"tools/photo_targets.py"))
assert hashlib.sha256(args.model.read_bytes()).hexdigest()==helper["EXPECTED_SHA256"]
f=runpy.run_path(str(ROOT/"tests/facefit_solver_benchmark.py"))["load_solver"](args.solver)
data=json.loads(args.fixture.read_text(encoding="utf-8"))
ids=np.array(data["ids"]);names=data["names"]
rest=np.array(data["rest"]);D=np.array(data["D"])
cases={c["case"]:c for c in data["cases"]}
assert set(cases)=={"neutral","mixed"} and rest.shape==(57,3) and D.shape==(57,3,12)
common=np.array(cases["neutral"]["visible"],bool)&np.array(cases["mixed"]["visible"],bool)
eligible=np.flatnonzero(common)
assert len(eligible)>=20
neutral=np.array(cases["neutral"]["pixels"])
# Preserve actual outer eye anchors when visible; otherwise use farthest visible pair.
eyes=[int(np.flatnonzero(ids==i)[0]) for i in (33,263)]
if all(common[eyes]):
    anchors=eyes
    normalizer="outer_eye_anchors"
else:
    candidates=neutral[eligible]
    diff=candidates[:,None,:]-candidates[None,:,:]
    a,b=np.unravel_index(np.argmax(np.sum(diff**2,axis=2)),(len(eligible),len(eligible)))
    anchors=[int(eligible[a]),int(eligible[b])]
    normalizer="visible_span_proxy"
hold=np.zeros(len(ids),bool)
hold[[i for j,i in enumerate(eligible) if j%5==0 and i not in anchors]]=True
train=common&~hold
assert train.sum()>=12 and hold.sum()>=3
# Only solver's internal indexing uses substitute IDs when anchors are unavailable.
train_indices=np.flatnonzero(train)
internal_ids=[33 if i==anchors[0] else 263 if i==anchors[1] else 1000+int(i) for i in train_indices]
f.set_index(internal_ids)
def model(mask):
    return f.LinearFaceModel({"rest":rest[mask].tolist(),"params":[{"name":n} for n in names],
        "deltas":{n:{"neg":[D[mask,:,2*i].tolist()],"pos":[D[mask,:,2*i+1].tolist()]} for i,n in enumerate(names)}})
m=model(train); full=model(np.ones(len(ids),bool))
weights=np.ones(int(train.sum()))
# Calibration from known neutral synthetic projection, used ONLY for true-geometry evaluation.
camera=f.umeyama2d(full.P0[train],neutral[train],weights)
projection_error=np.max(np.linalg.norm(f.apply(camera,full.P0[train])-neutral[train],axis=1))
assert projection_error<.05,"Unexpected camera convention"
options=mp.tasks.vision.FaceLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path=str(args.model),delegate=mp.tasks.BaseOptions.Delegate.CPU),
    running_mode=mp.tasks.vision.RunningMode.IMAGE,num_faces=2,
    min_face_detection_confidence=.7,min_face_presence_confidence=.7)
rows=[]; detected={}
with mp.tasks.vision.FaceLandmarker.create_from_options(options) as detector:
    for name in cases:
        image=mp.Image.create_from_file(str(args.renders/(name+"_0.png")))
        result=detector.detect(image)
        if len(result.face_landmarks)==1:
            pts=np.array([[q.x*image.width,q.y*image.height] for q in result.face_landmarks[0]])
            if pts.shape==(478,2) and np.isfinite(pts).all():detected[name]=pts[ids]
        print("IMAGE_FIT_DETECTION "+json.dumps({"case":name,"faces":len(result.face_landmarks),"usable":name in detected}))
def rms(x,y,mask,den):
    return float(100*np.sqrt(np.mean(np.sum((x[mask]-y[mask])**2,axis=1)))/den)
for name,c in cases.items():
    truth=np.array(c["truth"]);oracle=np.array(c["pixels"])
    den=float(np.linalg.norm(oracle[anchors[0]]-oracle[anchors[1]]))
    assert den>1
    true_base=f.apply(camera,full.P0)
    targets={"oracle":oracle}
    if name in detected:
        targets["detected"]=detected[name]
        # A neutral paired calibration diagnostic, not a deployable personal-photo method.
        if "neutral" in detected:
            targets["neutral_offset_diagnostic"]=detected[name]-detected["neutral"]+neutral
    for target_name,ref in targets.items():
        if np.linalg.norm(ref[anchors[0]]-ref[anchors[1]])<1:
            print("IMAGE_FIT_SKIP "+json.dumps({"case":name,"target":target_name,"reason":"degenerate_normalizer"}))
            continue
        for reg in (0.,.005,.02):
            vals,hist=f.solve(m,ref[train],weights,reg=reg,iters=100)
            v=np.array([vals[n] for n in names])
            assert np.isfinite(v).all() and np.max(np.abs(v))<=1
            applied=full.points2d(full.w_from_values(vals))
            aligned=f.apply(f.umeyama2d(applied[train],ref[train],weights),applied)
            base_aligned=f.apply(f.umeyama2d(full.P0[train],ref[train],weights),full.P0)
            geom=f.apply(camera,applied)
            row={"case":name,"target":target_name,"ridge":reg,"normalizer":normalizer,
                 "target_vs_oracle_train_pct":rms(ref,oracle,train,den),
                 "baseline_fit_train_pct":rms(base_aligned,ref,train,den),
                 "applied_fit_train_pct":rms(aligned,ref,train,den),
                 "applied_fit_holdout_pct":rms(aligned,ref,hold,den),
                 "baseline_geometry_holdout_pct":rms(true_base,oracle,hold,den),
                 "applied_geometry_holdout_pct":rms(geom,oracle,hold,den),
                 "max_signed_weight_error":float(np.max(np.abs(v-truth))),
                 "iterations":len(hist)}
            rows.append(row)
            print("IMAGE_FIT "+json.dumps(row,sort_keys=True,allow_nan=False))
print("IMAGE_FIT_SUMMARY "+json.dumps({"common_visible":int(common.sum()),"train":int(train.sum()),
    "holdout":int(hold.sum()),"normalizer":normalizer,"detected_images":len(detected),
    "runs":len(rows),"neutral_projection_max_px":float(projection_error),
    "real_photo_validation":False},sort_keys=True,allow_nan=False))
