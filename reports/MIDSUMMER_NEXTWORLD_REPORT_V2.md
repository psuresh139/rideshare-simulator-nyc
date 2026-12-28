# Midsummer next-world campaign v2

Completed **1,100 full-horizon runs**, zero failures, in 25.90 minutes; retained 670.0 MB of losslessly compressed comparison artifacts.

## Main interpretation

The risk/urgency audit exposes an age-selection and expiration tradeoff. Supply and pickup geography materially change service. Adaptive timing mostly remains close to fixed timing while using about half as many candidate builds; one opposed-shock wait advantage fails the higher-variability transfer gate. The strongest fresh result comes from a simple public-information continuation control: +3.33 pp completion / −31.4 seconds wait at 30 cars, and +1.36 pp / −14.2 seconds at 40 cars, relative to their separately frozen baselines.

This control combines expected demand, current idle geography and a trip-duration discount. Its gain does not isolate anticipation, spatial value or learning. The next useful slice is a small duration-only/static-value ablation and frozen transfer of this control across timing and uncertainty; learned value deserves consideration after those stronger optimization controls.

## Design and what changed

The current question is whether waiting and adaptive batching improve service over a frozen five-second fixed cadence, under pickup uncertainty and changing fleet/spatial demand conditions. Fixed five seconds and adaptive rule 0 (queue 2, maximum interval 15 seconds, age guard 45 seconds) come from v1 and are not retuned by world. Immediate joint matching is retained.

Public diagnostics record age, deadline slack, predicted pickup risk, feasible opportunities passed over, idle supply and contention. Urgency adds weight × age/patience to the risk score; this changes the objective explicitly. No scorer sees audit labels, actual future approaches, future requests or driver release schedules.

Development seeds 2001–2010 select urgency weight **0.3** by completion first, then capped wait. Seeds 3001–3020 independently evaluate nine world cells × five frozen methods. All primary runs use pickup CV 0.25. Transfer uses fresh 4001–4020 and CV 0.50; anticipation uses fresh 6001–6020 at CV 0.25 when their gates open. Original seeds 9001–9040 and historical April remain reserved.

Fleet 30/40/50 changes initial stock only, with identical requests. Pickup dispersal 0/40/70% changes outbound origins with ready times/destinations fixed; occupied duration follows the remapped OD matrix, and original access delays are explicitly readiness lags. This is not the combined literal-walking scenario. Regional together/independent/opposed shocks act on derived outbound intensities for P1+N1 and P2+N2, holding marginal means/variance/persistence fixed; P3+N3, inbound and background paths are shared across those three arms. Total-system variance can change.

All comparisons pair complete episodes. Intervals below are pointwise 95% Student-t intervals on episode differences, with failures contributing 600 seconds to capped wait. Completion is percentage points (pp); negative wait differences are beneficial. Regime selection and multiple comparisons are exploratory. A shared fleet-40/pickup-40 anchor is duplicated for block readability and is never counted as independent evidence.

Initial fleet allocation in zone order P1, P2, P3, N1, N2, N3, O1, O2: 30 cars: [4, 4, 3, 4, 4, 3, 4, 4]; 40 cars: [5, 5, 4, 5, 5, 4, 6, 6]; 50 cars: [6, 6, 5, 6, 6, 5, 8, 8].

The 11 full-horizon engineering preflight runs and four supplemental cardinality-audit runs are separate from the campaign count. Their development outcomes do not select transfer or anticipation effects.

## 1. Risk and urgency diagnosis

| Timing / score vs mean | Completion Δ pp [95% CI] | Capped wait Δ seconds [95% CI] |
|---|---:|---:|
| fixed-5-risk | -0.937 [-1.343, -0.530] | -14.948 [-19.616, -10.280] |
| fixed-5-urgency-age-0.15 | +0.369 [+0.012, +0.727] | +23.435 [+19.234, +27.636] |
| fixed-5-urgency-age-0.3 | +0.239 [-0.376, +0.855] | +33.805 [+27.932, +39.679] |
| adaptive-0-risk | -0.755 [-1.117, -0.393] | -17.355 [-20.064, -14.646] |
| adaptive-0-urgency-age-0.15 | +0.071 [-0.350, +0.492] | +21.192 [+17.902, +24.481] |
| adaptive-0-urgency-age-0.3 | +0.353 [-0.184, +0.891] | +34.907 [+30.042, +39.773] |

Mean counts and public decision diagnostics per development episode:

| Method | Completed | Expired | Assigned cancel | Selected age (s) | Predicted late risk | Expired after being passed over |
|---|---:|---:|---:|---:|---:|---:|
| adaptive-0-mean | 939.4 | 107.1 | 28.3 | 83.8 | 0.026 | 107.0 |
| adaptive-0-risk | 931.3 | 125.3 | 18.2 | 51.6 | 0.020 | 125.3 |
| adaptive-0-urgency-age-0.15 | 940.0 | 110.9 | 23.9 | 104.3 | 0.020 | 110.6 |
| adaptive-0-urgency-age-0.3 | 943.1 | 110.0 | 21.7 | 119.2 | 0.023 | 109.9 |
| fixed-5-mean | 938.8 | 106.8 | 29.2 | 83.7 | 0.027 | 106.8 |
| fixed-5-risk | 928.6 | 127.5 | 18.7 | 51.7 | 0.020 | 127.3 |
| fixed-5-urgency-age-0.15 | 942.7 | 113.6 | 18.5 | 106.6 | 0.020 | 113.5 |
| fixed-5-urgency-age-0.3 | 941.3 | 111.1 | 22.4 | 117.6 | 0.023 | 111.1 |

Fixed risk scoring lowers selected age while increasing mean served approach from 189.0 to 198.5 seconds. Its wait reduction therefore coincides with a younger served mix and more pre-assignment expirations. Public opportunity counts identify requests exposed to competition; they do not establish that all such failures were avoidable.

A supplemental public-graph audit on development seed 2001 found **zero dispatches smaller than maximum feasible cardinality** across fixed/adaptive × mean/risk (4418 dispatches). In that episode the loss is consistent with ranking and subsequent fleet evolution, rather than choosing smaller matchings. This one-episode check does not rule out cardinality effects elsewhere. See [cardinality audit](MIDSUMMER_RISK_CARDINALITY_V2.json).

A separate two-step distribution calculation makes the mechanism explicit: serving the older request first yields 1.940 expected completions versus 1.000 for young first, but raises capped wait from 315.0 to 358.2 seconds. Mean/risk favor young; urgency favors old. It establishes a possible ranking failure and an objective tradeoff, not full-world dominance. See [toy parameters and calculation](MIDSUMMER_RISK_TOY_V2.json).

## 2–3. Fleet, pickup dispersal and regional co-movement

Context under fixed mean scoring. Queue and idle averages are observed at scheduler checks, not time-weighted supply estimates. Contention is the fraction of dispatch checks with a driver having multiple candidate requests.

| World | Mean requests | Completion % | Capped wait s | Idle at checks | Feasible queue at checks | Contention % |
|---|---:|---:|---:|---:|---:|---:|
| fleet-30 | 1066.0 | 73.19 | 392.7 | 1.93 | 1.01 | 72.1 |
| fleet-40 | 1066.0 | 87.89 | 310.1 | 6.63 | 0.71 | 49.4 |
| fleet-50 | 1066.0 | 95.87 | 246.8 | 13.85 | 0.43 | 31.2 |
| pickup-0 | 1066.0 | 86.98 | 313.5 | 6.60 | 0.71 | 49.3 |
| pickup-0.4 | 1066.0 | 87.89 | 310.1 | 6.63 | 0.71 | 49.4 |
| pickup-0.7 | 1066.0 | 88.62 | 304.8 | 6.69 | 0.71 | 49.7 |
| regional-together | 1053.6 | 88.23 | 306.6 | 6.73 | 0.69 | 46.9 |
| regional-independent | 1054.0 | 88.33 | 305.2 | 6.67 | 0.68 | 47.0 |
| regional-opposed | 1066.2 | 87.67 | 311.8 | 6.54 | 0.71 | 48.7 |

Secondary exploratory intervention contrasts under fixed mean scoring (same episode seeds; these do not select transfer rules):

| Intervention vs anchor | Completion Δ pp [95% CI] | Capped wait Δ s [95% CI] |
|---|---:|---:|
| fleet-30 vs fleet-40 | -14.704 [-15.220, -14.187] | +82.604 [+78.892, +86.316] |
| fleet-50 vs fleet-40 | +7.973 [+7.576, +8.371] | -63.207 [-66.309, -60.106] |
| pickup-0 vs pickup-0.4 | -0.910 [-1.195, -0.625] | +3.460 [+0.828, +6.093] |
| pickup-0.7 vs pickup-0.4 | +0.724 [+0.461, +0.986] | -5.292 [-7.106, -3.479] |
| regional-together vs regional-independent | -0.102 [-1.001, +0.797] | +1.386 [-4.093, +6.865] |
| regional-opposed vs regional-independent | -0.660 [-1.608, +0.289] | +6.671 [+1.855, +11.488] |

Regional generator audit after execution. Normalized request-count residuals remove each area’s known bin-specific mean before measuring descriptive co-movement. Bins within an episode are dependent; this is a generator check, not a bin-level significance test. Expected per-area demand is equal by construction; finite 20-episode sample means can differ.

| Regional relationship | Latent state correlation | Count-residual correlation | Empirical stay probability | Total request SD |
|---|---:|---:|---:|---:|
| together | +1.000 | +0.330 | 0.817 | 53.7 |
| independent | +0.019 | +0.037 | 0.803 | 42.8 |
| opposed | -1.000 | -0.307 | 0.817 | 35.9 |

### Fleet pressure

| World / method vs fixed mean | Completion Δ pp [95% CI] | Capped wait Δ s [95% CI] | Builds Δ % | Solves Δ % |
|---|---:|---:|---:|---:|
| fleet-30 / adaptive-0-mean | +0.126 [-0.209, +0.460] | +0.106 [-2.705, +2.918] | -53.1 | +5.3 |
| fleet-30 / immediate-mean | +0.074 [-0.228, +0.376] | -1.533 [-4.422, +1.357] | -61.0 | +7.5 |
| fleet-30 / fixed-5-urgency-age-0.3 | -0.704 [-1.110, -0.298] | +44.272 [+41.057, +47.486] | -0.1 | -1.4 |
| fleet-30 / adaptive-0-urgency-age-0.3 | -0.616 [-0.967, -0.266] | +43.205 [+40.001, +46.410] | -53.2 | +3.8 |
| fleet-40 / adaptive-0-mean | +0.310 [+0.095, +0.526] | -1.113 [-3.046, +0.821] | -49.1 | +3.9 |
| fleet-40 / immediate-mean | +0.144 [-0.121, +0.408] | -1.980 [-4.273, +0.314] | -58.4 | +8.7 |
| fleet-40 / fixed-5-urgency-age-0.3 | +0.169 [-0.136, +0.474] | +33.428 [+30.195, +36.660] | +0.0 | +0.1 |
| fleet-40 / adaptive-0-urgency-age-0.3 | +0.353 [+0.087, +0.618] | +34.096 [+30.177, +38.016] | -49.1 | +4.1 |
| fleet-50 / adaptive-0-mean | +0.161 [-0.053, +0.374] | -0.124 [-2.266, +2.018] | -47.0 | +0.4 |
| fleet-50 / immediate-mean | +0.020 [-0.170, +0.209] | -0.478 [-2.371, +1.416] | -57.2 | +9.1 |
| fleet-50 / fixed-5-urgency-age-0.3 | +0.532 [+0.300, +0.764] | +12.171 [+8.815, +15.528] | +0.0 | +0.4 |
| fleet-50 / adaptive-0-urgency-age-0.3 | +0.464 [+0.214, +0.714] | +13.664 [+9.858, +17.470] | -46.9 | +1.1 |

### Pickup dispersal

| World / method vs fixed mean | Completion Δ pp [95% CI] | Capped wait Δ s [95% CI] | Builds Δ % | Solves Δ % |
|---|---:|---:|---:|---:|
| pickup-0 / adaptive-0-mean | +0.047 [-0.204, +0.297] | -0.303 [-2.729, +2.123] | -49.3 | +3.1 |
| pickup-0 / immediate-mean | +0.066 [-0.177, +0.310] | -0.866 [-3.228, +1.496] | -58.5 | +8.0 |
| pickup-0 / fixed-5-urgency-age-0.3 | +0.081 [-0.195, +0.357] | +34.655 [+30.760, +38.550] | +0.0 | -0.8 |
| pickup-0 / adaptive-0-urgency-age-0.3 | -0.008 [-0.241, +0.226] | +34.700 [+30.026, +39.373] | -49.2 | +3.3 |
| pickup-0.4 / adaptive-0-mean | +0.310 [+0.095, +0.526] | -1.113 [-3.046, +0.821] | -49.1 | +3.9 |
| pickup-0.4 / immediate-mean | +0.144 [-0.121, +0.408] | -1.980 [-4.273, +0.314] | -58.4 | +8.7 |
| pickup-0.4 / fixed-5-urgency-age-0.3 | +0.169 [-0.136, +0.474] | +33.428 [+30.195, +36.660] | +0.0 | +0.1 |
| pickup-0.4 / adaptive-0-urgency-age-0.3 | +0.353 [+0.087, +0.618] | +34.096 [+30.177, +38.016] | -49.1 | +4.1 |
| pickup-0.7 / adaptive-0-mean | +0.170 [-0.026, +0.366] | -0.535 [-2.609, +1.539] | -48.9 | +3.6 |
| pickup-0.7 / immediate-mean | +0.056 [-0.257, +0.369] | -0.238 [-2.035, +1.560] | -58.3 | +8.4 |
| pickup-0.7 / fixed-5-urgency-age-0.3 | -0.028 [-0.195, +0.138] | +33.285 [+30.162, +36.409] | +0.0 | -0.2 |
| pickup-0.7 / adaptive-0-urgency-age-0.3 | +0.317 [-0.021, +0.656] | +33.023 [+29.574, +36.473] | -48.9 | +3.8 |

### Regional co-movement

| World / method vs fixed mean | Completion Δ pp [95% CI] | Capped wait Δ s [95% CI] | Builds Δ % | Solves Δ % |
|---|---:|---:|---:|---:|
| regional-together / adaptive-0-mean | +0.230 [-0.054, +0.514] | -0.962 [-3.010, +1.086] | -49.3 | +3.2 |
| regional-together / immediate-mean | +0.047 [-0.241, +0.334] | -0.468 [-3.039, +2.103] | -58.8 | +8.3 |
| regional-together / fixed-5-urgency-age-0.3 | +0.149 [-0.239, +0.536] | +30.294 [+26.144, +34.444] | +0.0 | -0.4 |
| regional-together / adaptive-0-urgency-age-0.3 | +0.255 [-0.120, +0.629] | +29.004 [+24.358, +33.649] | -49.4 | +3.4 |
| regional-independent / adaptive-0-mean | +0.041 [-0.260, +0.342] | +0.614 [-1.453, +2.681] | -49.3 | +3.3 |
| regional-independent / immediate-mean | +0.089 [-0.155, +0.333] | +0.945 [-1.639, +3.529] | -58.7 | +8.3 |
| regional-independent / fixed-5-urgency-age-0.3 | +0.381 [+0.017, +0.746] | +31.492 [+27.818, +35.167] | -0.0 | -0.4 |
| regional-independent / adaptive-0-urgency-age-0.3 | +0.147 [-0.174, +0.468] | +31.171 [+27.565, +34.778] | -49.4 | +3.3 |
| regional-opposed / adaptive-0-mean | +0.166 [-0.042, +0.375] | -2.593 [-4.855, -0.330] | -49.2 | +3.8 |
| regional-opposed / immediate-mean | +0.179 [-0.026, +0.383] | -1.543 [-4.316, +1.231] | -58.4 | +9.0 |
| regional-opposed / fixed-5-urgency-age-0.3 | +0.281 [+0.035, +0.527] | +31.755 [+27.534, +35.975] | +0.0 | +0.0 |
| regional-opposed / adaptive-0-urgency-age-0.3 | +0.255 [+0.001, +0.508] | +32.505 [+28.685, +36.326] | -49.2 | +4.0 |

Dispersal intervention effects on event riders and neighborhood background riders under fixed mean scoring (secondary exploratory paired contrasts):

| Pickup world vs 40% anchor / group | Completion Δ pp [95% CI] | Capped wait Δ s [95% CI] |
|---|---:|---:|
| pickup-0 / event_outbound | -3.109 [-4.253, -1.965] | +5.550 [-0.529, +11.629] |
| pickup-0 / background_neighborhood | -0.873 [-1.669, -0.077] | +5.316 [+1.063, +9.569] |
| pickup-0.7 / event_outbound | +1.053 [-0.264, +2.371] | -3.037 [-8.655, +2.581] |
| pickup-0.7 / background_neighborhood | +1.036 [+0.277, +1.796] | -9.631 [-13.379, -5.882] |

Pickup ripple contrasts for adaptive mean versus fixed mean (exploratory subgroup intervals):

| Offsite share / group | Completion Δ pp [95% CI] | Capped wait Δ s [95% CI] |
|---|---:|---:|
| 0% / event_outbound | +0.805 [+0.026, +1.585] | -2.494 [-7.664, +2.677] |
| 0% / background_neighborhood | -0.106 [-0.423, +0.212] | +1.940 [-1.155, +5.036] |
| 40% / event_outbound | +0.214 [-0.482, +0.910] | -1.308 [-6.421, +3.805] |
| 40% / background_neighborhood | +0.532 [-0.077, +1.140] | -2.017 [-5.539, +1.505] |
| 70% / event_outbound | +0.566 [-0.465, +1.596] | -1.796 [-5.872, +2.279] |
| 70% / background_neighborhood | +0.276 [-0.242, +0.795] | -0.650 [-4.233, +2.934] |

## 4. Frozen transfer gate

Qualification was declared before execution: either a positive lower completion bound with nonpositive upper wait bound, or a negative upper wait bound with lower completion bound at least −0.2 pp. At most two distinct regimes transfer, sorted by completion difference then wait. Selection multiplicity limits the primary evidence; fresh transfer is the check.

Gate status: **complete**. 1 exploratory contrasts qualify; 1 distinct regimes were selected.

- regional-opposed: adaptive-0-mean vs fixed-5-mean; fresh CV 0.50 completion Δ +0.008 [-0.339, +0.354] pp, wait Δ -1.517 [-4.058, +1.024] s. Joint gate passes: **False**.

## 5. Anticipation and learned value gate

A measured opportunity requires at least 1% of scored requests to expire after being feasible but passed over, and contention on at least 10% of dispatch checks. The first two eligible predeclared regimes are used. Within each, the completion-first best existing public policy is frozen as baseline; the only addition is a fixed 0.2 service-unit, 900-second declared-mean continuation heuristic. It values destination demand relative to idle supply, discounted by pickup plus occupied time, minus staying value. This is a simple model-based control, not a learned value function.

| Candidate regime | Passed-over expirations / requests % | Dispatch contention % | Eligible |
|---|---:|---:|---|
| fleet-30 | 24.22 | 73.3 | True |
| fleet-40 | 9.92 | 55.7 | True |
| regional-together | 9.70 | 53.0 | True |
| regional-opposed | 10.12 | 51.3 | True |

- Fresh anticipation in fleet-30, versus adaptive-0-mean: completion Δ +3.333 [+2.925, +3.740] pp, wait Δ -31.360 [-35.144, -27.576] s; joint gate passes: **True**.

- Fresh anticipation in fleet-40, versus adaptive-0-urgency-age-0.3: completion Δ +1.356 [+1.087, +1.626] pp, wait Δ -14.172 [-17.176, -11.169] s; joint gate passes: **True**.

Separate training protocol justified for consideration. No learned model was trained.

The continuation control discounts pickup plus occupied duration, while the original immediate baseline gives occupied duration zero objective cost. A constant-value/duration-only control and a static spatial value control should precede attribution of the gain specifically to demand anticipation or learned driver value. Those are proposed next ablations; they were not added after observing this campaign.

## Verification, interpretation limits and rerun

Reconciled 1,100 complete run manifests, 20,200 artifact hash checks, 8,706,774 invariant sweeps and 1,433,855 terminal request evaluations including warm-up/continuation. All methods in each comparison share one tape. Retained fixtures confirm fleet-tape equality, pickup fixed timestamps/destinations, the exact shared physical anchor and unchanged regional streams across all 20 validation seeds.

These are synthetic mechanism experiments in an eight-zone closed district. Fleet initial placement, demand intensity, public patience, deterministic occupied travel, location-only access and a two-area shock law constrain interpretation. They do not estimate real Midsummer service, prove global policy optimality, or justify learned value from a single promising subgroup. Queue diagnostics establish observed opportunities and associations; the toy isolates a possible mechanism, not the cause of every expiration.

Source hash: `c66ab0b844db7116c0465bd6a5076a987ce24223c7f182e16f3418003d8824d9`. Frozen plan: [midsummer_nextworld_v2.json](../configs/campaigns/midsummer_nextworld_v2.json). Full numeric summaries: [results JSON](MIDSUMMER_NEXTWORLD_RESULTS_V2.json). Campaign index: index. Original v1 outputs remain intact.

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python scripts/run_nextworld_campaign.py --output artifacts/campaigns/NEW_IMMUTABLE_NAME
PYTHONPATH=src .venv/bin/python scripts/analyze_nextworld_campaign.py
```

A rerun requires the exact source/scenario/orchestration versions in the frozen plan and a fresh experiment workspace with the retained preflight bundle; the archived execution source is in the campaign directory. Frozen plans and output directories cannot be reused for changed protocols.
