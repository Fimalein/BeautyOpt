# Local GLB export (experimental)

Use the existing Blender glTF exporter, not a custom file format. The local tool exports an already prepared mesh; it does not create a face from a photo. Blender 4.2.22 + MPFB 2.0.18 are the synthetic CI target.

1. Keep your trusted .blend and any mapping JSON inside the gitignored private/ directory. Work on a copy.
2. Prepare a local mesh with no modifiers, constraints or animation, and twelve relative shape keys (six positive/negative pairs). For other names, supply an explicit JSON object mapping each of these exact names to a distinct source key: noseWidth_negative/positive, noseLength_negative/positive, mouthWidth_negative/positive, chinLength_negative/positive, faceWidth_negative/positive, faceHeight_negative/positive. Inspect and verify your own keys; these technical names do not certify anatomy.
3. Run from the repository root, using the actual Blender executable (PowerShell example; adjust path and object name):

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" --background --offline-mode --disable-autoexec private\model.blend --python-exit-code 1 --python tools\local_glb_export.py -- --object "MyMesh" --mapping private\mapping.json --output private\model.glb
```

Omit --mapping only if the source keys already have the exact twelve output names. Output must be a new .glb inside private/. Do not upload personal assets to GitHub or CI. Use the browser's local file selector at https://fimalein.github.io/BeautyOpt/viewer3d.html .

The tool builds a temporary geometry-only copy, preserves the six exclusive signed initial values, bakes supported additional active relative-to-Basis unmasked keys, and checks the reconstructed current geometry against Blender's evaluated mesh. It removes faces incident to HelperGeometry vertices when that group exists; surface holes or lost features are possible. It uses standard GLB export, without materials, textures, animation, rig or compression. Unsupported key types, simultaneously active opposite weights, modifiers, animation and constraints are rejected rather than silently approximated. No original .blend save. A failed export may leave a partial output file; inspect and remove it locally. The local path restriction is not an adversarial filesystem sandbox.

CI exercises the real helper on synthetic MPFB only, including a nonzero initial weight, ambiguous-pair rejection and original weight preservation, then the existing six-control browser test. No GLB artifact published. CI results pending at creation. This is not automatic FaceFit setup, validated personal geometry, visual review or full fidelity export. Facial proportions, render quality, source model rights and local usability remain to be checked. 
