# M5 pairwise preference baseline (2026-12-10)

A single experiment freezes the current identity, base palette, hair and makeup; three values from one knowledge hypothesis are rendered with only the tested parameter varying and that layer enabled. Six comparisons (all unordered pairs twice with swapped screen sides). A/B, tie, skip. Fixed schedule, NOT active learning or randomized experiment; order effects remain possible. Ties are fractional labels, not a separate tie model. Ridge-regularized Bradley–Terry estimates relative candidate utilities with lambda=0.5. No absolute beauty score, no learned population norm, no cross-experiment comparison, no prediction beyond tested values. Connectivity is diagnostic, not confidence or statistical significance. No automatic application. Scores shown only after the full schedule. Session memory only, explicit export contains sensitive identity/style and ratings; no photo/landmarks, no network, no persistent storage, no import yet. User can discard at any point.

Evaluation: synthetic ordering, swapped sides, ties/skips, disconnected observations and invalid input; real preference reliability and test-retest consistency remain unknown. Compare later to random query, balanced exhaustive baseline and adaptive selection at equal budget. Use held-out comparisons, log loss, ranking recovery (synthetic only), repeat consistency and user burden; avoid claiming utility recovery from prediction alone. Context, renderer version and uncertainty must be retained.

## Research queue (screened abstracts/project pages; not full-text systematic review)

- SIGGRAPH 2025 StableMakeup, https://doi.org/10.1145/3721238.3730702 — identity-preserving diffusion makeup transfer. Compare to SVG/MPFB, audit code, weights and dataset separately.
- ECCV 2026 MagicMakeup, https://vivocameraresearch.github.io/magicmakeup/ — region-controlled editing. Model license acceptance required per repository; do not download or integrate without review. Test untouched regions, identity, skin-tone consistency, latency.
- CVPR 2026 workshop MakeupMirror, https://www.amazon.science/publications/makeupmirror-improving-facial-attribute-preservation-in-diffusion-models-for-makeup-transfer — evaluate identity and skin color drift, not merely visual quality.
- HairEdit, 2026-10-01, https://www.sciencedirect.com/science/article/pii/S0952197626017811 — hair shape/color separation; compare reference transfer with manual morphs.
- ACM MM 2025 StePO-Rec, https://doi.org/10.1145/3746027.3755477 — knowledge-guided styling and preference/trend reranking; trend is a separate optional objective, never personal preference evidence.
- Artificial Intelligence 2025, On preference learning based on sequential Bayesian optimization with pairwise comparison, https://doi.org/10.1016/j.artint.2025.104400 — active query selection.
- ICML 2025 Bayesian Optimization from Human Feedback: Near-Optimal Regret Bounds, https://proceedings.mlr.press/v267/kayal25a.html — comparison-based BO candidate, not implemented.
- ICML 2026 What Does Preference Learning Recover from Pairwise Comparison Data?, https://proceedings.mlr.press/v306/pukdee26a.html — examine BT recovery assumptions and model misspecification.
- 2026-12 preprint Reconstruct and Verify, https://arxiv.org/abs/2612.12476 — recent one-step diffusion transfer; unreviewed claims, not implemented.

Trend tracking: distinguish research trends (methods, papers, benchmarks) from style trends (time, geography, sources, sampling), and keep both separate from user's feedback. Do not scrape creators or train on celebrity photos without rights. No papers, images, weights or third-party code redistributed. Next: full-text review and license audit, then preregister baseline vs method experiment before implementation.
