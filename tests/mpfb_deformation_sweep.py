"""Synthetic installed-MPFB deformation sweep; no personal geometry or asset output."""
import importlib
import importlib.util
import json
import math
from pathlib import Path
import tomllib
import bpy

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
# All stems observed in inventory run 48690359422. Semantic labels are hypotheses.
# Axis 0 = local X, axis 2 = local Z; not anatomical landmarks.
CANDIDATES=[
    ("noseWidth","nose/nose-scale-horiz",0),
    ("noseLength","nose/nose-scale-vert",2),
    ("mouthWidth","mouth/mouth-scale-horiz",0),
    ("chinLength","chin/chin-height",2),
    ("faceWidth","head/head-scale-horiz",0),
    ("faceHeight","head/head-scale-vert",2),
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
        result=[v.co.copy() for v in mesh.vertices]
        assert all(math.isfinite(x) for v in result for x in v)
        return result
    finally:
        ev.to_mesh_clear()

def max_delta(a,b):
    return max((x-y).length for x,y in zip(a,b))

base=coords()
report=[]
for control,stem,axis in CANDIDATES:
    keys={}
    for direction,suffix in [("negative","decr"),("positive","incr")]:
        path=root/(stem+"-"+suffix+".target.gz")
        assert path.is_file(), str(path)
        keys[direction]=targets.load_target(obj,str(path),weight=0.0).name
    assert len(set(keys.values()))==2
    def sample(t):
        bridge.apply_weights(obj,{keys["negative"]:max(-t,0),keys["positive"]:max(t,0)})
        return coords()
    neutral=sample(0)
    assert max_delta(neutral,base)<1e-6, "Prior target did not reset or loading changed baseline"
    steps=(-1,-.5,0,.5,1)
    states=[sample(t) for t in steps]
    neg,pos=states[0],states[-1]
    affected=[i for i,(a,b,c) in enumerate(zip(neutral,neg,pos))
              if max((a-b).length,(a-c).length)>1e-8]
    assert affected, "Empty deformation"
    def spans(points):
        return [max(points[i][k] for i in affected)-min(points[i][k] for i in affected) for k in range(3)]
    metrics=[spans(s) for s in states]
    primary=[s[axis] for s in metrics]
    endpoints=[max_delta(neutral,s) for s in (neg,pos)]
    assert min(endpoints)>1e-8
    # Verify actual profile-to-shape-key bridge endpoint weights too.
    profile={"schemaVersion":3,"identity":{k:v[2] for k,v in bridge.SPECS.items()},"palette":{}}
    mapping={"schemaVersion":1,"parameters":{control:keys}}
    for value,expected in [(bridge.SPECS[control][0],neg),(bridge.SPECS[control][1],pos),(bridge.SPECS[control][2],neutral)]:
        profile["identity"][control]=value
        weights,_=bridge.plan_weights(profile,mapping)
        bridge.apply_weights(obj,weights)
        assert max_delta(coords(),expected)<1e-6
    reset=max_delta(coords(),base)
    assert reset<1e-6
    linear_error=max(max((states[j][i]-(neutral[i]+(end[i]-neutral[i])*.5)).length
                         for i in range(len(base))) for j,end in [(1,neg),(3,pos)])
    assert linear_error<1e-6, "Unexpected nonlinearity in relative shape key"
    tol=1e-8
    row={"control":control,"stem":stem,"axis":axis,"affected_vertices":len(affected),
         "steps":steps,"affected_local_spans_xyz":metrics,"endpoint_max_displacement":endpoints,
         "half_weight_max_residual":linear_error,"reset_max_displacement":reset,
         "strictly_increasing_primary_span":all(b-a>tol for a,b in zip(primary,primary[1:])),
         "status":"proxy_only_not_anatomically_validated"}
    report.append(row)
    print("MPFB_SWEEP "+json.dumps(row,sort_keys=True,allow_nan=False))
print("MPFB_SWEEP_SUMMARY "+json.dumps({"blender":bpy.app.version_string,"mpfb":manifest["version"],
    "vertices":len(base),"technical_passes":len(report),
    "increasing_proxy_count":sum(r["strictly_increasing_primary_span"] for r in report),
    "anatomically_validated":0},sort_keys=True))
