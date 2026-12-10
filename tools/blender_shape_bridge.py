"""Experimental local Blender bridge; requires trusted, prepared relative shape keys."""
import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Exactly the current BeautyOpt identity schema, not MPFB target names.
SPECS = {
    "faceWidth":(80,120,100),"faceHeight":(85,115,100),"jawWidth":(65,125,100),"chinLength":(80,120,100),
    "eyeSpacing":(85,115,100),"eyeWidth":(80,115,100),"eyeHeight":(65,135,100),"eyeTilt":(-12,12,0),
    "eyePosition":(-8,8,0),"browHeight":(75,125,100),"browArch":(0,100,40),"browWidth":(75,125,100),
    "noseWidth":(70,130,100),"noseLength":(80,120,100),"mouthWidth":(75,125,100),"lipHeight":(65,135,100),
    "mouthPosition":(-5,5,0),"lidCrease":(0,8,3),"lowerLid":(0,8,2),"irisSize":(65,135,100),
    "eyeAsymmetry":(-6,6,0),"browThickness":(1,6,3),"noseBridge":(0,100,35),"mouthCorner":(-5,5,0),
}
def read_json(path):
    if path.stat().st_size>65536: raise ValueError("JSON too large")
    return json.loads(path.read_text(encoding="utf-8"))

def plan_weights(profile,mapping):
    if not isinstance(profile,dict) or set(profile)!={"schemaVersion","identity","palette"} or profile["schemaVersion"]!=3:
        raise ValueError("Require BeautyOpt identity schema v3")
    identity=profile["identity"]
    if not isinstance(identity,dict) or set(identity)!=set(SPECS):
        raise ValueError("Invalid identity keys")
    for k,(lo,hi,neutral) in SPECS.items():
        if type(identity[k]) is not int or not lo<=identity[k]<=hi:
            raise ValueError("Invalid parameter "+k)
    if not isinstance(mapping,dict) or set(mapping)!={"schemaVersion","parameters"} or mapping["schemaVersion"]!=1:
        raise ValueError("Invalid mapping schema")
    items=mapping["parameters"]
    if not isinstance(items,dict) or not items or not set(items)<=set(SPECS):
        raise ValueError("Invalid mapping parameters")
    weights={}
    for k,pair in items.items():
        if not isinstance(pair,dict) or set(pair)!={"negative","positive"}:
            raise ValueError("Require explicit negative and positive keys")
        neg,pos=pair["negative"],pair["positive"]
        for name in (neg,pos):
            if not isinstance(name,str) or not name.strip() or name in weights or name=="Basis":
                raise ValueError("Missing, reused, or reserved shape key")
            weights[name]=0.0
        lo,hi,neutral=SPECS[k];v=identity[k]
        if v<neutral: weights[neg]=(neutral-v)/(neutral-lo)
        elif v>neutral: weights[pos]=(v-neutral)/(hi-neutral)
    return weights,sorted(set(SPECS)-set(items))

def apply_weights(obj,weights):
    if obj.type!="MESH" or not obj.data.shape_keys or obj.data.users!=1 or obj.data.library or obj.data.shape_keys.library or obj.library:
        raise ValueError("Require a local, unshared mesh with shape keys")
    data=obj.data.shape_keys
    if not data.use_relative or data.animation_data is not None:
        raise ValueError("Require relative, unanimated and undriven shape keys")
    keys=data.key_blocks
    # Validate all before mutating; require relative-to-Basis morphs.
    for name,value in weights.items():
        key=keys.get(name)
        if key is None or key==data.reference_key or key.relative_key!=data.reference_key or key.mute or not key.slider_min<=value<=key.slider_max or not math.isfinite(value):
            raise ValueError("Unusable shape key: "+name)
    for name,value in weights.items():keys[name].value=value
    obj.data.update()

def private_new(path,suffix):
    path=path.resolve(); private=(ROOT/"private").resolve()
    if not path.is_relative_to(private) or path.suffix.lower()!=suffix or path.exists():
        raise ValueError("Output must be a new "+suffix+" file under private/")
    path.parent.mkdir(parents=True,exist_ok=True)
    return path

def main():
    import bpy
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--object",required=True)
    parser.add_argument("--profile",type=Path)
    parser.add_argument("--mapping",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    obj=bpy.data.objects.get(args.object)
    if obj is None or obj.type!="MESH" or not obj.data.shape_keys:parser.error("No such mesh with shape keys")
    if args.profile is None and args.mapping is None and args.output is None:
        print(json.dumps({"shapeKeys":[{"name":k.name,"min":k.slider_min,"max":k.slider_max} for k in obj.data.shape_keys.key_blocks]},ensure_ascii=False))
        return
    if not all((args.profile,args.mapping,args.output)):parser.error("Specify profile, mapping and output together")
    output=private_new(args.output,".blend")
    weights,unmapped=plan_weights(read_json(args.profile),read_json(args.mapping))
    apply_weights(obj,weights)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(output),copy=True)
    print("Saved new private .blend copy. Unmapped parameters: "+", ".join(unmapped))

if __name__=="__main__":
    main()
