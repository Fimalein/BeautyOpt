"""Export a temporary synthetic MPFB surface using Blender's standard glTF exporter."""
import argparse
import json
from pathlib import Path
import runpy
import sys
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--output",type=Path,required=True)
args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
assert args.output.suffix==".glb" and not args.output.exists()
g=runpy.run_path(str(ROOT/"tests/mpfb_interaction_probe.py"))
source=g["obj"]
base=g["base"].reshape(-1,3)
D=g["D"].reshape(-1,3,12)
helper=source.vertex_groups.get("HelperGeometry")
assert helper is not None
excluded={v.index for v in source.data.vertices if any(e.group==helper.index for e in v.groups)}
assert excluded
faces=[tuple(f.vertices) for f in source.data.polygons if not any(i in excluded for i in f.vertices)]
used=sorted({i for f in faces for i in f})
assert used and faces
mapping={old:new for new,old in enumerate(used)}
mesh=bpy.data.meshes.new("SyntheticAuditSurface")
mesh.from_pydata(base[used].tolist(),[],[tuple(mapping[i] for i in face) for face in faces])
mesh.update()
obj=bpy.data.objects.new("SyntheticAuditSurface",mesh)
bpy.context.scene.collection.objects.link(obj)
for f in mesh.polygons:
    f.use_smooth=True
obj.shape_key_add(name="Basis",from_mix=False)
names=[]
for i,(control,stem) in enumerate(g["CANDIDATES"]):
    for k,direction in enumerate(("negative","positive")):
        name=control+"_"+direction
        key=obj.shape_key_add(name=name,from_mix=False)
        delta=D[used,:,2*i+k]
        assert np.max(np.linalg.norm(delta,axis=1))>1e-8
        key.data.foreach_set("co",(base[used]+delta).astype(np.float32).ravel())
        key.value=0
        names.append(name)
assert len(names)==12
for o in bpy.context.selected_objects:
    o.select_set(False)
obj.select_set(True)
bpy.context.view_layer.objects.active=obj
bpy.context.view_layer.update()
result=bpy.ops.export_scene.gltf(filepath=str(args.output),export_format="GLB",
    use_selection=True,export_apply=False,export_morph=True,export_morph_normal=False,
    export_morph_tangent=False,export_animations=False,export_materials="NONE",export_yup=True)
assert "FINISHED" in result and args.output.is_file()
assert 0<args.output.stat().st_size<=40*1024*1024
print("MPFB_GLB_EXPORT "+json.dumps({"vertices_before_export":len(used),"polygons":len(faces),
      "morph_names":names,"bytes":args.output.stat().st_size,
      "synthetic":True,"personal_model":False},sort_keys=True))
