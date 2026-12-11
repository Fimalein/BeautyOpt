# M6 installed MPFB deformation sweep

## Observed inventory evidence
PR #28, workflow run https://github.com/Fimalein/BeautyOpt/actions/runs/48690359422, passed with Blender 4.2.22 and MPFB 2.0.18. 1258 compressed targets, 245 lexical opposite pairs, 106 head-name-hint pairs. Head-name hints include expression targets and are not validated identity mappings. The earlier nose local-X affected-span proxy was reproduced, 0.054086 / 0.054286 / 0.055886 in local mesh units at negative/neutral/positive. Reset RMS zero. No anatomical measurement or visual review.

## Predefined six-pair sweep
| BeautyOpt candidate | Observed installed stem | Primary local axis |
|---|---|---|
| noseWidth | nose/nose-scale-horiz | X |
| noseLength | nose/nose-scale-vert | Z |
| mouthWidth | mouth/mouth-scale-horiz | X |
| chinLength | chin/chin-height | Z |
| faceWidth | head/head-scale-horiz | X |
| faceHeight | head/head-scale-vert | Z |

These are hypotheses, not supported mappings. Head-scale targets may change head/scalp and ears beyond the intended face outline. The two axes are mesh-coordinate hypotheses; no independent landmark or anatomical axis verification yet.

Load each observed pair at zero weight into a disposable neutral synthetic mesh. Remove modifiers only on that fixture, preserve original topology, sample signed relative weights -1,-0.5,0,0.5,1. Check finite coordinates, nonzero endpoints, full-mesh reset, midpoint linearity within 1e-6 local units, and equivalence of actual bridge profile min/default/max. Keep previous pairs at zero. For each pair report affected-vertex count (union of endpoint displacement supports with threshold 1e-8), all three local coordinate spans over that support at each step, maximum endpoint displacement, residuals and strict monotonicity of the primary span. A non-monotone proxy is a result, not a reason to reverse or change the selected axis post hoc. Technical CI success does not imply semantic correctness.

No body or personal data, coordinates or mesh exported. Counts and aggregate spans from synthetic mesh only. No new external assets or dependencies. Actual run pending at PR creation. No additional mappings approved. Next: define independent landmark/region metrics and fixed camera review; then evaluate cross-control effects and bilateral eye controls rather than equating whole-eye scale with eye width or height. The probe must remain separate from production mapping.
