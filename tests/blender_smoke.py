"""Run inside Blender only. Synthetic ellipsoid, no MPFB or human assets."""
import importlib.util
import math
import pathlib
import sys
import bpy
from mathutils import Vector

root=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("bridge",root/"tools/blender_shape_bridge.py")
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16)
obj=bpy.context.object
obj.name="SyntheticMorphFixture"
for v in obj.data.vertices:v.co.x*=.7;v.co.y*=.65;v.co.z*=1.0
basis=obj.shape_key_add(name="Basis")
for name,scale in [("narrow",.8),("wide",1.2)]:
    key=obj.shape_key_add(name=name)
    for i,v in enumerate(basis.data):
        key.data[i].co=v.co.copy()
        key.data[i].co.x*=scale
def width():
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get(); ev=obj.evaluated_get(deps)
    mesh=ev.to_mesh()
    try:return max(v.co.x for v in mesh.vertices)-min(v.co.x for v in mesh.vertices)
    finally:ev.to_mesh_clear()
p={"schemaVersion":3,"identity":{k:s[2] for k,s in b.SPECS.items()},"palette":{}}
mapping={"schemaVersion":1,"parameters":{"faceWidth":{"negative":"narrow","positive":"wide"}}}
w0=width();p["identity"]["faceWidth"]=120
weights,_=b.plan_weights(p,mapping);b.apply_weights(obj,weights)
assert math.isclose(width(),w0*1.2,rel_tol=1e-5)
p["identity"]["faceWidth"]=80;weights,_=b.plan_weights(p,mapping);b.apply_weights(obj,weights)
assert math.isclose(width(),w0*.8,rel_tol=1e-5)
# Fixed front and side camera; workbench CPU-friendly schematic render.
out=root/"synthetic-3d-preview";out.mkdir(exist_ok=True)
scene=bpy.context.scene
scene.render.engine="BLENDER_WORKBENCH"
scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.display.shading.light="STUDIO";scene.display.shading.color_type="SINGLE"
camera_data=bpy.data.cameras.new("Ortho")
camera=bpy.data.objects.new("Ortho",camera_data);scene.collection.objects.link(camera);scene.camera=camera
camera_data.type="ORTHO";camera_data.ortho_scale=2.8
for name,loc in [("front",(0,-5,0)),("side",(5,0,0))]:
    camera.location=loc;camera.rotation_euler=(-Vector(loc)).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(out/(name+".png"));bpy.ops.render.render(write_still=True)
    assert (out/(name+".png")).stat().st_size>0
print("Synthetic shape-key deformation and front/side render passed")
