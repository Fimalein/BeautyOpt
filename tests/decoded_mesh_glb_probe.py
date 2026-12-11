"""Synthetic validation for generic decoded geometry exporter, no model assets."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from decoded_mesh_glb import load_mesh,export_mesh

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    v=np.array([[.2,.1,.4],[1.2,.1,.4],[.2,.8,.6],[.2,.1,1.4]],dtype=np.float32)
    f=np.array([[0,1,2],[0,3,1],[0,2,3],[1,3,2]],dtype=np.int32)
    good=root/"mesh.npz"
    np.savez(good,vertices=v,faces=f)
    vv,ff=load_mesh(good)
    assert np.array_equal(vv,v) and np.array_equal(ff,f)
    for i,(bad_v,bad_f) in enumerate([(v,[[0,1,4]]),(v,[[0,0,1]]),(v.astype(object),f),(v*float("nan"),f),(v,[[0.,1.,2.]])]):
        path=root/("bad"+str(i)+".npz")
        np.savez(path,vertices=bad_v,faces=bad_f)
        try:load_mesh(path)
        except ValueError:pass
        else:raise AssertionError("Invalid mesh accepted")
    coeff=root/"coefficients.npz"
    np.savez(coeff,identity=np.zeros(300),x=np.zeros(118))
    try:load_mesh(coeff)
    except ValueError:pass
    else:raise AssertionError("Coefficient archive accepted as geometry")
    output=root/"mesh.glb"
    export_mesh(vv,ff,output,"gltf-y-up")
    raw=output.read_bytes()
    magic,version,size,n,kind=struct.unpack_from("<5I",raw)
    assert magic==0x46546c67 and version==2 and size==len(raw) and kind==0x4e4f534a
    doc=json.loads(raw[20:20+n])
    assert len(doc["meshes"])==1 and not doc.get("extensionsUsed")
    acc=doc["accessors"][doc["meshes"][0]["primitives"][0]["attributes"]["POSITION"]]
    assert np.allclose(acc["min"],v.min(axis=0),atol=1e-6)
    assert np.allclose(acc["max"],v.max(axis=0),atol=1e-6)
    assert not any("uri" in b for b in doc["buffers"])
    print("DECODED_MESH_GLB: synthetic geometry export and coordinate bounds passed")
