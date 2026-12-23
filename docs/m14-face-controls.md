# M14: named face measurement controls for MHR (Issue #58)

Status: **diagnostic; reproduced in CI**: run [50573377663](https://github.com/Fimalein/BeautyOpt/actions/runs/50573377663) (Python 3.12, torch 2.14.1+cpu) gave output identical to the local run (53 records, difference 0; 3 min 1 s in CI). Synthetic parameters only. No images, no faces of real people, no meshes or assets uploaded.

- Probe: `tests/mhr_face_controls.py`.
- Measurement code: `tools/mhr_face.py`, also used by the local studio ([m14-studio.md](m14-studio.md)).
- Local run: Linux container, Python 3.13, CPU torch 2.14.1, MHR v1.2.2 LOD1, seed 20261221, about 4.5 minutes.

## Landmarks

MHR ships no face landmark set. The rig's joints (`l_eye`, `r_eye`, `c_jaw`, …) do **not** move with the head identity coefficients (local check: 0.0 mm at head coefficient 0 = +3). The LOD1 mesh is a single closed surface with no eye or mouth openings. So the landmarks are mesh vertices, chosen once on the neutral face by geometric rules and then tracked by index:

| Landmarks | Rule on the neutral face (face frame: nose tip at origin, mm, 0.5 mm front depth raster) |
| --- | --- |
| en / ex (eye inner / outer corner) | ends of the strongest crease (depth-Laplacian valley) in x 12–58, y 26–46, per side |
| al (nose wing) | most lateral point of the strongest crease in x 14–34, y −8 to 14 (alar-facial groove) |
| ch (mouth corner) | lateral ends of the strongest crease in x −45 to 45, y −50 to −25 (mouth slit) |
| prn | nose tip (most forward point on the \|x\| < 1.5 mm midline strip of the head) |
| n, sn, sto | deepest midline point: 15–55 mm above the tip; between the tip and `ls`; between `ls` and −45 mm |
| ls, li, pg | most forward midline point of the upper lip, lower lip and chin |
| me | lowest midline point within 25 mm behind `pg` |

- The 16 indices are pinned in `tools/mhr_face.py`. The probe re-derives them and fails if any differs.
- The left and right landmarks mirror each other within 1 mm.
- Visual check of the neutral face: eye corners, nose wings and mouth corners sit on the visible features. The images were inspected locally and are not committed.
- These are geometric proxies, not palpated or ISO-defined anthropometric landmarks.

## Face measurements (metres, LOD1)

| Name | Definition | Neutral MHR mean |
| --- | --- | ---: |
| faceHeight | `n`–`me` | 127.5 mm |
| faceWidth | widest horizontal section between nose-tip and eye-corner height, using only points ≤ 90 mm behind the tip (excludes the ears) | 146.6 mm |
| jawWidth | section width halfway between `sto` and `me`, points ≤ 110 mm behind the tip | 113.4 mm |
| eyeWidth | mean of `en`–`ex` per side | 22.1 mm |
| intercanthal | `en_l`–`en_r` | 33.8 mm |
| noseWidth | `al_l`–`al_r` (alar-groove width) | 37.4 mm |
| noseHeight | `n`–`sn` | 54.9 mm |
| noseProjection | forward (z) distance from `sn` to `prn` | 15.1 mm |
| mouthWidth | `ch_l`–`ch_r` | 54.0 mm |
| lipHeight | `ls`–`li` | 15.0 mm |

The eye width comes from crease ends, so it is probably shorter than a palpebral-fissure measurement.

## Results (local run)

### Tracking check (24 held-out faces)

On each held-out face (head ~ N(0, 1)), every landmark is re-detected with the same rules. The table gives the front-plane distance between the re-detected point and the tracked vertex.

| Landmark | Median | 90th percentile | Max | Over 5 mm |
| --- | ---: | ---: | ---: | ---: |
| al | 2.7 mm | 3.3 mm | 3.6 mm | 0 / 48 |
| ch | 1.3 mm | 2.3 mm | 4.3 mm | 0 / 48 |
| en | 0.4 mm | 5.6 mm | 6.7 mm | 8 / 48 |
| ex | 2.4 mm | 14.5 mm | 27.3 mm | 16 / 48 |
| n | 1.9 mm | 3.7 mm | 15.0 mm | 1 / 24 |
| ls / li | 0 mm | 3.9 / 13.6 mm | 14.6 / 24.6 mm | 2 / 3 of 24 |
| me | 0.5 mm | 3.5 mm | 11.1 mm | 2 / 24 |

- For the three worst faces, I looked at the re-detected and tracked points by eye (images local, not committed). In all three, the tracked vertex still sat on the feature and the **re-detection** had failed. On one face, `ex` jumped to a crease near the nose. On another, `ex` went past the eye. On the third, `li` landed on the upper lip. The search windows are fixed in millimetres for the mean face and do not adapt to other proportions.
- So the large maxima measure the weakness of the check more than the tracking error. This was **not** verified for every face. Treat the eye-corner landmarks, `ex` above all, as the least certain.

### Linear map (240 training / 60 held-out faces)

| Measurement | Training range | Test RMSE | Test R² |
| --- | --- | ---: | ---: |
| faceHeight | 100–170 mm | 0.34 mm | 0.999 |
| faceWidth | 130–171 mm | 0.79 mm | 0.989 |
| jawWidth | 80–146 mm | 1.59 mm | 0.978 |
| eyeWidth | 19.9–24.4 mm | 0.04 mm | 0.997 |
| intercanthal | 27.7–39.6 mm | < 0.001 mm | 1.000 |
| noseWidth | 29.8–47.2 mm | < 0.001 mm | 1.000 |
| noseHeight | 46.6–65.4 mm | 0.09 mm | 0.999 |
| noseProjection | 8.5–21.8 mm | < 0.001 mm | 1.000 |
| mouthWidth | 46.4–67.4 mm | < 0.001 mm | 1.000 |
| lipHeight | 4.0–23.7 mm | 0.15 mm | 0.999 |

Distances between tracked vertices are exactly linear, because MHR identity is a linear blendshape. Only the section widths (face, jaw) are not.

The singular values of the map are 14.8 to 0.32 mm per unit of head coefficient. The smallest directions are expensive to reach.

### Controls (16 held-out bases, coefficients clipped to ±3)

The bases are head samples clipped to ±2.

- **Hold mode** changes one measurement and keeps the other nine fixed.
- **Natural mode** takes the minimum-norm step for the chosen measurement only. The others follow the correlations learned by the linear map.

| Control | Delta | Hold: target error max after refinement | Hold: worst drift of the other nine | Hold: coefficients per mm | Hold: bases over ±3 at the one-shot step | Natural: coefficients per mm | Natural: largest side effects (median) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| faceHeight | ±5 mm | 0.34 mm | 0.99 mm | 0.16 | 0 / 32 | 0.10 | jaw +2.2, face width +1.5 mm |
| faceWidth | ±4 mm | 2.58 mm | 0.83 mm | 0.31 | 0 / 32 | 0.13 | jaw +4.7, face height +2.0 mm |
| jawWidth | ±5 mm | 1.66 mm | 0.64 mm | 0.18 | 0 / 32 | 0.08 | face width +2.3, face height +1.5 mm |
| eyeWidth | ±1 mm | < 0.01 mm | 1.29 mm | **2.45** | 2 / 32 | 1.26 | face height +6.1, jaw +5.3 mm |
| intercanthal | ±2 mm | 0.04 mm | 2.02 mm | 1.37 | 2 / 32 | 0.40 | face width +3.6, jaw +3.0 mm |
| noseWidth | ±2 mm | 0.12 mm | 3.18 mm | **2.04** | 7 / 32 | 0.30 | jaw +3.2, face height +2.7 mm |
| noseHeight | ±3 mm | 0.02 mm | 0.36 mm | 0.45 | 0 / 32 | 0.30 | face height +5.7, face width +1.5 mm |
| noseProjection | ±2 mm | 0.03 mm | 1.40 mm | 1.24 | 0 / 32 | 0.44 | lip height −2.7, nose width −1.7 mm |
| mouthWidth | ±3 mm | 0.19 mm | 2.40 mm | 1.28 | 8 / 32 | 0.29 | face height +4.6, jaw +4.4 mm |
| lipHeight | ±2 mm | < 0.01 mm | 0.73 mm | 0.63 | 0 / 32 | 0.26 | face height +1.1, nose width +1.0 mm |

"Coefficients per mm" is the norm of the head-coefficient change per millimetre at the linear map. In natural mode, every target was reached within 0.01 mm after 3 measured steps.

- Vertices outside the head mask moved **0.0 mm** for every control: head identity is local (as in m13).
- **Hold mode is expensive for eye width, nose width, intercanthal distance and mouth width.** Holding everything else fixed needs 1.3–2.5 coefficient units per millimetre and pushes some bases to the ±3 clip. The faces then move far from the MHR mean. In natural mode the same change costs 2–7 times less, and the face stays closer to the statistical shape space.
  - This supports the owner's preference of realism over slider convenience. The studio therefore defaults to natural mode, with hold as an option.
- **Eye width hardly varies** in MHR's head space: SD 0.8 mm in training, and eye scaling is locked upstream (step 1). In natural mode, +1 mm of eye width brings a median +6 mm of face height, so the face mostly grows as a whole. Read this control as weak.
- Natural-mode side effects are correlations in MHR's head identity space as sampled here. They are not rules about real faces, and not preferences.

## Studio integration

The studio ([m14-studio.md](m14-studio.md)) shows the ten face measurements as millimetre sliders, natural mode by default, with a "hold the others" checkbox.

Head shape also moves the top of the head. A +2 mm mouth change moved stature by 2–5 mm in a local test. So after each face edit the studio re-solves the body to restore the seven body measurements; in the test they were back within 0.41 mm. The 20 raw head coefficients stay available under an "advanced" fold.

## Limitations

- LOD1, neutral expression and rest pose only. Expressions (72 MHR blendshapes) would move the lip and eye landmarks; they are not used.
- The landmark rules are tuned to the mean face. The tracking check suggests that fixed vertices follow features better than the rules re-detect them, but this rests on a visual check of 3 faces.
- Face measurements were learned at the mean body and zero neck scale. Body and neck changes can move `me` and the jaw section, because neck scaling deforms the area under the jaw (step 1).
- No comparison with anthropometric data or standards. No realism claim beyond "stays inside MHR's sampled range".
- No beauty, attractiveness, ethnicity or "ideal proportion" interpretation. The controls change geometry to values the user enters.
