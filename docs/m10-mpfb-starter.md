# Local editable MPFB starter (experimental)

This is a local-only shortcut using the installed MPFB extension and existing Blender standard GLB exporter. No prebuilt human model is distributed, no account/paid API, no photo inference. Requires Blender 4.2.x (CI 4.2.22) and MPFB 2.0.18 installed and enabled by the user. Official extension: https://extensions.blender.org/add-ons/mpfb/ . Do not automatically install unreviewed versions. Work in a fresh background Blender process, not on a personal .blend scene.

From the BeautyOpt repository root (PowerShell example; adjust Blender executable path):

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" --background --offline-mode --disable-autoexec --python-exit-code 1 --python tools\mpfb_starter.py -- --output private\starter.glb
```

Open https://fimalein.github.io/BeautyOpt/viewer3d.html and select the generated local file. The six signed controls use the installed MPFB default base and twelve tested technical morph targets. They are not validated anatomical parameters. Optional --profile private\profile.json accepts exactly the six finite signed numeric values [-1,1] (noseWidth, noseLength, mouthWidth, chinLength, faceWidth, faceHeight). No automatic profile generation. Example profile is all zero, not a personal profile. The tool checks MPFB version and topology, requires all target files, preserves exclusive positive/negative weights, and uses the existing local export helper. No scene save or personal data publication. New outputs under gitignored private/ only; never commit personal profiles, meshes or photos.

Limitations: default body/head geometry, no personal likeness, geometry only, no eyes/hair/textures/rig, helper-filtered surface and possible holes. Local device setup and manual visual review untested. Source model rights still need review for redistribution; no redistribution planned. CI runs the actual CLI on synthetic data and browser load/edit/reset, plus prior exporter checks. CI pending at creation. Photo fitting remains an independent experiment (#42); do not claim it is completed based on starter functionality.

## Save and resume edits

When a single compatible six-control mesh is loaded, use the viewer's explicit JSON save and import controls. The JSON contains only the six signed values, in the existing starter --profile format. Use the same base mesh; the file does not identify or prove compatibility of a particular base, and has no image, material, camera, or mesh. Imported values are validated before changing controls, and malformed profiles are rejected. Sliders and labels display hundredth-step values while the saved actual weights may retain finer precision. Keep the downloaded file private and move it into private/ before using --profile. No browser persistence or automatic upload. CI covers the actual synthetic starter and profile save/reload; manual desktop/mobile review still pending.
