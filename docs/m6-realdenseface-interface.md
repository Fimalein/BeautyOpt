# RealDenseFace interface and local mesh interchange (Issue #45)

Source review at exact revision https://github.com/LinzhouLi/RealDenseFace/tree/7d855a29931c95cc9016f75d49cead60adbcf0a3 . MIT source LICENSE (blob e0cb4ad18003962fa9d5d67b2cacce620030c7bf). Inspected README, requirements, fit_single_image.py, track_video_offline.py, tracker/fitting/gn_flame_optimizer.py, common/config.py, common/types.py, common/fix_chumpy.py, tracker/inference/realdenseface_inferencer.py, visualization/visualizer.py and CUDA extension setup.py. Partial review only; no execution or weight acquisition.

## Confirmed implementation
- Single-image NPZ stores identity (300 coefficients), x (pose/expression, last dimension 18+50 or 18+100), camera_fov_y (possibly NaN), camera_rot/pos, image_width/height and num_expressions. It does NOT contain vertices/faces. Offline video can refine shared identity; do not assume output pose arrays are single frame.
- GNFlameOptimizer.decode produces posed vertices and joints; internal _calc_canonical_flame(identity) uses canonical identity geometry. Faces available as optimizer.faces from FLAME model. Visualization assets provide an additional faces array; equality with model topology must be verified. Do not assume x=0 yields neutral output until pose parameter convention verified.
- Upstream explicitly expects flame2023.pkl and flame_assets.npz; FLAME 2023 Open compatibility is unverified. Model is 5023 vertices in the inference code. Do not substitute arbitrary FLAME edition or topology.
- Python 3.11, CUDA-enabled PyTorch, NVIDIA GPU, compiled CUDA Gauss-Newton extension (cuBLAS/cuSOLVER and GLM). No demonstrated CPU fallback. Requirements mostly unpinned including Git URL for nvdiffrast. DINOv3 backbone config uses timm with pretrained=false, checkpoint loading; verify DINOv3 and FaceBox assets' license provenance separately, exact checkpoint hashes and FLAME/asset terms. Python pickle and torch.load require trusted verified artifacts; dependency/weight execution not approved. Hosted demo not suitable for personal data without explicit consent.

## Small independent integration step
Use existing Blender exporter for decoded vertices/faces, not custom serialization or MPFB topology conversion. tools/decoded_mesh_glb.py accepts only a trusted local NPZ containing vertices (finite float Nx3) and faces (integer Mx3), with explicit coordinate convention. Rejects coefficient NPZ, object arrays, oversized archives, invalid indices and degenerate triangles. Input size bounds are not a hostile-file sandbox. Output is a new local private/ GLB. Geometry only; no texture/shape keys, no personal reconstruction or semantic mapping. No inferred coordinate convention: choose only after verification. Example, from repository root in fresh Blender process:

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" --background --offline-mode --disable-autoexec --python-exit-code 1 --python tools\decoded_mesh_glb.py -- --mesh private\decoded.npz --axes gltf-y-up --output private\decoded.glb
```

Only use gltf-y-up if arrays actually follow glTF coordinates; otherwise verified Blender z-up arrays are supported. Units retained; arbitrary real-world size not validated. Open local file in existing BeautyOpt viewer. Synthetic tetrahedron CI checks invalid inputs, GLB structure and exported coordinate bounds. No actual FLAME mesh or RealDenseFace execution tested. CI pending.

Next: verify actual GPU availability, obtain exact approved dependencies/assets in disposable offline environment, compare FLAME editions, expose canonical identity output using upstream existing decoder, verify coordinate conventions/topology, then evaluate synthetic and independent licensed benchmark data. No automatic downloads, external photo inference, restricted asset distribution or user registration. This adapter is backend-neutral and not a replacement for reconstruction. #44 save/restore already deployed (run 48726973130).
