"""Inspect the installed MPFB target names; synthetic runtime only."""
import importlib
import json
from pathlib import Path
import sys
import tomllib
import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from mpfb_target_inventory import inventory
packages=[k for k in bpy.context.preferences.addons.keys() if k.endswith(".mpfb") or k=="mpfb"]
assert len(packages)==1
package=packages[0]
mod=importlib.import_module(package)
manifest=tomllib.loads((Path(mod.__file__).parent/"blender_manifest.toml").read_text(encoding="utf-8"))
assert manifest["version"]=="2.0.18"
location=importlib.import_module(package+".services.locationservice").LocationService
r=inventory(location.get_mpfb_data("targets"))
assert any(p["a"]=="nose/nose-scale-horiz-decr.target.gz" and
           p["b"]=="nose/nose-scale-horiz-incr.target.gz" for p in r["pairs"]), "Previously verified pair missing"
print("MPFB_INVENTORY "+json.dumps({"version":manifest["version"],"targets":r["targets"],
    "directories":r["directories"],"pair_count":len(r["pairs"]),
    "head_name_hint_count":sum(p["head_name_hint"] for p in r["pairs"])},sort_keys=True))
for p in r["pairs"]:
    if p["head_name_hint"]:
        print("MPFB_CANDIDATE "+json.dumps(p,sort_keys=True))
