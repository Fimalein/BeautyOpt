"""Convert trusted local decoded triangle geometry to GLB via Blender's exporter.
Not a reconstruction backend; upstream NPZ coefficients are not mesh arrays.
"""
import argparse
from pathlib import Path
import sys
import zipfile
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from blender_shape_bridge import private_new

def load_mesh(path):
    if path.stat().st_size>20*1024*1024:
        raise ValueError("NPZ too large")
    with zipfile.ZipFile(path) as z:
        info=z.infolist()
        if len(info)!=2 or {i.filename for i in info}!={"vertices.npy","faces.npy"} or sum(i.file_size for i in info)>20*1024*1024:
            raise ValueError("Require bounded vertices/faces NPZ")
    with np.load(path,allow_pickle=False) as data:
        v=data["vertices"];f=data["faces"]
    if v.ndim!=2 or v.shape[1]!=3 or not 3<=len(v)<=100000 or v.dtype.kind!="f" or not np.isfinite(v).all():
        raise ValueError("Invalid vertices")
    if f.ndim!=2 or f.shape[1]!=3 or not 1<=len(f)<=200000 or f.dtype.kind not in "iu" or np.min(f)<0 or np.max(f)>=len(v):
        raise ValueError("Invalid faces")
    if np.max(np.abs(v))>10000 or np.max(np.ptp(v,axis=0))<1e-8:
        raise ValueError("Invalid coordinate scale")
    if np.any((f[:,0]==f[:,1])|(f[:,0]==f[:,2])|(f[:,1]==f[:,2])):
        raise ValueError("Repeated vertex in triangle")
    v=v.astype(np.float32);f=f.astype(np.int32)
    cross=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    if not np.isfinite(cross).all() or np.any(np.linalg.norm(cross,axis=1)==0):
        raise ValueError("Degenerate triangle")
    return v,f

def export_mesh(v,f,output,axes):
    if axes=="gltf-y-up":
        # glTF (x,y,z) -> Blender (x,-z,y); standard exporter converts back.
        v=v[:,[0,2,1]].copy()
        v[:,1]*=-1
    elif axes!="blender-z-up":
        raise ValueError("Explicit coordinate convention required")
    mesh=bpy.data.meshes.new("DecodedSurface")
    mesh.from_pydata(v.tolist(),[],f.tolist())
    mesh.update()
    obj=bpy.data.objects.new("DecodedSurface",mesh)
    bpy.context.scene.collection.objects.link(obj)
    try:
        for poly in mesh.polygons:poly.use_smooth=True
        for o in bpy.context.selected_objects:o.select_set(False)
        obj.select_set(True);bpy.context.view_layer.objects.active=obj
        bpy.context.view_layer.update()
        result=bpy.ops.export_scene.gltf(filepath=str(output),export_format="GLB",
            use_selection=True,export_apply=False,export_animations=False,
            export_materials="NONE",export_yup=True)
        if "FINISHED" not in result or not output.is_file() or not 0<output.stat().st_size<=40*1024*1024:
            raise ValueError("GLB export failed or exceeds viewer size limit")
    finally:
        bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mesh",type=Path,required=True)
    p.add_argument("--axes",choices=("gltf-y-up","blender-z-up"),required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not bpy.app.background:p.error("Run in a fresh background Blender session")
    v,f=load_mesh(a.mesh)
    output=private_new(a.output,".glb")
    export_mesh(v,f,output,a.axes)
    print("Saved private decoded mesh GLB; geometry only.")

if __name__=="__main__":main()
