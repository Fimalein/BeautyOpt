# M12 reuse-first spike: GNM Webcam Puppet (Issue #54, PR #55)

Status: **experimental evaluation only**. Nothing from GNM or the Puppet is vendored, deployed or redistributed from this repository. `.github/workflows/gnm-upstream-eval.yml` builds and tests pinned upstream sources in an isolated CI job; it is not part of Pages staging.

Evidence below comes from Actions run [48937997807](https://github.com/Fimalein/BeautyOpt/actions/runs/48937997807) (job `upstream`, head `44a0194`, 2026-12-12, conclusion success). Numbers are copied from that log. They have not been reproduced locally, and nothing was tested on a physical camera, a real face or a real phone.

## Pinned sources and assets

| Item | Pin / digest | License (as stated upstream) |
| --- | --- | --- |
| GNM Webcam Puppet | [`888b83dc`](https://github.com/edualvarado/gnm-webcam-puppet/tree/888b83dca52e16bb84841337ef27a0f93aff3640) | Apache-2.0 |
| GNM code | [`6a05f3d6`](https://github.com/google/GNM/tree/6a05f3d61b80f5d486a1587c180e56f306483cba), installed from repository root as `google-gnm==3.0.0` (Python 3.12) | Apache-2.0 |
| GNM weights | [google/gnm-v3](https://huggingface.co/google/gnm-v3), downloaded at export time | Apache-2.0 (model card) |
| Exported `gnm_head.bin` | sha256 `0a7e2e762c9355b2c4c048e5c2c6c3c9dcb71cef42118a45a787b502b1f66543` | derived from GNM weights |
| Exported `gnm_head.json` | sha256 `420b8c2588e9a210aa9f66b92d9b1b48f40f51830b5aeeeea73d23f70067b659` | derived from GNM weights |
| MediaPipe `face_landmarker.task` (float16/1) | sha256 `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff`, checked against the [model card](https://huggingface.co/litert-community/MediaPipe-FaceLandmarker) | Apache-2.0 |
| BeautyOpt native viewer (GLB check) | [`2d527d0f`](https://github.com/Fimalein/BeautyOpt/tree/2d527d0f540c40a4aad1572723c3c065151cce5a), bundled Three.js r180 | MIT |

The model weight download and the Python transitive dependencies are not pinned. The job logs `pip freeze` and the asset digests instead, so a later run with different weights or packages can be told apart. JavaScript dependencies use the upstream `package-lock.json` (`npm ci`, Node 24).

## Coordinate system and units

- GNM vertices are in metres in the GNM model frame. Every error below is multiplied by 1000 and reported in **millimetres**, as an RMS over all mesh vertices unless stated otherwise.
- The identity space has 64 retained components (the browser status reads "64 identity"). The upstream fit (`fitIdentity`) is a single-frame similarity fit followed by a ridge solve on the identity coefficients, using MediaPipe landmarks mapped to GNM vertices through the upstream correspondence.
- "Template" means all identity coefficients are zero, which is the GNM mean head. It is the baseline any fit has to beat.

## Gate 1: pinned upstream build and numerical tests (passed)

- Both upstream commits are fetched by SHA without repository credentials, and `HEAD` is asserted to equal the pin.
- Upstream Python checks `export_assets_test` and `dump_test_vectors` passed. The asset truncation report ranges from max 3.54 to 6.85 mm, and RMS 0.74 to 1.21 mm, across the eight logged cases. This is upstream's own truncation measure of the exported basis.
- Upstream Node tests (`node --test`) all passed. The forward pass matches the Python reference to at most 3.95e-4 mm (combined case). Within the test fixture, a known face fit lands 2.07 mm RMS from the truth, where the template would be 5.66 mm. These numbers show **implementation fidelity and self-consistency**. They do not measure accuracy against real human faces.
- Two BeautyOpt-added unit tests passed: a local profile keeps float32 values exactly, and wrong assets, wrong basis order or malformed coefficients are rejected.
- The Vite production build succeeded.

## Gate 2: offline runtime browser smoke (passed, synthetic only)

Served by the same loopback-only `serve.py` that ships in the preview package, in Chromium with a fake media device and SwiftShader WebGL:

- Viewports tested: desktop 1280×900 and a mobile-sized 390×844. The mobile size is only an emulated viewport, not a real phone.
- Every request outside the local origin was recorded as unexpected, and the test asserts that there were none. Service workers were blocked.
- The CSP `connect-src 'self'` blocked the runtime's attempts to reach `https://odml.pa.googleapis.com/v1/log` (MediaPipe telemetry). This shows the upstream runtime **does try to phone home** unless the CSP blocks it. Any later integration must keep an equivalent CSP.
- The camera is not opened until the user explicitly starts it (`cameraCalls == 0` on load). A fake camera with no face shows "no face". "Stop camera" releases the stream.
- The camera lifecycle hardening was verified: stale face detections are cleared, a failed `play()` releases the stream, and a permission result that arrives after stop is released.
- A local profile round trip preserves all 64 coefficients, and a profile with an incompatible model digest is rejected.
- Neutral GLB export (about 641 kB) loads in the pinned BeautyOpt native viewer and clears again.
- The status reports "gpu dispatch" under SwiftShader. CPU/GPU numerical parity was **not** measured separately.

Still open for gate 2: a physical PC webcam (Chrome/Edge on Windows or macOS) and a real Android device, both checked manually by the owner. Results stay local, and no images or meshes go into the repository.

## Gate 3: synthetic geometry (diagnostic, mixed results)

### Landmark-level stress benchmark

16 fixed synthetic identities are generated from the GNM basis itself: the first 40 coefficients are drawn as N(0,1) and clipped to ±2, with seed 20261211. The data shares the GNM basis and correspondence with the model, so this is an optimistic in-model test, not independent data. Mean over the 16 identities, mesh RMS in mm:

| Method | exact | jitter (2 px) | jitter + 15% depth compression |
| --- | ---: | ---: | ---: |
| Template (no fit) | 5.49 | 5.49 | 5.49 |
| Upstream single frontal frame | 3.91 | 4.34 | 4.90 |
| Average of 5 frontal frames | 3.91 | 4.12 | 4.94 |
| Average of 5 yaw frames (0, ±20, ±35°) | 3.91 | 4.14 | 4.93 |
| Shared-identity alternating fit, 1 frame | 3.90 | 4.11 | 4.87 |
| Shared-identity alternating fit, 5 frontal | 3.90 | 3.88 | 4.95 |
| Shared-identity alternating fit, 5 yaw | 3.90 | 3.90 | **7.47** |

Observations:

- A single-frame upstream fit cuts the error by about 1.6 mm compared with the template when the landmarks are perfect. Noise and depth bias erode most of that gain.
- With perfect landmarks, frames at different yaw angles add no information to the upstream fit: the averages equal the single-frame result, because the fit is invariant to pose.
- The experimental BeautyOpt shared-identity fit helps a little under pure jitter. Under depth compression it does much worse than the template (7.47 vs 5.49 mm). The alternating fit uses only 24 components, a heuristic unweighted pose step and a fixed 0.1 depth weight, so a depth scale error gets read as identity shape. **This method is not ready for use.** Next steps: model or estimate the depth scale per frame, or exclude the depth axis, before trying multi-view again.

### Rendered-image diagnostic

Three fixed identities are rendered as untextured GNM meshes, using a Three.js perspective camera (35° FOV) at yaw 0, ±20 and ±35°. The images go through MediaPipe Face Landmarker (IMAGE mode, CPU) and the upstream fit. No webcam or personal data is involved.

| Case | Template RMS | Per-yaw fit RMS (0 / −20 / +20 / −35 / +35) | Average of 5 fits |
| --- | ---: | --- | ---: |
| 0 (template truth) | 0.00 | 1.53 / 1.61 / 1.68 / 2.12 / 3.06 | 1.41 |
| 1 | 5.66 | 3.97 / 5.09 / 5.04 / 5.17 / 7.23 | 5.18 |
| 2 | 5.11 | 5.00 / 4.59 / 4.14 / 4.47 / 2.75 | 3.86 |

MediaPipe detected a face in 15 of 15 renders. With the real detector in the loop, the gain over the template is small and inconsistent. At ±35° the fit can be worse than the template (case 1). When the truth is the mean head (case 0), the fit drifts away from it by 1.4 to 3.1 mm. The job labels this step `diagnostic_only`. It has no pass threshold, and three cases are not enough for statistics.

## Local PC preview package

The job packaged a tested `beautyopt-local-preview` artifact containing:

- the hardened viewer with the stock tracker page removed
- `serve.py`, which binds to 127.0.0.1 only, rejects any other `Host`, disables directory listing and sends the enforced CSP with `Permissions-Policy: camera=(self), microphone=()`
- `README.txt` with usage and privacy warnings
- `PROVENANCE.txt` with the asset digests
- upstream and npm license/notice files, and a modified source snapshot with its lockfile

The artifact had 7-day retention and **has expired**: the API returned 404 on 2026-12-19. To test on a real PC, re-run the workflow and download the new artifact within 7 days. A workflow artifact is a private test build, not an approved redistribution channel.

## Limitations and non-claims

- No real camera, real face, real phone or human geometry was validated. The forward-pass agreement with the Python reference is numerical fidelity, not anatomical accuracy.
- All gate-3 data comes from the GNM model itself. There is no held-out scan data, and no claim about beauty or anatomical accuracy is made.
- Output is a neutral shape only: no skin texture, hair or makeup reconstruction.
- Face profiles and exported meshes are sensitive derived biometric data. They are kept local, never committed, and never uploaded to CI.
- Before anything leaves the isolated CI (vendoring, Pages, releases), redistribution of the GNM weights, MediaPipe assets and npm dependencies needs a separate license and notice review.

## Proposed next steps

1. The owner re-runs the workflow and manually tests the preview with a physical PC webcam, then on Android. Only pass/fail notes and browser versions are recorded.
2. Fix or drop the multi-view shared fit: handle depth scale and retest under the `jitter_depth_bias` condition. Adopt it only if it beats the single-frame fit across all three conditions.
3. Enlarge the rendered-image diagnostic (more identities, pitch views, textured renders) and add a fixed acceptance threshold against the template.
4. Only after 1–3: define a neutral-shape coefficient export (model version, basis indices, units) and a BeautyOpt GLB adapter, then compare against #52 video-frame evidence.
