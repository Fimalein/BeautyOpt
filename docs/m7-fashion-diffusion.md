# M7 fashion diffusion and abandonment: theory sandbox

## Prior research on trends themselves
- Bass (1969), A New Product Growth for Model Consumer Durables, https://doi.org/10.1287/mnsc.15.5.215 — diffusion of first purchase; cumulative adoption differs from current use. The original continuous-time model is not reproduced exactly here; our bounded discrete-time version is a teaching baseline.
- Berger and Le Mens (2009), How adoption speed affects the abandonment of cultural tastes, https://pubmed.ncbi.nlm.nih.gov/19416813/ — first-name adoption in France and the US, plus evidence on perceived symbolic value and fads. Fast rise associated with quicker abandonment in that context, not a law of beauty trends or proven causation for all categories.
- Acerbi, Ghirlanda and Enquist (2012), The Logic of Fashion Cycles, https://doi.org/10.1371/journal.pone.0032541 — cultural transmission of both traits and preferences can generate adoption/abandonment cycles. Our exogenous novelty decay is NOT their coevolution model; endogenous preference dynamics are future work.
- Mathematical modeling of trend cycle: Fad, fashion and classic, https://www.sciencedirect.com/science/article/abs/pii/S0167278924004500 — formal differentiation of trend types, candidate for full review. Abstract-level only; exact model not implemented.
- Innovation Diffusion Processes: Concepts, Models, and Predictions, https://doi.org/10.1146/annurev-statistics-040220-091526 — review of diffusion and external interventions.

Literature screened through abstracts/indexed publisher summaries. Full text access to the two PMC pages and ScienceDirect was blocked in this environment. Do not claim systematic review, original-method reproduction, or estimated beauty-specific parameters.

## Models
Bass-inspired monthly discrete adoption: x_(t+1)=x_t+(1-x_t)(p+q*x_t), p+q<=1. x is cumulative adoption, with normalized potential population 1. No reversals; can describe first adoption, not loss of current usage. A falling sales/new-adoption flow is distinct from a declining cumulative stock.

Independent illustrative reversible model: x_(t+1)=x_t+(1-x_t)(p+q*x_t)exp(-k*t)-d*x_t. x is current usage share, d is constant abandonment hazard, k is exogenous decay in novelty; p,q phenomenological. Allows re-adoption in later periods. One-period transitions by starting state, closed population, no cross-group heterogeneity, no individual or network model. No claim that p and q isolate advertising or imitation causally. It has no endogenous recurrence mechanism and cannot establish why real trends rise or fall.

All parameters are arbitrary engineering choices in [0,1], p+q<=1, not estimated values. 60 months, x0=0. Run node tests/fashion-diffusion-benchmark.cjs.

| Synthetic case | peak month within 60 | peak share | month 60 share |
|---|---:|---:|---:|
| Bass first adoption | 60 | 100.00% | 100.00% |
| Reversible rise-fall | 17 | 49.32% | 5.21% |
| Faster novelty decay | 12 | 21.40% | 0.20% |
| Low abandonment and slow novelty decay | 21 | 95.31% | 93.26% |

No independent empirical validation. A long-lasting curve over 60 months is not proof of permanent classic status. Do not fit a normalized search index as an adoption share.

## Identification result
Given x_t=x, x_(t+1)=y, net change delta=y-x equals adoption flow A minus abandonment flow B. Since 0<=A<=1-x and 0<=B<=x, feasible B lies between max(0,-delta) and min(x,1-x-delta). For x=.3 and y=.4, A=.1,B=0 and A=.4,B=.3 produce exactly the same observed stock. Repeated cross-sectional shares identify net change, not gross flows or their causes, absent further assumptions. Longitudinal individual transitions (consented and protected) or separate adoption/abandonment counts are needed to resolve this ambiguity. Search indices are even less informative about these flows.

## Next experiments
1. Collect public permitted Google Trends CSV using docs/m7-empirical-pilot.md; keep raw data local. It measures interest only.
2. Collect licensed/consented adoption observations with sampling design; explicitly separate cohorts and cross-sectional from panel data.
3. Compare out-of-time baseline, Bass for first adoption, reversible and preference coevolution models for current use; report uncertainty and identifiability. For fad/classic classification obtain longitudinal duration evidence and predefine thresholds; no arbitrary trend grades.
4. Simulate observation noise and confounding; use holdout and sensitivity to parameters and initial conditions. Avoid causal claims from correlation or aggregate data alone.

Five unit callbacks passed in a JS isolate, benchmark cases calculated in the same isolate. Formal CI pending. Sandbox module only; no app UI, trend recommendation, data acquisition, or fitted parameters yet.
