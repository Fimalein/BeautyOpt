# M14 step 4: fitting the MHR face to photos (Issue #58)

Status: **tested on synthetic renders, gate not passed, not built into the studio.** The face is set by hand measurements, like the body. `tools/mhr_photo_fit.py` is an experiment: nothing in the studio or the static site uses it.

No photo of a person was used at any point. All images are untextured clay renders of random heads.

## Question and decision rule

Do photos add enough over hand measurements alone? The rule was agreed with the owner and committed (`723bfde`) before the first run on these GNM faces:

- on 16 unseen GNM faces, three views plus three hand measurements must have a mean error at least **25 % lower** than the same measurements alone, **and**
- a lower error on at least **14 of 16** faces.
- Otherwise the photo feature is dropped.

## Result

CI run [51345527624](https://github.com/Fimalein/BeautyOpt/actions/runs/51345527624), head `723bfde`. Mean error on 16 GNM faces, exact measurements:

| Method | Mean | Worst face | Change vs measurements only | Faces improved |
| --- | ---: | ---: | ---: | ---: |
| Mean face, nothing entered | 2.01 mm | 3.23 mm | +17 % | 4 / 16 |
| Three hand measurements only | 1.71 mm | 2.62 mm | reference | |
| + three views, landmarks calibrated on MHR only | 1.43 mm | 2.07 mm | −16 % | 14 / 16 |
| + front view only | 1.38 mm | 2.08 mm | −19 % | 16 / 16 |
| **+ three views (gate)** | **1.38 mm** | 1.96 mm | **−19.2 %** | **15 / 16** |

**Not passed:** the face count was met (15 of 16), the error reduction was not (19.2 % against 25 %). With 1 mm (SD) reading errors on the measurements the reduction was 18.4 %, so the conclusion is the same.

What this does and does not say:
- Photos did help, consistently but by about 0.3 mm on average.
- Two side views added nothing measurable over the front view.
- Fitting MHR directly to GNM surfaces reaches 0.65 mm (`docs/m13-body-models.md`; a separate sample, and scale was free there). MHR's shape space is therefore probably not the main limit, and this result gives no reason to swap in the GNM face.
- 16 faces are few. The true reduction could lie on either side of 25 %. The rule was fixed in advance so that this is not argued after the fact.

## Method

- **Images:** 640 px perspective renders at yaw 0 and ±25° (±5° jitter), pitch ±6°, roll ±4°, distance 1.3–1.7 m, random key light (`tests/synthetic_photo.py`).
- **Detector:** MediaPipe Face Landmarker 1.5.0 with the official float16/1 model (sha256 `64184e22…bc9ff`), run in a network namespace without network access. The first 468 points are used. Its relative depth is **not** used, because a depth-scale error was absorbed as identity in the #55 experiments.
- **Fit:** 20 head coefficients with a unit-variance prior, a shared focal length and a pose per view, by robust Gauss-Newton on reprojection error. The fit assumes 1.5 m with a 15 % soft prior.
- **Size:** focal length and head size cannot be separated in an image, so absolute size comes from the hand measurements (1 mm sigma).
- **Hand measurements:** face width, face height (nose root to chin bottom) and jaw width. They are defined from the nose-tip vertex alone (`measure3` in `tests/mhr_photo_fit_gate.py`), so they work on any mesh. They differ slightly from the studio's `faceWidth`, `faceHeight` and `jawWidth`.
- **Landmark calibration:** 24 MHR and 24 Anny faces. Anny faces are registered to MHR first (RMS 1.34 mm mean, 1.67 mm max).
- **Tuning:** one number (sigma inflation) on 8 MHR and 8 Anny faces. GNM was never used for calibration or tuning.
- **Error:** symmetric point-to-plane RMS after rigid alignment without scale, as in `tests/cross_model_fit.py`. This metric does not see features sliding along the surface, such as a slightly misplaced mouth corner.
- **Solver check:** with exact landmarks the solver recovers 12 known heads to within 0.0001 mm (`tests/mhr_photo_fit_solver_test.py`).

## First probe (superseded)

`tests/mhr_photo_fit_probe.py` compared the fit with a mean face scaled to one measured face width:

| Target faces | Scaled mean face | Three views + face width | Improved |
| --- | ---: | ---: | ---: |
| MHR (24, same model and renderer as calibration) | 3.57 mm | 1.98 mm | 24 / 24 |
| GNM (16) | 1.74 mm | 1.49 mm | 12 / 16 |
| Anny (16) | 2.41 mm | 2.10 mm | 12 / 16 |

MHR errors are vertex distances, the other two are point-to-plane, so rows are not comparable. The large gain on MHR did not carry over to other head models. Results on a model's own samples should not be used to judge photo fitting.

## Limitations

- Clay renders have no skin texture, hair, glasses, lens distortion or expression. Real photos could be easier (texture, irises) or harder (hair, expression, lighting). This was not tested.
- GNM and Anny samples follow each model's documented parameter range, not measured population statistics.
- Nothing here measures resemblance as a person would judge it, and nothing scores attractiveness.

## If this is reopened

Set a new rule before running, use new GNM seeds, and start with a single front view. Photos and landmarks must stay in memory on the user's PC and must not be saved; only an explicitly saved profile may be written.
