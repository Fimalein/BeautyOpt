# Decision record: 3D model feasibility (2026-12-10)

Keep the MIT browser app and its versioned identity/style data as a baseline. Evaluate alternative geometry backends using synthetic faces, not personal photos. Do not import third-party code, weights or assets until per-component license review and provenance are recorded.

| Candidate | License / official evidence | Role |
|---|---|---|
| Current SVG | BeautyOpt MIT | Lightweight deterministic control and UX baseline; insufficient 3D/lighting realism |
| MPFB / MakeHuman core assets | MPFB code GPLv3; core meshes, targets, skins CC0; third-party assets separately licensed. https://www.makehumancommunity.org/about/license.html ; https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.md | First candidate for manual modeling and later body expansion. Use separately installed Blender/MPFB to produce an explicitly CC0-derived mesh/morph experiment, not copy GPL code into MIT app. |
| FLAME 2023 Open | Official release page identifies CC BY 4.0 for the Open model specifically; other versions may be noncommercial. https://flame.is.tue.mpg.de/ ; https://flame.is.tue.mpg.de/modellicense.html | Alternative head fitting benchmark, statistical shape/expression. Check exact asset, attribution, texture and fitting-code terms separately. |

## Evaluation gates
1. Provenance: exact revision, asset IDs, license text, SHA-256, attribution and distribution boundaries; no external personal processing.
2. Geometry: neutral front/side rendering, face landmark correspondences, morph bounds, independent parameter effects; compare schematic baseline on identical synthetic targets.
3. Fit: held-out landmarks, multi-view consistency, rank/conditioning, residuals per feature, sensitivity to pose and noise. Distinguish fitting accuracy from real-person fidelity.
4. Styling: stable skin/eye/lip UV mapping, independent hair and cosmetics, side-by-side camera/lighting held fixed, manual correction possible.
5. Runtime: PC-first local Blender proof of concept, then evaluate browser glTF/morph target rendering; record startup, memory, interaction latency, package size and licensing. No GPU/backend requirement before evidence.
6. Decision: do not replace current renderer until a validated small 3D proof of concept demonstrates benefit. Neither candidate evaluated or integrated yet. Keep alternative renderer adapter separate; avoid adding a dependency to core until review.

Prefer MPFB for the first manual-editing proof of concept due to its CC0 core assets and body scope; FLAME 2023 Open is a useful comparison for fitting. No third-party files downloaded, copied, or tested in this change.
