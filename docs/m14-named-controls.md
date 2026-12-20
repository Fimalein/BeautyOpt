# M14 step 2: named body measurement controls for MHR (Issue #58)

Status: **diagnostic; reproduced in CI**: run [50568155037](https://github.com/Fimalein/BeautyOpt/actions/runs/50568155037) (Python 3.12, torch 2.14.1+cpu) gave output identical to the local run (34 records, difference 0). The step took 4 min 14 s in CI. The output matched again in [50571261769](https://github.com/Fimalein/BeautyOpt/actions/runs/50571261769), after the measurement code moved to `tools/mhr_measure.py`. Synthetic parameters only. No measurements of real people, no images, no meshes or assets uploaded.

Probe: `tests/mhr_named_controls.py`, run by `.github/workflows/body-model-eval.yml` at the MHR pins in [m13-body-models.md](m13-body-models.md). Builds on step 1 ([m14-mhr-controls.md](m14-mhr-controls.md)). Local run: Linux container, Python 3.13, CPU torch 2.14.1, MHR LOD1, seed 20261220, about 4.3 minutes on CPU.

## What a "named control" is here

Slider-style controls such as "waist +5 cm" that change one measurement and hold the other six fixed. They are built from MHR's own parameters; nothing is added to the mesh.

- **Control parameters (27, normalised):**
  - The 20 body identity coefficients. The MHR README describes them as "zero-mean, unit variance" with a typical range of −3 to +3 ([MHR README, Model Parameters](https://github.com/facebookresearch/MHR/blob/137525d1f27011afe65e475b9b3071518d43f954/README.md)).
  - 7 unlocked named scales, each divided by its upstream limit: spine, shoulder width, upper arms, lower arms, hip width, upper legs, lower legs.
  - Left out: the neck (the only scale that moves the area under the jaw, step 1; it stays its own control), feet, hands, fingers, the locked scales and the head identity.
- **Sampling for learning:** identity ~ N(0, 1), scales ~ U(−limit, +limit), 320 training and 80 held-out bodies. This is a sampling choice, not a population distribution.
- **Map:** a linear least-squares map from the 27 parameters to the measurements.
- **Control:** the minimum-norm parameter change (unit-variance identity, limit-scaled scales) that changes the chosen measurement by the requested amount and keeps the other six controlled measurements fixed under the linear map.
- **Refinement:** re-measure, then re-solve with the measured residual using the same map, up to 3 times. In a local tool this costs one MHR forward pass and one measurement (about 0.25 s on CPU) per step.

## Measurements (rest pose, metres, normalised frame)

Geometric indicators on MHR joints and horizontal mesh sections. These are **not** tape-measure definitions: there are no ISO landmarks, no tape-under-arm convention and no posture protocol.

| Name | Definition |
| --- | --- |
| stature | highest minus lowest vertex |
| crotchHeight | scanning down from the hip joint centres, the level where the torso section splits into two legs (bisected to 2 mm) |
| hipGirth | torso section perimeter at the hip joint centre height (mean of `l_upleg` / `r_upleg`) |
| waistGirth | torso section perimeter at the `c_spine2` joint height |
| chestGirth | torso section perimeter 2 cm below the armpit level |
| shoulderWidth | distance between the `l_uparm` and `r_uparm` joint centres |
| armLength | `uparm`→`lowarm` + `lowarm`→`wrist` joint distances, mean of both sides |
| armpitHeight (not controlled) | scanning down from the shoulder joints, the highest level where the arms are still separate section loops (bisected to 2 mm) |
| waistMinGirth, chestMaxGirth (not controlled) | narrowest torso perimeter between `c_spine1` and armpit − 2 cm; widest between that level and armpit − 1 cm |

- The torso loop is the connected section component that spans x = 0 roughly symmetrically, so a single thigh crossing x = 0 is not counted as torso. Sections are computed with a small built-in slicer (triangles joined through shared crossed edges). At four test heights on the neutral mesh it matched `trimesh` section perimeters to 0.1 mm.
- **Why waist and chest are at fixed landmark levels:** an earlier version used the narrowest waist and the widest chest. The narrowest level jumped between samples (local check, 40 bodies: 127 mm below to 40 mm above `c_spine2`, 5th–95th percentile). Waist +5 cm and chest −5 cm controls then stayed more than 5 mm off on 3 of 16 test bodies each after refinement, with errors up to 27 mm. With fixed landmark levels they converged on all of them (table below). The narrowest and widest versions are still reported, but not controlled.
- **Validity:** a body is valid when crotch < hip joints < `c_spine2` < armpit − 4 cm. All 320 training and 80 held-out bodies were valid.

## Linear map accuracy (80 held-out bodies, local run)

| Measurement | Training range | Test RMSE | Test max error | Test R² |
| --- | --- | ---: | ---: | ---: |
| stature | 1.508–1.960 m | 0.13 mm | 0.6 mm | 1.0000 |
| crotchHeight | 0.668–0.938 m | 0.42 mm | 1.4 mm | 1.0000 |
| hipGirth | 0.730–1.587 m | 4.5 mm | 14.1 mm | 0.9987 |
| waistGirth | 0.506–1.597 m | 8.9 mm | 38.5 mm | 0.9966 |
| chestGirth | 0.766–1.536 m | 16.5 mm | 51.1 mm | 0.9790 |
| shoulderWidth | 0.312–0.391 m | < 0.001 mm | < 0.001 mm | 1.0000 |
| armLength | 0.335–0.702 m | < 0.001 mm | < 0.001 mm | 1.0000 |
| armpitHeight | 1.098–1.531 m | 0.83 mm | 2.7 mm | 0.9999 |
| waistMinGirth | 0.489–1.474 m | 10.3 mm | 51.5 mm | 0.9946 |
| chestMaxGirth | 0.794–1.553 m | 14.6 mm | 50.4 mm | 0.9819 |

Shoulder width and arm length are joint distances that are exactly linear in the parameters. The girths are not exactly linear, and chest is the least linear of them, which is why refinement is needed.

## Control accuracy (16 held-out base bodies, ±delta each)

The base bodies are new samples with their scales halved, which leaves room within the limits. No base needed clipping at the limits, and every body stayed valid.

| Control | Delta | One-shot: target error (median / max) | One-shot: worst other drift | After refinement: target error max | After refinement: worst other drift | Median parameter change |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| stature | ±50 mm | 0.05 / 0.1 mm | 22.7 mm | 0.01 mm | 1.14 mm | 0.76 |
| crotchHeight | ±30 mm | 0.6 / 0.7 mm | 14.0 mm | 0.01 mm | 0.36 mm | 0.53 |
| hipGirth | ±50 mm | 0.8 / 2.1 mm | 4.3 mm | < 0.01 mm | 0.02 mm | 0.36 |
| waistGirth | ±50 mm | 1.6 / 4.0 mm | 8.9 mm | 0.03 mm | 0.24 mm | 1.76 |
| chestGirth | ±50 mm | 2.5 / 12.3 mm | 3.8 mm | 0.31 mm | 0.03 mm | 2.41 |
| shoulderWidth | ±20 mm | < 0.01 mm | 3.7 mm | < 0.01 mm | 0.02 mm | 0.51 |
| armLength | ±30 mm | < 0.01 mm | 2.8 mm | < 0.01 mm | 0.04 mm | 0.21 |

"Worst other drift" is the largest change, across the 16 bases and both signs, in any of the other six controlled measurements. All 16 bases reached their best result at the third refinement step.

- **Face:** after rigid alignment in the gate-4 window, the face moves ≤ 0.08 mm for every control. The chin/neck band (40–80 mm below the nose tip) moves ≤ 2.2 mm, with the most from stature, which uses spine scaling; see step 1.
- **Waist and chest are expensive to separate.** Changing one by 5 cm with everything else fixed needs a median of 1.8–2.4 units of change in the normalised parameters, mostly identity components 3, 5, 8, 1 and 4. Stature needs 0.8 units and hip 0.4. This means chest and waist are strongly coupled in MHR's body space, and holding them apart moves the body towards the edge of the sampled range. The tool should show how far the body is from the mean (for example, the Mahalanobis norm of the identity) rather than hide it.
- **Main ingredients of each control** (largest normalised weights at the mean):
  - stature: spine scale, plus identity terms 3, 5 and 8 (presumably compensating girth changes from spine scaling)
  - crotchHeight: spine down, lower legs up
  - hip: hip-width scale and identity 1
  - waist and chest: identity 3, 5, 8, 1 and 4
  - shoulder: shoulder-width scale
  - arm length: upper and lower arm scales equally

## Limitations

- Rest pose only. Pose correctives and posed girths were not measured.
- LOD1 only. LOD0 should behave the same through the shared rig, but this was not measured.
- The girths are indicators at joint or landmark levels. They are not validated against any anthropometric standard and are not suitable for clothing sizes or health claims. Hip > waist holds in 88 % of training bodies with these definitions, and chest > waist in 99.7 %.
- One delta size per control, and 16 bases. There is no test of large stacked edits or of bodies near the identity tails.
- The sampling distribution is a choice. It is not evidence that the bodies are realistic, and it is not a population model.
- No preference, attractiveness or "ideal proportion" interpretation. Controls change geometry to values the user enters.

## Next (step 3)

Implemented as a local tool: [m14-studio.md](m14-studio.md). The plan as written before that:


A local PC tool (127.0.0.1 only) with named sliders for these seven measurements plus a separate neck length, the 20 head identity coefficients for the face, a distance-from-mean indicator and local profile save. Profiles stay on the user's machine and are never committed.
