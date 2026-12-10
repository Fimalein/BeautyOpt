"""Probe installed MPFB with a synthetic base mesh, no private data or asset export."""
import importlib
import importlib.util
import json
import math
from pathlib import Path
import tomllib
import bpy

ROOT=Path(__file__).resolve().parents[1]
EXPECTED="2.0.18"
def service(package, module, symbol):
    return getattr(importlib.import_module(package+".services."+module),symbol)

assert bpy.app.version >= (4,2,0), "MPFB requires Blender >= 4.2"
packages=[k for k in bpy.context.preferences.addons.keys() if k.endswith(".mpfb") or k=="mpfb"]
assert len(packages)==1, "Enable exactly one MPFB extension first"
package=packages[0]
mod=importlib.import_module(package)
manifest=tomllib.loads((Path(mod.__file__).parent/"blender_manifest.toml").read_text(encoding="utf-8"))
assert manifest["version"]==EXPECTED, "Unexpected extension version; review before testing"
human=service(package,"humanservice","HumanService")
targets=service(package,"targetservice","TargetService")
location=service(package,"locationservice","LocationService")
spec=importlib.util.spec_from_file_location("bridge",ROOT/"tools/blender_shape_bridge.py")
bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)
# Create a new neutral human through the installed extension, not a personal model.
obj=human.create_human()
assert obj.type=="MESH" and len(obj.data.vertices)>0
root=Path(location.get_mpfb_data("targets"))
names={"negative":"nose-scale-horiz-decr","positive":"nose-scale-horiz-incr"}
files={k:root/"nose"/(v+".target.gz") for k,v in names.items()}
assert all(p.is_file() for p in files.values()), "Candidate pair missing in installed release"
keys={}
for direction,path in files.items():
    key=targets.load_target(obj,str(path),weight=0.0)
    keys[direction]=key.name
data=obj.data.shape_keys
basis=data.reference_key
affected=[i for i,b in enumerate(basis.data) if any((data.key_blocks[n].data[i].co-b.co).length>1e-8 for n in keys.values())]
assert affected, "No affected vertices"
# Measure the original basemesh topology, not subdivided or masked output.
# This object is a disposable synthetic fixture only.
for modifier in list(obj.modifiers):
    obj.modifiers.remove(modifier)
profile={"schemaVersion":3,"identity":{k:s[2] for k,s in bridge.SPECS.items()},"palette":{}}
mapping={"schemaVersion":1,"parameters":{"noseWidth":keys}}
def coords():
    bpy.context.view_layer.update()
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); mesh=ev.to_mesh()
    try:
        assert len(mesh.vertices)==len(basis.data), "Topology changed by modifiers"
        return [mesh.vertices[i].co.copy() for i in affected]
    finally:ev.to_mesh_clear()
def span(points):
    return max(v.x for v in points)-min(v.x for v in points)
def rms(a,b):
    return math.sqrt(sum((x-y).length_squared for x,y in zip(a,b))/len(a))
def apply(v):
    profile["identity"]["noseWidth"]=v
    weights,_=bridge.plan_weights(profile,mapping)
    bridge.apply_weights(obj,weights)
    return coords()
neutral=apply(100);narrow=apply(70);wide=apply(130);again=apply(100)
report={"blender":bpy.app.version_string,"mpfb":manifest["version"],"vertices":len(basis.data),"affected_vertices":len(affected),
        "candidate":names,"affected_span_local_x":{"negative":span(narrow),"neutral":span(neutral),"positive":span(wide)},
        "rms_displacement":{"negative":rms(narrow,neutral),"positive":rms(wide,neutral),"reset":rms(again,neutral)}}
assert report["rms_displacement"]["negative"]>1e-8 and report["rms_displacement"]["positive"]>1e-8
assert report["rms_displacement"]["reset"]<1e-6
# Local-x width of affected vertices is an engineering proxy, not anatomical nose width.
assert span(narrow)<span(neutral)<span(wide), "Candidate sign not supported by measured local-X span"
print("MPFB_PROBE "+json.dumps(report,sort_keys=True,allow_nan=False))
