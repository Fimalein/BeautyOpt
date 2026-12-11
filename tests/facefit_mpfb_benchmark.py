"""Evaluate the pinned external FaceFit solver on registered synthetic MPFB points."""
import argparse
import json
import math
from pathlib import Path
import runpy
import numpy as np

def run(f, data):
    ids=np.array(data["ids"])
    names=data["names"]
    rest=np.array(data["rest"])
    D=np.array(data["D"])
    # Fixed holdout by index, not chosen using outcome. Keep IOD anchors.
    hold=np.array([i%5==0 and x not in (33,263) for i,x in enumerate(ids)])
    train=~hold
    f.set_index(ids[train].tolist())
    def model(mask):
        return f.LinearFaceModel({"rest":rest[mask].tolist(),
          "params":[{"name":n} for n in names],
          "deltas":{n:{"neg":[D[mask,:,2*i].tolist()],"pos":[D[mask,:,2*i+1].tolist()]}
                    for i,n in enumerate(names)}})
    m=model(train); allm=model(np.ones(len(ids),bool))
    r=np.random.default_rng(421)
    def metrics(points,reference,iod):
        T=f.umeyama2d(points[train],reference[train],np.ones(train.sum()))
        err=np.linalg.norm(f.apply(T,points)-reference,axis=1)
        return [float(100*np.sqrt(np.mean(err[mask]**2))/iod) for mask in (train,hold)]
    rows=[]
    for i,case in enumerate(data["cases"]):
        truth=np.array(case["truth"])
        p=f.project(np.array(case["points"]))
        angle=.12
        R=np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]])
        clean=p@R.T*1000+np.array([300,250])
        iod=float(np.linalg.norm(clean[ids==33]-clean[ids==263]))
        # Noise only on fitting points. Evaluate heldout against clean points.
        noise=r.normal(size=clean.shape)*.005*iod
        noise[hold]=0
        for sigma in (0,1):
            ref=clean+sigma*noise
            before=metrics(allm.P0,ref,iod)
            for reg in (0.,.005,.02):
                vals,hist=f.solve(m,ref[train],np.ones(train.sum()),reg=reg,iters=100)
                v=np.array([vals[n] for n in names])
                after=metrics(allm.points2d(allm.w_from_values(vals)),ref,iod)
                row={"case":i,"noise_sigma_iod_pct":sigma*.5,"ridge":reg,
                     "baseline_train_rms_pct":before[0],"baseline_holdout_rms_pct":before[1],
                     "applied_train_rms_pct":after[0],"applied_holdout_rms_pct":after[1],
                     "internal_last_aligned_rms_pct":100*hist[-1],
                     "max_signed_weight_error":float(np.max(np.abs(v-truth))),"iterations":len(hist)}
                assert np.isfinite(list(row.values())).all()
                assert np.max(np.abs(v))<=1
                rows.append(row)
                print("FACEFIT_MPFB "+json.dumps(row,sort_keys=True,allow_nan=False))
    print("FACEFIT_MPFB_SUMMARY "+json.dumps({"cases":len(data["cases"]),"fit_points":int(train.sum()),"holdout_points":int(hold.sum()),"runs":len(rows),"real_photo_validation":False,"holdout_improved_count":sum(x["applied_holdout_rms_pct"]<x["baseline_holdout_rms_pct"] for x in rows),"worst_applied_holdout_pct":max(x["applied_holdout_rms_pct"] for x in rows)},sort_keys=True))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--solver",type=Path,required=True)
    p.add_argument("--fixture",type=Path,required=True)
    args=p.parse_args()
    helper=runpy.run_path(str(Path(__file__).with_name("facefit_solver_benchmark.py")))
    f=helper["load_solver"](args.solver)
    run(f,json.loads(args.fixture.read_text(encoding="utf-8")))
