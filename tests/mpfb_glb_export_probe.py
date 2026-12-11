"""Exercise the actual local export helper on a disposable synthetic MPFB mesh."""
import argparse
import json
from pathlib import Path
import runpy
import sys
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from local_glb_export import export_mesh, prepare, NAMES, CONTROLS
from mpfb_starter import signed_weights
profile=dict.fromkeys(CONTROLS,0)
profile[CONTROLS[0]]=-.35
weights=signed_weights(profile)
assert weights[NAMES[0]]==.35 and weights[NAMES[1]]==0
for invalid in (True, float('nan'), 1.1):
    try:
        signed_weights({**profile, CONTROLS[0]:invalid})
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid signed profile accepted')
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--output",type=Path,required=True)
args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
g=runpy.run_path(str(ROOT/"tests/mpfb_interaction_probe.py"))
source=g["obj"]
mapping=dict(zip(NAMES,g["keys"]))
assert len(mapping)==12
# Exercise a nonzero exclusive initial state, and ensure preparing does not change source.
source.data.shape_keys.key_blocks[mapping[NAMES[0]]].value=.35
before={k.name:k.value for k in source.data.shape_keys.key_blocks}
obj=prepare(source,mapping)
assert abs(obj.data.shape_keys.key_blocks[NAMES[0]].value-.35)<1e-6
mesh=obj.data
bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)
assert before=={k.name:k.value for k in source.data.shape_keys.key_blocks}
# Reject ambiguous pairs without altering source.
source.data.shape_keys.key_blocks[mapping[NAMES[1]]].value=.2
try:
    prepare(source,mapping)
except ValueError as e:
    assert "Simultaneous" in str(e)
else:
    raise AssertionError("Expected simultaneous branch rejection")
g["sample"](np.zeros(12))
before={k.name:k.value for k in source.data.shape_keys.key_blocks}
export_mesh(source,mapping,args.output)
assert before=={k.name:k.value for k in source.data.shape_keys.key_blocks}
print("MPFB_LOCAL_GLB_EXPORT "+json.dumps({"bytes":args.output.stat().st_size,"morphs":12,
      "exclusive_initial_state_preserved":True,"ambiguous_pair_rejected":True,
      "source_weights_unchanged":True,"synthetic":True},sort_keys=True))
