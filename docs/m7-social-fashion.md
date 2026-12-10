# M7 social fashion: conformity and differentiation

## Literature
- Berger and Heath (2007), Where Consumers Diverge from Others: Identity Signaling and Product Domains, https://doi.org/10.1086/519142. Four studies support context-dependent divergence in identity-symbolic domains including hairstyles. Not a universal preference or a causal estimate for Japanese beauty.
- Acerbi et al. (2012), https://doi.org/10.1371/journal.pone.0032541. Trait/preference coevolution; a different mechanism from the present fixed response functions.
- A note on fashion cycles, novelty, and conformity, https://researchportal.port.ac.uk/en/publications/a-note-on-fashion-cycles-novelty-and-conformity/. Abstract-level review.
- Apriasz et al. (2016), The Hunt Opinion Model, https://doi.org/10.1371/journal.pone.0166323. Publisher HTML model section reviewed. Asymmetric two-group q-voter interactions, with cycles under certain cross-link conditions. Our logistic aggregate model is independent, not a replication of their stochastic network model, critical thresholds or periods.
- Demand cycles and heterogeneous conformity preferences (2021), https://www.sciencedirect.com/science/article/pii/S0022053121000697. Abstract reviewed; publisher full text unavailable.

## Independent illustrative model
Let a,b be current style shares in two hypothetical groups. Both conform within their group; B conforms to A, A diverges from B. Targets are sigmoid(w(a-.5)-c(b-.5)) and sigmoid(w(b-.5)+c(a-.5)). Update both simultaneously as x_next=x+r(target-x), 0<=r<=1. This is a deterministic, two-option aggregate response model, with no measured groups, traits, network, demographics or month calibration. Group weight affects reported total only. Set anti=false for symmetric conformity; cross=0 for decoupling. The exact symmetric initial state remains fixed. No actual user is assigned a group.

## Sensitivity and local stability
At the symmetric equilibrium (.5,.5), the discrete Jacobian has diagonal 1+r(w/4-1), off-diagonal +/-rc/4. Eigenvalue modulus equals sqrt((1+r(w/4-1))^2+(rc/4)^2). Local instability if modulus>1; does not alone prove a limit cycle. In the continuous-time analogue the real part is w/4-1; for w=2 the equilibrium is locally stable. A coarse discrete update can create oscillations not supported by the continuous limit. If discrete updates represent actual behavior, this is a modeling assumption rather than automatically a numerical error.

Fixed synthetic initial a=.6, b=.5, aggregate group A weight=.2, total rescaled time=200, report latter half. Oscillation diagnostic is range and upward .5 crossings; no rigorous periodic orbit proof.
| w,c | r | A share range | rescaled mean crossing interval | local eigen modulus |
|---|---:|---:|---:|---:|
| 2,12 | .25 | .4312 | 2.7214 | 1.1524 |
| 2,12 | .10 | .0022 | 2.0542 | .9962 |
| 2,12 | .025 | 0 | n/a | .9903 |
| 6,10 | .25 | .7374 | 4.8000 | 1.2870 |
| 6,10 | .10 | .6311 | 4.3045 | 1.0794 |
| 6,10 | .025 | .5603 | 3.9740 | 1.0144 |

For w=6,c=10,r=.25, A/B ranges ~.7374, aggregate range .5764, 21 upward crossings over the latter 400 steps. With anti=false, cross=0 or exactly symmetric initial state, observed late ranges zero for the tested defaults. Not a universal claim about parameter space. Step sensitivity demonstrates why the first model case must not be presented as robust recurrence. No physical timescale, fitted parameters, empirical prediction or causal inference.

Run node tests/social-fashion-benchmark.cjs. Five unit callbacks and sensitivity calculations executed in JS isolate. Formal CI pending. No UI integration. Future: independent implementation of the published q-voter rules with stochastic replications, explicit update schedule and comparison to paper; collect consented or licensed group-level data before inference. Aggregate search interest cannot identify social influence or assign people to groups. Individual preference should be separate; distinctiveness is optional, not a prescribed beauty goal.
