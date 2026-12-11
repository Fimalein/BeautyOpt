"""Synthetic MPFB full-mesh interaction and known-sign inverse diagnostic."""
import importlib
import importlib.util
import itertools
import json
from pathlib import Path
import tomllib
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
packages=[k for k in bpy.context.preferences.addons.keys() if k.endswith(".mpfb") or k=="mpfb"]
assert len(packages)==1
package=packages[0]
mod=importlib.import_module(package)
manifest=tomllib.loads((Path(mod.__file__).parent/"blender_manifest.toml").read_text(encoding="utf-8"))
assert manifest["version"]=="2.0.18"
human=importlib.import_module(package+".services.humanservice").HumanService
targets=importlib.import_module(package+".services.targetservice").TargetService
location=importlib.import_module(package+".services.locationservice").LocationService
spec=importlib.util.spec_from_file_location("bridge",ROOT/"tools/blender_shape_bridge.py")
bridge=importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)
root=Path(location.get_mpfb_data("targets"))
CANDIDATES=[
 ("noseWidth","nose/nose-scale-horiz"),
 ("noseLength","nose/nose-scale-vert"),
 ("mouthWidth","mouth/mouth-scale-horiz"),
 ("chinLength","chin/chin-height"),
 ("faceWidth","head/head-scale-horiz"),
 ("faceHeight","head/head-scale-vert"),
]
obj=human.create_human()
assert obj.type=="MESH"
for modifier in list(obj.modifiers):
    obj.modifiers.remove(modifier)
def coords():
    bpy.context.view_layer.update()
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    try:
        assert len(mesh.vertices)==len(obj.data.vertices)
        flat=np.empty(3*len(mesh.vertices),dtype=np.float32)
        mesh.vertices.foreach_get("co",flat)
        assert np.isfinite(flat).all()
        return flat.astype(np.float64)
    finally:
        ev.to_mesh_clear()
base=coords()
keys=[]
for control,stem in CANDIDATES:
    pair=[]
    for suffix in ["decr","incr"]:
        path=root/(stem+"-"+suffix+".target.gz")
        assert path.is_file()
        pair.append(targets.load_target(obj,str(path),weight=0.0).name)
    keys.extend(pair)
assert len(set(keys))==12
assert np.max(np.abs(coords()-base))<1e-6

def sample(w):
    bridge.apply_weights(obj,dict(zip(keys,map(float,w))))
    return coords()-base

D=np.column_stack([sample(np.eye(12)[j]) for j in range(12)])
assert np.max(np.abs(sample(np.zeros(12))))<1e-6
norms=np.linalg.norm(D,axis=0)
assert np.all(norms>1e-8)
U=D/norms
supports=np.linalg.norm(D.reshape(-1,3,12),axis=1)>1e-8
for a,b in itertools.combinations(range(6),2):
    sa=supports[:,2*a:2*a+2].any(axis=1)
    sb=supports[:,2*b:2*b+2].any(axis=1)
    overlap=float(np.sum(sa&sb)/np.sum(sa|sb))
    cos=float(np.max(np.abs(U[:,2*a:2*a+2].T@U[:,2*b:2*b+2])))
    print("MPFB_INTERACTION "+json.dumps({"controls":[CANDIDATES[a][0],CANDIDATES[b][0]],
        "support_jaccard":overlap,"max_abs_endpoint_cosine":cos},allow_nan=False))
# Enumerate sign orthants for local piecewise-linear full-vertex model.
# Rank uses relative cutoff 1e-8, conditioning after column normalization.
ranks=[]; conditions=[]; raw_conditions=[]
for signs in itertools.product((0,1),repeat=6):
    ix=[2*i+s for i,s in enumerate(signs)]
    sv=np.linalg.svd(U[:,ix],compute_uv=False)
    raw=np.linalg.svd(D[:,ix],compute_uv=False)
    rank=int(np.sum(sv>sv[0]*1e-8))
    ranks.append(rank)
    if rank==6:
        conditions.append(float(sv[0]/sv[-1]))
        raw_conditions.append(float(raw[0]/raw[-1]))
# Exercise real simultaneous morphs, not just algebraic reconstruction.
# Sign orthant is known to solver; not a global inverse solver.
signs=(0,1,0,1,1,0)
ix=[2*i+s for i,s in enumerate(signs)]
truth=np.array([.2,.35,.5,.65,.8,.4])
w=np.zeros(12);w[ix]=truth
observed=sample(w)
predicted=D@w
superposition=float(np.max(np.abs(observed-predicted)))
assert superposition<1e-6
A=D[:,ix]
fit=np.linalg.lstsq(A,observed,rcond=1e-8)[0]
err=float(np.max(np.abs(fit-truth)))
# Report failure if rank deficiency makes recovery ambiguous, not a hard CI failure.
rng=np.random.default_rng(42)
noise=rng.normal(size=observed.shape)
noise*=.01*np.linalg.norm(observed)/np.linalg.norm(noise)
noisy=np.linalg.lstsq(A,observed+noise,rcond=1e-8)[0]
reset=float(np.max(np.abs(sample(np.zeros(12)))))
assert reset<1e-6
report={"blender":bpy.app.version_string,"mpfb":manifest["version"],"vertices":len(base)//3,
 "orthants":len(ranks),"full_rank_orthants":ranks.count(6),"min_rank":min(ranks),
 "max_normalized_condition":max(conditions,default=None),"max_raw_condition":max(raw_conditions,default=None),
 "simultaneous_max_coordinate_residual":superposition,
 "known_sign_recovery_max_weight_error":err,
 "known_sign_noisy_max_weight_error":float(np.max(np.abs(noisy-truth))),
 "noise_relative_l2":.01,"noisy_solution_inside_bounds":bool(np.all((noisy>=0)&(noisy<=1))),
 "reset_max_coordinate_error":reset,"anatomically_validated":0}
print("MPFB_INTERACTION_SUMMARY "+json.dumps(report,sort_keys=True,allow_nan=False))
