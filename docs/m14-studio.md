# M14 step 3: local MHR studio (Issue #58)

Status: **experimental local tool; test passed locally and in CI** (runs [50571261769](https://github.com/Fimalein/BeautyOpt/actions/runs/50571261769) and [50573377663](https://github.com/Fimalein/BeautyOpt/actions/runs/50573377663), headless Chromium on Ubuntu 24.04; the values matched the local run to under 1 µm). It is an optional tool for the user's own PC. The 2D editor and the static Pages site are unchanged and do not depend on it.

## What it is

A page served by a small Python server on `127.0.0.1`, for editing an MHR full-body mesh:

- Edits are queued and run in order, so no slider change is dropped while another is computing.
- **Body:** seven named measurement controls from step 2 ([m14-named-controls.md](m14-named-controls.md)): stature, crotch height, hip, waist and chest girth, shoulder width and arm length. Moving one re-solves the body so that the other six stay fixed. Each change takes up to 4 measured solve steps, about 0.3 s each on CPU.
- **Neck:** `scale_neck_length` within its upstream limit (±0.4). It is kept separate because it is the only scale that moves the area under the jaw (step 1).
- **Face:** ten named face measurements ([m14-face-controls.md](m14-face-controls.md)), solved through the 20 MHR head identity coefficients within ±3 (the README's typical range).
  - By default the mode is natural: the other face measurements follow the learned correlations. A checkbox switches to hold mode, which keeps the other nine fixed and moves further from the mean.
  - After each face edit, the body is re-solved so the seven body measurements stay put, because head shape moves the top of the head.
  - The raw coefficients are still available under an advanced fold.
- **Distance from the mean:** the norm of the body identity, its largest component, and any scale at its limit. It is shown in red outside the sampled range, where the shape is less trustworthy.
- **Profile save/load:** a JSON download to the user's own machine. It holds the format and version, the MHR asset digests, the body vector layout, the body vector, the head coefficients, the neck value and the measured values. Loading refuses a profile whose model digest or layout differs.
- **GLB export:** a static mesh of the current shape, LOD1. LOD0 is available only when the server is started with `--lod0`, because it needs about 5.6 GB RAM and loads on the first export.

Nothing scores, ranks or suggests a shape. The geometry follows the values the user enters.

## Run it

```bash
# once: MHR v1.2.2 converted assets (see docs/m13-body-models.md for pins and digests),
# Python env with torch 2.14.1 CPU, mhr 1.2.2, scipy, trimesh
bash tools/stage_three.sh ~/.cache/beautyopt/three      # pinned Three.js r180, hash-checked
python tools/mhr_studio/server.py --assets /path/to/mhr-assets/assets --three ~/.cache/beautyopt/three
# open http://127.0.0.1:8890/
```

The first start calibrates the controls on 160 synthetic bodies and 120 synthetic heads (about 40 s on CPU, estimated from about 0.25 s per measured body; not timed). It caches the regression coefficients under `~/.cache/beautyopt/mhr-studio/`; the cache key includes the asset digests. The cache holds only MHR-derived numbers, no user data.

## Why not the upstream MHR web viewer

The plan in #58 was to build on MHR's own `web-viewer/`. That viewer evaluates `assets/mhr_model.pt` (TorchScript) and reads the FBX rigs. Both ship in the original `assets.zip`, whose license was **not** checked (m13 checked only the converted LOD1 assets). It also needs Flask and usd-core. The studio uses only the converted `rig.npz`, `lod1.npz` and optional `lod0.npz` through the `mhr` package, plus the Python standard library and the Three.js build that BeautyOpt already pins. **No upstream viewer code is copied**, so no extra notice is needed. The MHR package and assets remain Apache-2.0 dependencies that are not redistributed.

## Local-only and privacy guards

- It binds to `127.0.0.1` only; there is no option to listen on other interfaces.
- Requests whose `Host` is not `127.0.0.1:PORT` or `localhost:PORT` are refused, which guards against DNS rebinding.
- Every `/api` call needs a random per-launch token, which the page sends in the `X-Studio-Token` header. A page from another site cannot read the token. Because it is a custom header, a cross-origin request would need a CORS preflight, which the server never answers.
- POST requests must be `application/json`. If the browser sends an `Origin`, it must be the studio's own origin.
- The page has a strict Content-Security-Policy:
  - `default-src 'none'`
  - `connect-src 'self'`
  - scripts from the server only, plus the import map's hash
  - no frames, no form posts
- There is no request logging. The server makes no outbound requests, and the page loads nothing from outside the server. The test checks this in Chromium.
- Profiles and GLBs are browser downloads, and the server does not write them to disk. Measurements and profiles are personal data: keep them out of the repository, issues and CI.

## Tests

`tests/mhr_studio_test.py` runs in the `body-model-eval` workflow. It uses synthetic state only and a 64-body calibration.

Local result (Linux container, Python 3.13, CPU torch 2.14.1, MHR LOD1, 2026-12-20; about 42 s):

| Check | Result |
| --- | --- |
| Guards: missing or wrong token, foreign `Host`, rebinding `Host`, foreign `Origin`, non-JSON POST, `..` path, LOD0 off | all refused (8 checks) |
| Mouth width +2 mm, natural / hold mode | target error < 0.01 mm both. Other face measurements change by up to 3.2 mm (natural) or 0.04 mm (hold). Largest head coefficient 0.39 (natural) or 1.46 (hold). Body measurements restored within 0.17 / 0.41 mm |
| Mouth width +2 mm in the browser (Enter in the number field) | 54.0 → 56.0 mm |
| Waist +30 mm from the mean | target error 0.21 mm, worst other drift 0.35 mm, 3 solve steps |
| Head ±3 bound | head 9.0 refused |
| Profile round trip (head, neck and waist set → reset → load) | vertices bit-identical |
| Profile with a foreign `lod1Sha256` | refused |
| GLB LOD1 export | 664,504 bytes; reloads with 18,439 vertices |
| Browser: page load, stature +4.0 cm via the number field, profile download | 172.7 → 176.7 cm; profile downloaded; no page errors; 0 requests outside the server origin |
| Second start | calibration loaded from cache |

The measurement code moved to `tools/mhr_measure.py`, shared with the step-2 probe. After the move, the step-2 probe gave output identical to before (34 records, difference 0).

## Limitations

- Rest pose only (A-pose), with no pose or expression controls. The GLB is a static mesh without a skeleton or skin weights.
- With a 160-body calibration, the linear map is coarser than the step-2 evaluation (320 bodies). The measured solve steps make up for this, but very large jumps may stop at the best of 4 steps. The status line reports the remaining error.
- Named face controls use tracked mesh landmarks; their limits are in m14-face-controls.md. Photo fitting was tested on synthetic renders and did not pass its gate, so the studio takes hand measurements only ([m14-photo-fit.md](m14-photo-fit.md)).
- The measurements are geometric indicators (see step 2). They are not tape-measure values, clothing sizes or health information.
- Tested with Chromium (headless, SwiftShader) only, on Linux only. Windows and macOS were not run.
