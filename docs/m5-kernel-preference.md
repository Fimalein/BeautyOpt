# Finite-candidate kernel preference spike

Implemented a separate pure JS experimental module (not yet exposed in UI). A finite candidate grid of 2–64 normalized vectors of 1–16 dimensions is assigned an RBF GP prior, with fixed hyperparameters (default length scale .5, amplitude 1, jitter 1e-6). Pairwise logistic likelihood, MAP via Newton/Cholesky/backtracking, Laplace covariance via inverse posterior Hessian. Ties fractional; skips excluded. Reject invalid candidates and observations, report convergence. Acquisition uses the same local information heuristic as the previous experiment and limits repeated queries; no claim of exact Bayesian optimization, calibrated uncertainty, or reproduction of cited ICML work. It predicts only within the supplied finite candidate set, not arbitrary continuous inputs. Independent identity and style rendering remain unchanged. No user data, persistent storage, network, or third-party code.

## Equal-budget synthetic comparison

3×3 grid, 6 fixed comparisons, 64 binary response paths exactly weighted by a BT oracle. 30 held-out candidate pairs (oracle cross-entropy, not empirical test labels). Compare nearly independent RBF prior (ell=.05; off-diagonal effectively zero on this grid) against correlated prior (.5), same amplitude and MAP method. Synthetic utility functions selected for illustration, not representative of real users. Recommendations are argmax posterior mode, ties broken by index. Does not compare active policies; no hyperparameter selection.

| Scenario | Length scale | Oracle held-out log loss | Expected regret | P(best) |
|---|---:|---:|---:|---:|
| linear | 0.05 | 0.6585 | 0.7878 | 0.3910 |
| linear | 0.5 | 0.6217 | 0.6279 | 0.4244 |
| peak | 0.05 | 0.6596 | 0.3772 | 0.8491 |
| peak | 0.5 | 0.6686 | 0.3710 | 0.8491 |
| irregular | 0.05 | 0.6954 | 0.9000 | 0.0000 |
| irregular | 0.5 | 0.7380 | 1.0155 | 0.0009 |

Run node tests/kernel-preference-benchmark.cjs. Five unit test callbacks passed in a JS isolate; exact benchmark executed in the same isolate. Formal CI pending. Next: candidate generator for two actual controls, conditional style contexts, GP vs independent BT vs active query evaluation, sensitivity to length scale, user-side randomized comparisons. The full 63-item editor includes identity and base colors; do not optimize fixed identity as style. Restrict candidate generator to actual hair/makeup controls and constraints. Distinguish user goals from trend and cost. See docs/m5-preference-research.md for literature queue.
