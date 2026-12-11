"""Create an editable starter GLB with installed MPFB, entirely locally.

Use a fresh Blender background session, never an existing personal scene.
No photo fitting, model download, or automatic installation.
"""
import argparse
import importlib
import math
from pathlib import Path
import sys
import tomllib
import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from blender_shape_bridge import apply_weights,private_new,read_json
from local_glb_export import export_mesh,CONTROLS,NAMES

STEMS={
    "noseWidth":"nose/nose-scale-horiz",
    "noseLength":"nose/nose-scale-vert",
    "mouthWidth":"mouth/mouth-scale-horiz",
    "chinLength":"chin/chin-height",
    "faceWidth":"head/head-scale-horiz",
    "faceHeight":"head/head-scale-vert",
}

def signed_weights(profile):
    if not isinstance(profile,dict) or set(profile)!=set(CONTROLS):
        raise ValueError("Require exactly six signed controls")
    result={}
    for name in CONTROLS:
        v=profile[name]
        if type(v) not in (float,int) or not math.isfinite(v) or not -1<=v<=1:
            raise ValueError("Signed controls must be finite numbers in [-1,1]")
        result[name+"_negative"]=max(-v,0)
        result[name+"_positive"]=max(v,0)
    return result

def create_starter(profile):
    weights=signed_weights(profile)
    packages=[k for k in bpy.context.preferences.addons.keys() if k.endswith(".mpfb") or k=="mpfb"]
    if len(packages)!=1:
        raise ValueError("Install and enable exactly one MPFB 2.0.18 extension first")
    package=packages[0]
    mod=importlib.import_module(package)
    manifest=tomllib.loads((Path(mod.__file__).parent/"blender_manifest.toml").read_text(encoding="utf-8"))
    if manifest["version"]!="2.0.18":
        raise ValueError("Only tested MPFB 2.0.18 is supported by this starter")
    human=importlib.import_module(package+".services.humanservice").HumanService
    targets=importlib.import_module(package+".services.targetservice").TargetService
    location=importlib.import_module(package+".services.locationservice").LocationService
    root=Path(location.get_mpfb_data("targets"))
    paths={name+"_"+sign:root/(stem+"-"+suffix+".target.gz")
          for name,stem in STEMS.items() for sign,suffix in (("negative","decr"),("positive","incr"))}
    if set(paths)!=set(NAMES) or not all(p.is_file() for p in paths.values()):
        raise ValueError("Required MPFB target data unavailable")
    source=human.create_human()
    if source.type!="MESH" or len(source.data.vertices)!=19158:
        raise ValueError("Unexpected MPFB topology")
    for modifier in list(source.modifiers):
        source.modifiers.remove(modifier)
    mapping={name:targets.load_target(source,str(paths[name]),weight=0.0).name for name in NAMES}
    if len(set(mapping.values()))!=12:raise ValueError("Unexpected duplicate shape keys")
    apply_weights(source,{mapping[name]:v for name,v in weights.items()})
    bpy.context.view_layer.update()
    return source,mapping

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile",type=Path,help="Optional local six-control JSON; default all zero")
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not bpy.app.background:p.error("Run only in a fresh background Blender session")
    profile=read_json(args.profile) if args.profile else dict.fromkeys(CONTROLS,0)
    output=private_new(args.output,".glb")
    source,mapping=create_starter(profile)
    export_mesh(source,mapping,output)
    print("Created private editable MPFB starter GLB. No source scene saved.")

if __name__=="__main__":main()
