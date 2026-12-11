"""Exercise a pinned external FaceFit solver on invented point sets only."""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np

EXPECTED_BLOB = "e868c85d53155c9779e687bb7c327d42de2b0357"

def load_solver(path):
    data = path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
    if blob != EXPECTED_BLOB:
        raise ValueError("Unexpected FaceFit solver bytes")
    spec = importlib.util.spec_from_file_location("external_facefit_solver", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def fixture(f):
    # Invented 2D points, not a face or MPFB landmarks. Construct orthogonal
    # directions outside the local translation/scale/rotation subspace.
    p = np.array([[-2,0],[2,0],[0,-2],[0,2],[-1,-1],[1,-1],[-1,1],[1,1]], float)
    p -= p.mean(axis=0)
    rot = np.column_stack([-p[:,1], p[:,0]])
    tangent = np.column_stack([np.tile([1.,0.],len(p)), np.tile([0.,1.],len(p)), p.ravel(), rot.ravel()])
    q, _ = np.linalg.qr(tangent)
    rng = np.random.default_rng(1729)
    raw = rng.normal(size=(p.size,2))
    u, _ = np.linalg.qr(raw-q@(q.T@raw))
    directions = [(0.8*u[:,i]).reshape(p.shape) for i in range(2)]
    def lift(x):
        return np.column_stack([x[:,0],np.zeros(len(x)),-x[:,1]]).tolist()
    model = f.LinearFaceModel({"rest":lift(p),"params":[{"name":"signed"}],
        "deltas":{"signed":{"pos":[lift(directions[0])],"neg":[lift(directions[1])]}}})
    # Use first two arbitrary points as a normalization baseline only.
    f.set_index([33,263,1,2,3,4,5,6])
    return model

def run(f):
    model=fixture(f)
    rows=[]
    cases=[("positive_only",[.7,0]),("negative_only",[0,.7]),
           ("both_branches_unreachable",[.7,.7]),("positive_with_structured_perturbation",[.7,.2])]
    for name,weights in cases:
        # Similarity transform makes camera alignment part of the exercise.
        reference=model.points2d(np.array(weights))
        angle=.17
        R=np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]])
        reference=reference@R.T*90+np.array([300,250])
        iod=float(np.linalg.norm(reference[0]-reference[1]))
        point_weights=np.ones(len(reference))
        for reg in (0.,.005,.02):
            vals,hist=f.solve(model,reference,point_weights,reg=reg,iters=100)
            applied=model.points2d(model.w_from_values(vals))
            before=f.landmark_error(model.P0,reference,point_weights,iod)["rms_iod_pct"]
            after=f.landmark_error(applied,reference,point_weights,iod)["rms_iod_pct"]
            row={"case":name,"regularization":reg,"returned_signed_value":vals["signed"],
                 "baseline_rms_iod_pct":before,"applied_rms_iod_pct":after,
                 "internal_last_aligned_residual_pct":100*hist[-1],"iterations":len(hist)}
            assert all(math.isfinite(float(v)) for k,v in row.items() if k!="case")
            assert -1<=vals["signed"]<=1
            rows.append(row)
            print("FACEFIT_SOLVER "+json.dumps(row,sort_keys=True,allow_nan=False))
    exact={r["case"]:r for r in rows if r["regularization"]==0}
    # A deliberately unreachable target is a diagnostic, not a realistic portrait.
    print("FACEFIT_SOLVER_SUMMARY "+json.dumps({
        "cases":len(cases),"runs":len(rows),
        "positive_recovery_abs_error":abs(exact["positive_only"]["returned_signed_value"]-.7),
        "negative_recovery_abs_error":abs(exact["negative_only"]["returned_signed_value"]+.7),
        "unreachable_internal_residual_pct":exact["both_branches_unreachable"]["internal_last_aligned_residual_pct"],
        "unreachable_applied_rms_pct":exact["both_branches_unreachable"]["applied_rms_iod_pct"],
        "real_face_validation":False},sort_keys=True,allow_nan=False))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solver",type=Path,required=True)
    run(load_solver(parser.parse_args().solver))
