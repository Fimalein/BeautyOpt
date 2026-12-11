# Local photo to GLB (CPU, experimental)

Requires local Python 3.12, the official Face Landmarker float16/1 model, and trusted Python packages. Default GLB exporter is Trimesh 4.6.8 (MIT); Blender 4.2.x is optional via --blender. No NVIDIA GPU, Blender (default route), MPFB extension or cloud service is needed for the local conversion command. The synthetic CI still uses MPFB to generate test images.

Prior #47: six synthetic surfaces, each 468 vertices and 898 triangles, and frontal GLB conversion succeeded (https://github.com/Fimalein/BeautyOpt/actions/runs/48728548070). Cross-view disagreement (outer-eye-distance-normalized RMS): 3.42–4.02%, not absolute accuracy.

## Windows example (run from repository root after PR merges)

Use a fresh Python environment. Verify dependencies before processing personal data; top-level versions pinned, transitive hashes not locked.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: mediapipe==0.10.21 numpy==1.26.4 pillow==11.3.0 trimesh==4.6.8
```

Obtain the official model separately: https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task . Save it under private/face_landmarker.task. SHA-256 must match 64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff. Full bundle redistribution rights remain unresolved; no model is bundled or automatically downloaded. Keep your own trusted photo under private/

```powershell
.\.venv\Scripts\python.exe tools\local_photo_surface.py --image private\face.jpg --model private\face_landmarker.task --output private\face.glb
```

Then select private/face.glb in https://fimalein.github.io/BeautyOpt/viewer3d.html . Photo must be a single JPEG/PNG, at least 256 px on both axes, <=40 MP and <=20 MiB. Prefer frontal, well-lit, neutral-expression, unobstructed face. EXIF orientation applied. Exactly one detected face is required (not a guarantee there is no other undetected person). This tool uses version-specific private MediaPipe packet API, not a stable public API. Retains existing metric surface topology, scales cm to m per documented convention; absolute physical scale not validated. Output is geometry only, no photo texture, no hair/full head/identity disentanglement or shape controls. It may be asymmetric or inaccurate; not a medical measurement.

Output is new file under gitignored private/. Default Trimesh exporter writes GLB directly from memory without intermediate files. Optional Blender exporter uses temporary private files cleaned normally; abrupt termination can leave sensitive files. No deliberate network requests, uploads, or original photo copies in conversion, but local dependency execution is not a network/filesystem sandbox. Disconnect network for personal inference, use trusted binaries and paths; never commit personal photos or derived meshes. The model rights are not changed by this CLI. Browser local file import is a separate step. No real-person evaluation or Windows runtime verification yet.

CI reuses six synthetic render tests and runs the actual CLI under network namespace, using neutral render, then the viewer's GLB validation gate. No personal images or published meshes. Previous Blender CLI passed CI run 48729203286. New Trimesh CLI CI pending at PR creation; tests the exact 468 vertices and 898 triangles against the synthetic reference and the viewer input gate. Neither route has been tested on the user's Windows PC.

## Exporter and browser boundary

Trimesh 4.6.8 wheel provenance and MIT terms: https://pypi.org/project/trimesh/4.6.8/ ; CI pins SHA-256 a7b1073c001ff0498e30db8ae4cec9182bd36dd68be19dc6afeda6c0ebd9e54d. Other dependency hashes are still unresolved. Reuse standard export_glb with process=False, preserve triangle indexing and Y-up metric convention, no normals exported (viewer handles rendering). No claim of anatomical accuracy. Official Web FaceLandmarkerResult (https://developers.google.com/edge/api/mediapipe/js/tasks-vision.facelandmarkerresult) exposes normalized landmarks, blendshapes and transforms, not the pose-aligned metric mesh used by this Python tool. A pure browser equivalent is not yet implemented; avoid treating normalized Z as measured 3D geometry. No model redistribution.
