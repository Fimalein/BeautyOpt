"""Synthetic MPFB fixed-camera projection/visibility and render feasibility audit."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import runpy
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--correspondences",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
p.add_argument("--fit-fixture",type=Path,help="Temporary synthetic geometry/projection only")
args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
raw=args.correspondences.read_bytes()
assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="5db8c905ff9205bdb7bc80c0f5952741cdfa2b2c"
pairs=json.loads(raw)["pairs"]
ids=[q["mp"] for q in pairs]
vids=[q["vertex"] for q in pairs]
assert len(ids)==len(set(ids))==len(set(vids))==57
assert {33,263}<=set(ids)
args.output.mkdir(parents=True,exist_ok=False)
# Reuse the earlier tested neutral mesh and real deformation directions.
g=runpy.run_path(str(ROOT/"tests/mpfb_interaction_probe.py"))
obj=g["obj"]
assert all(0<=i<len(obj.data.vertices) for i in vids)
helper=obj.vertex_groups.get("HelperGeometry")
assert helper is not None,"Cannot establish helper exclusion"
excluded={v.index for v in obj.data.vertices if any(e.group==helper.index for e in v.groups)}
assert excluded and not set(vids)&excluded,"Mapped point in helper geometry"
faces=[tuple(f.vertices) for f in obj.data.polygons if not any(i in excluded for i in f.vertices)]
assert faces
surface_ids=set(i for face in faces for i in face)
assert set(vids)<=surface_ids,"Mapped point absent from retained surface"
scene=bpy.context.scene
for o in list(scene.objects):
    o.hide_render=True
camera_data=bpy.data.cameras.new("AuditCamera")
camera=bpy.data.objects.new("AuditCamera",camera_data)
scene.collection.objects.link(camera)
scene.camera=camera
camera_data.type="ORTHO"
camera_data.clip_start=.01
camera_data.clip_end=10
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=8
scene.render.resolution_x=scene.render.resolution_y=512
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.film_transparent=False
scene.world=bpy.data.worlds.new("AuditWorld")
scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.35,.35,.35,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value=.6
mat=bpy.data.materials.new("AuditClay")
mat.diffuse_color=(.65,.48,.39,1)
mat.use_nodes=True
mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.65,.48,.39,1)
base=g["base"].reshape(-1,3)
# Fixed neutral reference frame; no per-case camera reframing.
neutral_world=[obj.matrix_world@Vector(v) for v in base]
mapped=np.array([list(neutral_world[i]) for i in vids])
center=Vector((mapped.min(axis=0)+mapped.max(axis=0))/2)
span=max(float(np.ptp(mapped[:,0])),float(np.ptp(mapped[:,2])))
assert span>1e-6
camera_data.ortho_scale=span*1.65
for name,offset,power in [("Key",(-2,-3,3),200),("Fill",(2,-2,1),100)]:
    ld=bpy.data.lights.new(name,"AREA")
    ld.energy=power
    ld.shape="DISK"
    ld.size=2
    light=bpy.data.objects.new(name,ld)
    scene.collection.objects.link(light)
    light.location=center+Vector(offset)
    light.rotation_euler=(center-light.location).to_track_quat("-Z","Y").to_euler()

rows=[]
fit_cases=[]
cases=[("neutral",np.zeros(6)),("mixed",np.array([.3,-.4,.5,-.2,.6,-.35]))]
for case,truth in cases:
    w=np.column_stack([np.maximum(-truth,0),np.maximum(truth,0)]).ravel()
    points=base+g["sample"](w).reshape(-1,3)
    world=[obj.matrix_world@Vector(v) for v in points]
    mesh=bpy.data.meshes.new("AuditSurface")
    mesh.from_pydata(world,[],faces)
    mesh.update()
    surface=bpy.data.objects.new("AuditSurface",mesh)
    scene.collection.objects.link(surface)
    surface.data.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth=True
    bvh=BVHTree.FromPolygons(world,faces,all_triangles=False)
    for yaw in (-20,0,20):
        rad=math.radians(yaw)
        camera.location=center+Vector((3*math.sin(rad),-3*math.cos(rad),0))
        camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
        bpy.context.view_layer.update()
        forward=(center-camera.location).normalized()
        in_frame=visible=occluded=miss=0
        tol=span*.005
        projections=[]; visibility=[]
        for i in vids:
            point=world[i]
            ndc=world_to_camera_view(scene,camera,point)
            projections.append([float(ndc.x*512),float((1-ndc.y)*512)])
            visibility.append(False)
            if not (0<=ndc.x<=1 and 0<=ndc.y<=1 and camera_data.clip_start<=ndc.z<=camera_data.clip_end):
                continue
            in_frame+=1
            distance=(point-camera.location).dot(forward)
            origin=point-forward*distance
            # Ray starts on camera plane at same orthographic pixel.
            hit,_,_,depth=bvh.ray_cast(origin,forward,distance+tol)
            if hit is None:
                miss+=1
            elif abs(depth-distance)<=tol:
                visible+=1
                visibility[-1]=True
            else:
                occluded+=1
        assert visible+occluded+miss==in_frame
        if yaw==0 and args.fit_fixture:
            fit_cases.append({"case":case,"truth":truth.tolist(),"pixels":projections,"visible":visibility})
        path=args.output/(case+"_"+str(yaw)+".png")
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        assert path.is_file() and path.stat().st_size>0
        image=bpy.data.images.load(str(path),check_existing=False)
        assert tuple(image.size)==(512,512)
        bpy.data.images.remove(image)
        row={"case":case,"yaw_deg":yaw,"in_frame":in_frame,"visible_proxy":visible,
             "occluded_proxy":occluded,"ray_miss":miss,"out_of_frame":len(vids)-in_frame,
             "ray_tolerance_local":tol,"resolution":512,"render_bytes":path.stat().st_size}
        rows.append(row)
        print("MPFB_CAMERA "+json.dumps(row,sort_keys=True,allow_nan=False))
    bpy.data.objects.remove(surface,do_unlink=True)
    bpy.data.meshes.remove(mesh)
assert np.max(np.abs(g["sample"](np.zeros(12))))<1e-6
print("MPFB_CAMERA_SUMMARY "+json.dumps({"cases":len(cases),"renders":len(rows),
      "mapped_points":len(vids),"min_visible_proxy":min(r["visible_proxy"] for r in rows),
      "detector_executed":False,"anatomically_validated":False},sort_keys=True))

if args.fit_fixture:
    # Convert the exact mesh endpoints to the same world coordinate system as the camera.
    linear=np.array([list(row) for row in obj.matrix_world.to_3x3()],float)
    D=np.einsum("ij,njk->nik",linear,g["D"].reshape(-1,3,12)[vids])
    fixture={"ids":ids,"names":[v[0] for v in g["CANDIDATES"]],
             "rest":np.array([list(neutral_world[i]) for i in vids]).tolist(),
             "D":D.tolist(),"cases":fit_cases}
    with args.fit_fixture.open("x",encoding="utf-8") as out:
        json.dump(fixture,out,allow_nan=False)
