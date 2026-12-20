# M14 step 1: MHR named scale parameters and body identity (Issue #58)

Status: **diagnostic map; reproduced in CI**: run [50564999029](https://github.com/Fimalein/BeautyOpt/actions/runs/50564999029) (Python 3.12, torch 2.14.1+cpu) matched the local run on all 40 records, to within 1.1e-13 (floating point), and again in run [50573377663](https://github.com/Fimalein/BeautyOpt/actions/runs/50573377663). Synthetic parameters only. No measurements of real people, no images, no meshes or assets uploaded.

Probe: `tests/mhr_controls_probe.py`, run by `.github/workflows/body-model-eval.yml` at the MHR pins listed in [m13-body-models.md](m13-body-models.md) (code v1.2.2 `137525d1`, converted LOD1 assets, Apache-2.0). Local run: Linux container, Python 3.13, CPU torch 2.14.1, MHR LOD1 (18,439 vertices), 2026-12-20.

## Coordinate frame and units

- MHR outputs centimetres, +Y up, +Z forward. The probe divides by 100 and floors the mesh (y=0 at the lowest vertex), as in `tests/body_model_probe.py`.
- "Stature" is the highest vertex minus the lowest vertex in the neutral (zero) pose; the neutral MHR mean is **1.727 m**.
- Face deformation uses the gate-4 face window (nose-tip-anchored, x[−70,70] mm, y[−80,60] mm, front-visible vertices; 3,309 at LOD1). Each deformed face is rigidly aligned (Kabsch) to the neutral face before the per-vertex distance is measured. "Face" means the band 40 mm or less below the nose tip and everything above it. "Chin/neck" means 40–80 mm below the nose tip, which covers the jaw underside and the upper neck.
- Girths are mesh-section perimeters at 72 % / 62 % / 52 % of stature (labelled chest72 / waist62 / hip52). The torso loop is the section loop whose centroid is nearest x=0. **These are geometric indicators, not anthropometric tape-measure definitions**: the levels are fixed fractions, not landmarks, and arm contact could merge loops in other shapes.

## Parameter layout (from `assets/rig.npz`)

- 204 model parameters = 136 pose (6 of them rigid: global translation and rotation) + 68 named `scale_*` parameters at indices 136–203. The rig masks `rigid_parameters`, `pose_parameters` and `scaling_parameters` confirm this split; the probe asserts it.
- The upstream rig carries per-parameter limits (`limit_parameter_index`, `limit_min`, `limit_max`). The probe uses them unchanged.
- 45 identity coefficients: 20 body, 20 head, 5 hands (see m13). This step covers the 20 body ones.
- The 50 finger scale parameters are listed by the rig but skipped here.

## Named body scale parameters (LOD1, local run)

| Parameter | Upstream limit | Stature change at upper limit | Face max (after alignment) | Chin/neck max |
| --- | --- | ---: | ---: | ---: |
| `scale_spine_length` | ±1.1 | +109.9 mm | 0.18 mm | 4.75 mm |
| `scale_neck_length` | ±0.4 | +38.3 mm | 0.50 mm | 16.58 mm |
| `scale_uplegs` | ±0.5 | +49.5 mm | 0 | 0 |
| `scale_lowlegs` | ±1.0 | +98.8 mm | 0 | 0 |
| `scale_foot_length` | ±0.1 | +9.0 mm | 0 | 0 |
| `scale_shoulder_width` | ±0.2 | 0 | 0 | 0 |
| `scale_uparms`, `scale_lowarms` | ±1.0 | 0 | 0 | 0 |
| `scale_r_hands`, `scale_l_hands` | ±0.2 | 0 | 0 | 0 |
| `scale_hip_width` | ±0.5 | 0 | 0 | 0 |
| `scale_eye_width/height/depth`, `scale_hip_height`, `scale_hip_depth`, `scale_knee_knock`, `scale_ankle_height` | **locked [0, 0]** | not run | not run | not run |

"0" means below 1e-10 mm (floating-point noise only).

- **Stature range at the upstream limits: 1.421–2.032 m.** This range comes from setting all five stature-changing parameters (spine, neck, uplegs, lowlegs, foot) to their limits together. It equals the sum of the single-parameter extremes to within 0.01 µm, so their effect on stature adds up in this range.
- At the upper limits, spine, neck, uplegs and lowlegs each give about 100 mm of stature per unit (neck 38.3 mm at 0.4, uplegs 49.5 mm at 0.5). Linearity between 0 and the limit was not checked.
- **Stature controls leave the face itself almost unchanged (≤ 0.5 mm).** Spine and neck changes concentrate in the band under the jaw: neck +0.4 moves that region up to 16.6 mm, which is the neck stretching.
- Eye scaling is locked upstream, so face proportions are not reachable through `scale_*` parameters. Face shape goes through the 20 head identity coefficients (see m13 gate 4 and the cross-model fit).
- The 0 face change for arm, shoulder, hip and leg parameters is measured after rigid alignment. These parameters still move the whole body, which matters for posing but not for face shape.

## Body identity coefficients (+1 each, LOD1, local run)

Neutral girth indicators: chest72 1.006 m, waist62 1.013 m, hip52 1.095 m.

| Coefficient | Stature | chest72 | waist62 | hip52 | Face max | Chin/neck max |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | +0.0 mm | +156 mm | +178 mm | +95 mm | 0.006 mm | 0.59 mm |
| 1 | +0.2 mm | −8 mm | +17 mm | +49 mm | 0.005 mm | 0.57 mm |
| 2 | +0.0 mm | +30 mm | +24 mm | −26 mm | 0.001 mm | 0.19 mm |
| 3 | +0.0 mm | −17 mm | +8 mm | +1 mm | < 0.001 mm | 0.04 mm |
| 4–19 | ≤ 0.14 mm | ≤ 7 mm | ≤ 10 mm | ≤ 7 mm | ≤ 0.003 mm | ≤ 0.14 mm |

- **Body identity does not change stature** (≤ 0.21 mm at +1). In MHR, stature comes from the named scale parameters and girth from identity, so these can become separate controls.
- Coefficient 0 behaves like overall girth (all three levels grow). Coefficient 1 is mostly hip and coefficient 2 trades chest against hip. Coefficients 4–19 change the three section girths by ≤ 10 mm per unit, so they presumably encode local shape that these three sections do not capture. The probe does not show what they encode.
- Body identity barely touches the face (≤ 0.006 mm) or the chin/neck band (≤ 0.6 mm).
- The neutral waist62 indicator (1.013 m) is larger than chest72 (1.006 m). Fixed-fraction levels are not anatomical landmarks; at the mean shape, the 62 % level may fall at the belly rather than the natural waist. Step 2 should use landmark-based levels before naming a control "waist". (Done in step 2: [m14-named-controls.md](m14-named-controls.md).)

## What this means for the MVP (#58)

- Stature can be a named control: a linear combination of spine, neck, uplegs and lowlegs scaling, within the upstream limits. The split between torso and legs is a separate "proportions" choice, not an objective.
- Girth-like controls come from body identity coefficients. Step 2 should learn named controls (for example chest, waist and hip girths) from synthetic identity samples rather than treating raw coefficients as named measurements.
- Neck length is the only scale parameter that visibly changes the region under the jaw. Keep it as its own control.

## Limitations

- LOD1 only. LOD0 shares the rig and identity basis, so the parameter effects are expected to match up to mesh density, but this was not measured.
- Single-coefficient sweeps at the neutral mean and at the limits only; there is no interaction study beyond the joint stature check.
- The girth indicators are perimeters of fixed-height sections and are not validated against any anthropometric standard (for example ISO 8559-1 definitions). They are not suitable for clothing sizes or health claims.
- No claim about how realistic shapes are at the limits, and no human-shape distribution: the upstream limits are rig bounds, not population statistics.
- No preference, attractiveness or "ideal proportion" interpretation. These are geometry controls only.
