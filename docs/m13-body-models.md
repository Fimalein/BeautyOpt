# M13 reuse-first: Anny vs MHR full-body models (Issue #56)

Status: **experimental evaluation; gates 1–4 and the cross-model fit passed in CI** (diagnostic; no adoption decision yet). Nothing from Anny or MHR is vendored, deployed or redistributed. The workflow `.github/workflows/body-model-eval.yml` installs pinned upstream sources in isolated CI. It feeds them fixed synthetic parameters only and uploads no meshes or assets.

The numbers below were first measured in a local Linux container (Python 3.13, CPU torch 2.14.1) and then reproduced in CI run [50507171865](https://github.com/Fimalein/BeautyOpt/actions/runs/50507171865) (job `probe`, Python 3.12, torch 2.14.1+cpu, 2026-12-19). CI matched the local run on every listed value; only floating-point differences appeared beyond the shown precision. The MHR LOD1 zip and LICENSE digests verified, and the non-commercial guard held.

## Pins and licenses

| Item | Pin | License (as checked) |
| --- | --- | --- |
| Anny code | [`8f35dc2d`](https://github.com/naver/anny/tree/8f35dc2df1c4062fd2fae86734f9705de50c0c2b) (tag v0.6.2) | Apache-2.0 (`LICENSE`) |
| Anny MakeHuman/MPFB2 data and facial actions | bundled in the same commit | CC0 1.0 (`src/anny/data/mpfb2/LICENSE.md`) |
| MHR code | [`137525d1`](https://github.com/facebookresearch/MHR/tree/137525d1f27011afe65e475b9b3071518d43f954) (tag v1.2.2) | Apache-2.0 (`LICENSE`) |
| MHR converted assets, release v1.2.2 | `mhr-assets-v1-common.zip` sha256 `e8fa874c…5724`, `mhr-assets-v1-lod1.zip` sha256 `2ce8cb91…6e2e` | Apache-2.0 text bundled as `assets/LICENSE.txt` (sha256 `cfc7749b…d30`) |

- This resolves the open question in #56 **for the converted LOD1 assets only**: the release archive ships an Apache-2.0 license file. The original `assets.zip` (FBX rigs, `mhr_model.pt`) was not downloaded or checked.
- The bundled file is the unmodified Apache template ("Copyright [yyyy] [name of copyright owner]"), so attribution text must still be taken from the repository.
- Not used and guarded against: Anny's on-demand non-commercial SMPL bundle (`download_noncommercial_data`). CI asserts that `$ANNY_CACHE_DIR/noncommercial` never appears. Also not used: anny-fit (non-commercial), SMPL/SMPL-X, and SAM 3D Body.

## Coordinate systems and units

| | Native output | Normalised frame used for metrics and GLB |
| --- | --- | --- |
| Anny | metres, +Z up, forward −Y, origin near the pelvis | metres, +Y up, forward +Z, floor at y=0, centred on x |
| MHR LOD1 | centimetres, +Y up, forward +Z, floor near y=0 | same |

The forward axis is asserted from the toe extent, not assumed. Screenshots in the pinned BeautyOpt viewer showed both neutral meshes upright and front-facing.

## Gate 1: pinned install and upstream tests

- **CPU-only install works.** Anny needs `warp-lang` but runs on CPU. MHR loads from converted assets with PyTorch alone; PyMomentum is not needed.
- **torch version matters.** torch 2.16.0 removes `torch.jit.trace`, which MHR `test_sparse_linear::test_jit_trace` uses, and that test failed. With torch 2.14.1 (the version in MHR's `pixi.lock`), the test passes, so CI pins it.
- **Selected upstream tests:**
  - Anny: `test_local_changes`, `test_symmetry`, `test_regression_vs_fixtures`, `test_facial_actions` — 19 passed, 1 skipped.
  - MHR: `test_model`, `test_coordinate_system`, `test_torch_rig`, `test_sparse_linear`, `test_asset_folder` — 31 passed, 8 skipped (PyMomentum-only).
  - Other tests were not run: some need PyMomentum, SMPL data or network downloads.

## Gates 2–3: synthetic probe (`tests/body_model_probe.py`)

| | Anny (default) | MHR (LOD1) |
| --- | --- | --- |
| Vertices / triangles | 13,718 / 27,420 | 18,439 / 36,874 |
| Body controls | 6 phenotypes in [0,1]: gender, age, muscle, weight, height, proportions | 45 identity PCA coefficients (20 body, 20 head, 5 hands) |
| Local/face controls | 254 local changes in [−1,1]; 129 face/head (nose, mouth, chin, eyes, ears, cheeks, forehead, eyebrows, head) | 20 head identity coefficients; 72 FACS-style expressions |
| Neutral height | 1.63 m | 1.73 m |
| Height across 4 seeded random shapes | 1.76–2.25 m | 1.72–1.74 m |
| Head-mask vertices / mean edge | 4,900 / 6.5 mm | 6,117 / 5.5 mm |
| Neutral GLB, loads in pinned viewer | 494 kB, yes | 665 kB, yes |

Face-edit locality. The head mask is a heuristic: y ≥ 0.80·height and |x| ≤ 0.15 m. Each face edit is applied at +1, one at a time, and displacement is measured outside the mask:

- **Anny:** the median edit moves nothing outside the mask. The worst edit is `head-trans-out`: 0.7% of its displacement energy falls outside the mask, at most 0.98 mm, and no vertex outside moves more than 1 mm.
- **MHR:** none of the head coefficients 20–39 moves any vertex outside the mask (0 mm).

Observations (not judgments of realism):

- **Mask sensitivity.** A tighter 0.86·height mask cuts through Anny's chin and neck region and made chin edits look non-local (up to 19 mm "outside"). The metric depends on the mask, and the mask is not an anatomical segmentation.
- **Uniform phenotype sampling is not population sampling.** Anny's random shapes span child-to-very-tall extremes. Anny's WHO-calibrated `shape_distribution` was not used here.
- **MHR identity alone barely changes stature.** Overall size probably sits in the 204 skeleton/scale model parameters. This was not verified; the probe keeps all 204 at zero.
- **Control style differs.** Anny's controls are named and intuitive for manual editing (e.g. `nose-scale-horiz-incr`). MHR's identity is PCA with no per-component names, which suits fitting more than sliders.
- **Head resolution.** Head density at LOD1 is similar (5.5 vs 6.5 mm mean edge over the whole head mask). Gate 4 below compares the front face only.

## Gate 4: frontal face detail vs GNM Head (`tests/head_detail_probe.py`)

Results are from CI run [50509390206](https://github.com/Fimalein/BeautyOpt/actions/runs/50509390206) (job `probe`, head `5bb5933`). The Anny and MHR values match the earlier local run.

GNM Head setup:
- GNM is pinned to the same commit as #55 and installed **without TensorFlow** (NumPy backend only).
- Weights are `v3_0/gnm_head.npz` from [google/gnm-v3](https://huggingface.co/google/gnm-v3): Hugging Face revision `76f76c8ecdb506e1ac5970d0d88338d2b8f61555`, card license `apache-2.0`, file sha256 `2c2a86cfcc511bc636af4f1b5467b36c78fc0af36f9d65f72e28bb69ae62159d`. These are logged, not pinned, because the download uses `main`.
- GNM v3 has 17,821 vertices and 35,324 triangles. Its components are skin, left/right eye, upper/lower teeth and gums, and tongue. There are 253 identity dimensions, 170 of them head.
- The native template is in metres, +Y up, +Z forward, so no conversion was needed. The nose-tip axis check passed.

Method:
- Each neutral face is rasterised orthographically, looking along −Z, in a fixed window 140 × 140 mm around the nose-tip vertex. Pixels are 2 mm.
- Only front-visible surface counts, so the mouth interior, teeth and hidden eyeball parts are excluded the same way for every model.
- Visible vertices are tested against a separate 0.5 mm raster. Counting 2 mm hits undercounted MHR LOD0.
- Variation uses 64 seeded samples, each anchored on the neutral nose-tip vertex.

| | Visible vertices | Visible triangles | Median edge | Window coverage | Depth std median / p90 | PCA dims for 95% (of sampled) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Anny | 1,829 | 3,296 | 3.7 mm | 88% | 5.8 / 17.6 mm | 14 (of 129 sliders) |
| MHR LOD1 | 3,309 | 6,320 | 3.0 mm | 95% | 5.2 / 14.4 mm | 7 (of 20) |
| MHR LOD0 | 13,212 | 25,670 | 1.5 mm | 95% | 5.1 / 13.8 mm | 7 (of 20) |
| GNM Head v3 | 4,537 | 8,393 | 2.4 mm | 95% | 5.6 / 13.9 mm | 10 (of 170) |

Sampling conventions:
- GNM: the head identity coefficients are drawn from N(0,1) and clipped to ±3, following upstream's "typical range −3 to +3".
- MHR: head coefficients 20–39 are drawn the same way.
- Anny: the 129 face/head sliders are drawn from N(0, 1/3) and clipped to ±1. This is a convention, because Anny's face sliders are artist-made and have no statistical face distribution.

Observations (geometry only — not realism, accuracy or attractiveness):
- **Resolution.** MHR LOD0 has the densest front face: about 2.9× GNM's visible vertices and 7× Anny's. GNM is denser than MHR LOD1, and Anny is the coarsest. Mesh density is an upper bound on detail, not evidence of accurate detail.
- **Similar overall variation.** Under each model's documented range, the per-pixel depth std is similar (median 5–6 mm). The p90 values are dominated by the face border, where depth changes steeply.
- **Statistical vs artist-made spaces.** The statistical spaces concentrate variation: GNM needs 10 components for 95% from 170 sampled, MHR 7 from 20. Anny's independently sampled sliders spread over 14. A higher count here reflects independent artist sliders, not a richer or more human-like face space.
- **Same shape space at both MHR detail levels.** LOD0 and LOD1 produce the same variation; only the mesh density differs.
- **Anny gaps.** Anny's lower window coverage partly comes from a lip seam that frontal rays pass through: the default topology has no visible mouth interior, as seen in a local depth-image check.
- **Hypothesis to test next.** MHR's head has only 20 identity dimensions, against GNM's 170. MHR may be unable to reproduce individual faces that GNM can. This was not tested. A cross-model test would fit MHR head coefficients to GNM-sampled faces and report the residual.

## Cross-model face expressiveness (`tests/cross_model_fit.py`)

Question: can each model's face parameters reproduce faces sampled from GNM Head, the richest statistical head space evaluated here?

Results are from CI run [50546361494](https://github.com/Fimalein/BeautyOpt/actions/runs/50546361494) (job `probe`, head `3f83cca`). The GNM weights are the same as in gate 4.

Method:
- Targets: 8 seeded GNM faces. The 170 head identity coefficients are drawn from N(0,1) and clipped to ±3.
- Points: the front-visible vertices in the gate-4 window, anchored on the nose tip.
- Each model is fitted with a similarity transform plus bounded face coefficients. The fit minimises symmetric point-to-plane distance and recomputes nearest neighbours every step.
- Baseline ("neutral"): the same fit with the coefficients fixed at 0.
- Control: fitting GNM to its own samples measures the residual left by the metric and the optimiser alone.

| Fitted model (dims) | Neutral RMS | Fitted RMS (mean / max) | Mean reduction |
| --- | ---: | ---: | ---: |
| GNM Head v3 (170), control | 1.75 mm | 0.15 / 0.19 mm | 91% |
| MHR LOD1, head coefficients 20–39 (20) | 2.11 mm | 0.65 / 0.77 mm | 64% |
| MHR LOD1, all identity coefficients (45) | 2.11 mm | 0.65 / 0.77 mm | 64% |
| Anny, face/head sliders (129) | 2.86 mm | 1.06 / 1.12 mm | 62% |

A local check fitted MHR to its own samples (3 targets) and reached 0.18 mm, so the metric and optimiser can approach the GNM control level on MHR's mesh too.

Observations (synthetic geometry only, not realism or accuracy):
- **MHR's head space leaves about 0.5 mm above the control floor.** MHR reaches 0.65 mm against 0.15 mm for GNM on its own samples, and 0.18 mm for MHR on its own samples. This supports the gate-4 hypothesis: 20 head dimensions cannot reproduce all GNM face variation. The gap is still sub-millimetre on average under this metric.
- **MHR's body and hand coefficients add nothing for the face.** The 45-dimension fit is identical to the 20-dimension fit, consistent with the face-edit locality result.
- **Anny's sliders reproduce less.** They leave about 1.06 mm. Anny's coarser mesh (3.7 mm median edge) may contribute; no Anny self-fit control was run, so mesh resolution and shape-space limits are not separated.
- **Residual is not identity error.** Residuals include eyeball and mouth-seam geometry differences between models. They are small compared with the neutral baseline, but an RMS over the face hides where the error lies, which may be in perceptually important regions such as the eyes and lips.

## Not done / next

- Anny self-fit control, and per-region residual maps (eyes, nose, lips, jaw) for the cross-model fit.
- Decide the MVP combination (e.g. Anny or MHR body + GNM head with a neck-seam plan, or MHR LOD0 alone), with the owner.
- Pin the GNM weights to a fixed revision instead of `main`.
- Use Anny's calibrated shape distribution. MHR scale parameters: mapped in [m14-mhr-controls.md](m14-mhr-controls.md).
- Ethnicity mixing targets: excluded by the default phenotypes, and the probe asserts they are absent. They must stay out of any recommendation input.
- No image fitting, real measurements, realism claims or redistribution. A license/notice review is required before any Pages integration.
