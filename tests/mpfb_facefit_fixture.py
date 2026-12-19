"""Create disposable synthetic MPFB point fixture using pinned upstream correspondences."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--correspondences",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
raw=args.correspondences.read_bytes()
assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="5db8c905ff9205bdb7bc80c0f5952741cdfa2b2c"
pairs=json.loads(raw)["pairs"]
ids=[p["mp"] for p in pairs]
vertices=[p["vertex"] for p in pairs]
assert len(ids)==len(set(ids))==len(set(vertices))==57 and {33,263}<=set(ids)
# Reuse previously tested real MPFB fixture setup and deformation diagnostics.
g=runpy.run_path(str(ROOT/"tests/mpfb_interaction_probe.py"))
base=g["base"].reshape(-1,3)
D=g["D"].reshape(-1,3,12)
assert all(type(v) is int and 0<=v<len(base) for v in vertices)
names=[c[0] for c in g["CANDIDATES"]]
truths=[
 [0,0,0,0,0,0],
 [.3,-.4,.5,-.2,.6,-.35],
 [-.7,.5,-.3,.65,-.4,.25],
 [.75,.6,-.6,-.55,.7,.7],
]
cases=[]
for truth in truths:
    truth=np.array(truth)
    w=np.column_stack([np.maximum(-truth,0),np.maximum(truth,0)]).ravel()
    delta=g["sample"](w).reshape(-1,3)
    assert np.max(np.abs(delta-np.einsum("ijk,k->ij",D,w)))<1e-6
    cases.append({"truth":truth.tolist(),"points":(base+delta)[vertices].tolist()})
assert np.max(np.abs(g["sample"](np.zeros(12))))<1e-6
data={"ids":ids,"names":names,"rest":base[vertices].tolist(),"D":D[vertices].tolist(),"cases":cases}
with args.output.open("x",encoding="utf-8") as out:
    json.dump(data,out,allow_nan=False)
print("SYNTHETIC_FIXTURE_CREATED",len(cases),len(ids))
