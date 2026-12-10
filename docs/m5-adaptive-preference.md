# M5 adaptive preference experiment

Baseline remains six fixed comparisons. Adaptive alternative covers all three unordered pairs once, then selects a pair by approximate information gain divided by one plus previous attempts. The ridge Bradley–Terry MAP Hessian is H = 0.5 I + sum p(1-p) dd^T; inverse gives a local Laplace covariance. For a contrast d, variance is d^T H^-1 d, and the acquisition is 0.5 log(1 + p(1-p) variance). This is a local Gaussian/Fisher-information heuristic, not a reproduction of a published Bayesian optimization method or calibrated posterior confidence. Three attempts per unordered pair maximum, six total; ties are fractional labels, skips do not enter likelihood. Prefer the less-used screen orientation. Not randomized, and remaining order bias is possible.

Session format v2 stores immutable context, trial, mode, budget, observations. Import validates known trial, strict schema, identity/style validators, size and deterministically replays comparison history; legacy v1 migrates to fixed v2. No auto-saving or upload; export remains private and explicit. Imported session context does not overwrite the active editor. Scores are withheld for disconnected graphs. No multi-context pooling, automatic recommendation or user-independent beauty score.

## Exact synthetic benchmark
Run node tests/preference-benchmark.cjs. All 64 binary response paths for each six-comparison policy are enumerated and probability-weighted under an assumed true Bradley–Terry model. Four hand-selected utility vectors, equal budget. Metrics: probability of selecting true best, expected simple regret, and cross-entropy on all pairwise oracle probabilities. No user data or stochastic sampling. This is an in-model sanity check, not a real-user experiment or proof of superiority. It uses all candidate pairs for oracle predictive evaluation, not independent empirical test data.

| Scenario | Policy | P(best) | Expected regret | Oracle log loss |
|---|---|---:|---:|---:|
| monotone | fixed | 0.6608 | 0.4016 | 0.5935 |
| monotone | adaptive | 0.6608 | 0.4016 | 0.5957 |
| peak | fixed | 0.8007 | 0.3082 | 0.5850 |
| peak | adaptive | 0.8007 | 0.3082 | 0.5801 |
| nearTie | fixed | 0.3290 | 0.0876 | 0.8011 |
| nearTie | adaptive | 0.3290 | 0.0876 | 0.8144 |
| strong | fixed | 0.8206 | 0.3639 | 0.3680 |
| strong | adaptive | 0.8206 | 0.3639 | 0.3703 |

Research roadmap: compare active selection with balanced fixed and random queries over more candidate values, noisy choice, ties, skips, position bias and nonstationary preferences. Use held-out real comparisons only with consent and local storage. See docs/m5-preference-research.md for prior literature queue. This acquisition is our approximation, not an implementation of the cited ICML papers. Formal CI pending.
