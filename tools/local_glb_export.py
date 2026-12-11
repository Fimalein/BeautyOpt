"""Local-only export of a trusted prepared mesh to a BeautyOpt GLB.

Original scene is not saved. Geometry only: no textures, rigs or animations.
"""
import argparse
import json
import math
from pathlib import Path
import sys
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from blender_shape_bridge import private_new, read_json

CONTROLS=("noseWidth","noseLength","mouthWidth","chinLength","faceWidth","faceHeight")
NAMES=tuple(n+"_"+s for n in CONTROLS for s in ("negative","positive"))

def positions(key):
    a=np.empty(len(key.data)*3,dtype=np.float32)
    key.data.foreach_get("co",a)
    a=a.reshape(-1,3).astype(np.float64)
    if not np.isfinite(a).all():raise ValueError("Nonfinite shape coordinates")
    return a

def prepare(source,mapping):
    if source.type!="MESH" or source.mode!="OBJECT" or source.library or source.data.library:
        raise ValueError("Require trusted local object-mode mesh")
    if len(source.modifiers) or source.animation_data or source.constraints:
        raise ValueError("Use a prepared copy with no modifiers, animation or constraints")
    data=source.data.shape_keys
    if not data or not data.use_relative or data.animation_data or data.library:
        raise ValueError("Require local unanimated relative shape keys")
    if not isinstance(mapping,dict) or set(mapping)!=set(NAMES):
        raise ValueError("Mapping must contain all 12 exact output names")
    if any(not isinstance(n,str) or not n for n in mapping.values()) or len(set(mapping.values()))!=12:
        raise ValueError("Require 12 distinct source names")
    blocks=data.key_blocks
    selected={}
    for name,src in mapping.items():
        key=blocks.get(src)
        if key is None or key==data.reference_key or key.mute or key.relative_key!=data.reference_key or key.vertex_group or not key.slider_min<=0<=1<=key.slider_max:
            raise ValueError("Unsupported mapped shape key")
        if not math.isfinite(key.value) or not 0<=key.value<=1:
            raise ValueError("Mapped weights must lie in [0,1]")
        selected[name]=key
    for n in CONTROLS:
        if selected[n+"_negative"].value>0 and selected[n+"_positive"].value>0:
            raise ValueError("Simultaneous positive and negative weights; resolve before export")
    basis=positions(data.reference_key)
    baked=basis.copy()
    selected_names=set(mapping.values())
    for key in blocks:
        if key==data.reference_key or key.name in selected_names or key.mute or key.value==0:continue
        if key.relative_key!=data.reference_key or key.vertex_group or not math.isfinite(key.value):
            raise ValueError("Cannot bake active non-Basis or masked shape key")
        baked+=(positions(key)-basis)*key.value
    helper=source.vertex_groups.get("HelperGeometry")
    excluded={v.index for v in source.data.vertices if helper and any(e.group==helper.index for e in v.groups)}
    faces=[tuple(f.vertices) for f in source.data.polygons if not any(i in excluded for i in f.vertices)]
    used=sorted({i for face in faces for i in face})
    if not used or not faces:raise ValueError("Empty export surface")
    # Verify reconstructed current geometry against Blender's evaluated mesh before export.
    expected=baked.copy()
    for key in selected.values():expected+=(positions(key)-basis)*key.value
    bpy.context.view_layer.update()
    ev=source.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.to_mesh()
    try:
        actual=np.empty(len(m.vertices)*3,dtype=np.float32)
        m.vertices.foreach_get("co",actual)
        if len(m.vertices)!=len(basis) or not np.allclose(actual.reshape(-1,3),expected,rtol=0,atol=2e-6):
            raise ValueError("Current geometry could not be reproduced")
    finally:ev.to_mesh_clear()
    index={old:new for new,old in enumerate(used)}
    mesh=bpy.data.meshes.new("BeautyOptSurface")
    mesh.from_pydata(baked[used].tolist(),[],[tuple(index[i] for i in face) for face in faces])
    mesh.update()
    obj=bpy.data.objects.new("BeautyOptSurface",mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world=source.matrix_world.copy()
    try:
        for f in mesh.polygons:f.use_smooth=True
        obj.shape_key_add(name="Basis",from_mix=False)
        for name,key in selected.items():
            k=obj.shape_key_add(name=name,from_mix=False)
            delta=(positions(key)-basis)[used]
            if not np.isfinite(delta).all() or np.max(np.abs(delta))<=1e-8:
                raise ValueError("Empty retained shape target")
            k.data.foreach_set("co",(baked[used]+delta).astype(np.float32).ravel())
            k.value=key.value
        return obj
    except Exception:
        bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)
        raise

def export_mesh(source,mapping,output):
    if output.exists() or output.suffix.lower()!=".glb":raise ValueError("Require new GLB path")
    previous=list(bpy.context.selected_objects)
    active=bpy.context.view_layer.objects.active
    obj=prepare(source,mapping)
    mesh=obj.data
    try:
        for o in bpy.context.selected_objects:o.select_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.context.view_layer.update()
        result=bpy.ops.export_scene.gltf(filepath=str(output),export_format="GLB",
            use_selection=True,export_apply=False,export_morph=True,export_morph_normal=False,
            export_morph_tangent=False,export_animations=False,export_materials="NONE",export_yup=True)
        if "FINISHED" not in result or not output.is_file() or not 0<output.stat().st_size<=40*1024*1024:
            raise ValueError("GLB export failed or exceeds viewer size limit")
    finally:
        bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)
        for o in previous:o.select_set(True)
        bpy.context.view_layer.objects.active=active

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--object",required=True)
    p.add_argument("--mapping",type=Path)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    source=bpy.data.objects.get(args.object)
    if source is None:p.error("Object not found")
    mapping=read_json(args.mapping) if args.mapping else {n:n for n in NAMES}
    output=private_new(args.output,".glb")
    export_mesh(source,mapping,output)
    print("Saved local private GLB. Original blend file not saved.")

if __name__=="__main__":main()
