# M6 reuse-first decision: 3DMM fitting and FaceFit-MPFB (2026-12-11)

## Established literature
- Blanz & Vetter, A Morphable Model for the Synthesis of 3D Faces, SIGGRAPH 1999: https://shapemodelling.cs.unibas.ch/gravis-site-archive/Sigg99.html . Shape/texture basis and image fitting are established, not novel here.
- Inequality-constrained 3D Morphable Face Model Fitting: https://pmc.ncbi.nlm.nih.gov/articles/PMC10823595/ . Regularized landmark fitting, constraints, multi-frame fitting; useful comparison of fitting formulations.
- Identity-Expression Ambiguity in 3D Morphable Face Models: https://arxiv.org/abs/2109.14203 . Identity/expression ambiguity motivates neutral expressions and multiple views.
- eos: https://github.com/patrikhuber/eos and https://patrikhuber.github.io/eos/doc/ . Existing camera/shape fitting and landmark correspondence support for supported face models; not an MPFB adapter.
- FLAME: https://flame.is.tue.mpg.de/ and https://flame.is.tue.mpg.de/modellicense.html . Face shape/expression model; official site reports FLAME 2023 Open CC-BY-4.0, older model terms differ. Verify exact package/terms and dependencies before use.
- DECA: https://arxiv.org/abs/2012.04012 . Single-image regressors and expression-dependent detail; distinct topology from MPFB.
- MICA: https://github.com/Zielon/MICA (ECCV 2022). Metrical face reconstruction; separate code, weights and training-data terms pending. These are alternatives/benchmarks, not approved dependencies.

Abstracts, official pages and repository metadata inspected, not systematic full-text review or reproduction.

## Direct reuse candidate
https://github.com/VGCLUB/facefit-mpfb — public GPL-3.0-family prototype. Developer reports Blender 4.2.3 / MPFB 2.0.18 / CPU MediaPipe. README reports 57 landmark-to-vertex correspondences, orthographic frontal projection and similarity alignment, bounded ridge least squares for about 48 sliders, optional monocular depth, silhouette and vertex refinement, UV projection and local export. Reported 5.49% to 3.07% interocular-normalized landmark RMS is one private stylized CG reference, not a real-human benchmark. Texture-assisted landmark evaluation is explicitly biased; monocular depth is weak; correspondence calibration is approximate.

Read-only connector inspection of upstream files (blob SHAs, not a pinned repository revision):
- README.md 371f91002da821b301a71217e4a3dc7229319e79
- requirements.txt 7fed076cd7a8b67bab030b92f6e7a3e468f29ee2 — unpinned or minimum-version dependencies, including MCP, MediaPipe, NumPy, SciPy, Pillow, OpenCV and ONNX Runtime.
- facefit/mcp_server.py b9698c2915b90f120e19f16c97da16fdfe854f1c — tool definitions expose reference paths, state loading/saving, render/export paths; default host 127.0.0.1 and port 9876 configurable. No assertion of actual bind/auth security from this file alone.
- data/mp_to_mpfb.json 5db8c905ff9205bdb7bc80c0f5952741cdfa2b2c — declares auto-calibration on default MPFB render with MediaPipe/raycast. File existence inspected, not validated or copied.

## Decision
Pause redundant from-scratch face fitting implementation; evaluate FaceFit first. Preserve existing independent MPFB bridge and synthetic diagnostics as reproducibility checks. GPL upstream may be used separately as an external tool; do not copy code, correspondence data or assets into MIT BeautyOpt or bundle/link without license review. Separate processes do not by themselves resolve every licensing question. No clone, execution, downloads, personal data, installation or MCP registration performed.

Before runtime: pin commit, audit dependencies, scripts/model URLs/checksums, separate code/weight/assets licenses, inspect socket bind/auth/commands and filesystem writes. Use disposable isolated local environment without secrets, external network after provisioning, restrict accessible input/output directories and do not allow arbitrary agent file paths. No automatic ethnicity/age macro search, stylization, symmetry refinement or texture projection in baseline. Use manually set synthetic neutral macro state. Preserve private original photos and models locally, no GitHub artifacts.

Evaluation stages:
1. Synthetic licensed neutral MPFB render and known slider perturbations, fixed front and oblique views; no personal image. Measure independent held-out landmark/contour errors and known geometry/slider recovery, not just training landmarks.
2. Compare default head vs slider-only fit; use explicit neutral-expression and camera assumptions, test repeatability, locked sliders, asymmetry, scale/depth ambiguity, memory and CPU runtime. Verify version compatibility and files written.
3. Only after owner approval, test private real frontal/oblique photos locally; allow manual correction and retain original fit. Do not bake makeup/lighting into neutral identity by default.
4. If acceptable, use an external adapter with explicit version, coordinate conventions, immutable identity, controlled paths and no automatic import of arbitrary outputs. If not acceptable, compare FLAME/eos or independent minimal solver guided by literature.

## Existing BeautyOpt experiment result
PR #30 https://github.com/Fimalein/BeautyOpt/actions/runs/48714997668: six controls on one registered full 3D mesh, all 64 sign orthants rank six, maximum column-normalized condition 1.79056, maximum raw condition 18.3744; known-sign recovery max weight error 1.1218e-6, one 1% relative L2 synthetic noise draw 0.0006408, superposition maximum coordinate residual 1.0729e-7 and reset zero. No actual photo fit, unknown sign recovery or anatomical validation. The full-mesh result is not evidence of projected landmark identifiability. Largest observed endpoint cosine among these controls was chinLength/faceHeight 0.49961; largest support overlap faceWidth/faceHeight 0.94519. Overlap is not collinearity.
