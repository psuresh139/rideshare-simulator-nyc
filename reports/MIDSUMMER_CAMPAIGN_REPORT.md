# Midsummer validation campaign — 1,000 completed runs

The authorized campaign completed **1,000/1,000 runs with zero failures**, using 20 validation seeds across full six-hour scored windows. Timing choices were selected on the complete first block and frozen before the arrival/pickup blocks. All artifacts were byte-verified; every request is terminal and every vehicle finishes idle. Held-out seeds and historical April data were not used.

This is an exploratory validation campaign. It reuses the same seed roles for selection and robustness, so intervals are not independent confirmation of the selected method. The synthetic scenario remains one eight-zone, 40-car Midsummer-inspired neighborhood.

The baseline paired intervals include zero for both primary metrics: this campaign does not establish adaptive service superiority over the tuned fixed cadence. The selected adaptive rule makes **49.3% fewer candidate builds** and **+3.1% more assignment solves** than the selected fixed rule. Reference-engine runtime includes graph/scoring work and invariant/event-loop overhead; this is not a production speed claim. The immediate joint-assignment control remains in the comparison.

The tested risk scorer has a consistent **service tradeoff** across its 16 comparisons: mean capped wait falls by about **11–17 seconds**, while completion falls by about **0.9–1.3 percentage points**. All corresponding pointwise intervals are below zero for both outcomes. This describes the fixed weight-0.5 scorer in this scenario, not every uncertainty-aware matching method. It does not dominate mean scoring.

## What ran

| Block | Runs | Controlled comparison |
|---|---:|---|
| Timing selection | 180 | Four fixed + four adaptive candidates + immediate joint assignment × 20 seeds |
| Arrival robustness | 180 | Selected fixed/adaptive + immediate, three other arrival models × 20 seeds |
| Pickup risk | 640 | Four arrival models × two pickup CVs × fixed/adaptive × mean/risk scoring × 20 seeds |

There are **80 underlying arrival episodes**, not 1,000 independent events: policy and travel-condition variants reuse those episodes. They contain 85,263 unique scored requests and produce 1,065,861 scored request evaluations across methods/settings. No extra historical observations are implied.

## Timing selection and baseline

The declared completion-first validation rule chose **fixed-5-mean** and **adaptive-0-mean**. The adaptive guard settings remain exactly those in the scenario file. Risk weight stays 0.5 service units; no risk-specific retuning occurred.

| Method | Mean completion % | Mean capped wait seconds | Mean solves | Mean graph builds |
|---|---:|---:|---:|---:|
| adaptive-0-mean | 89.476 | 315.948 | 1113.0 | 2922.7 |
| adaptive-1-mean | 89.450 | 319.132 | 968.0 | 2817.7 |
| adaptive-2-mean | 89.366 | 321.547 | 818.0 | 2811.9 |
| adaptive-3-mean | 89.325 | 320.539 | 826.0 | 2780.6 |
| fixed-15-mean | 89.360 | 317.224 | 890.7 | 1921.2 |
| fixed-30-mean | 89.276 | 319.414 | 686.5 | 961.3 |
| fixed-5-mean | 89.455 | 316.273 | 1079.2 | 5761.4 |
| fixed-60-mean | 88.784 | 327.515 | 439.8 | 481.2 |
| immediate-mean | 89.443 | 315.960 | 1171.2 | 2397.6 |

Selected adaptive minus selected fixed: completion **+0.021 [-0.136, +0.179] percentage points**, capped wait **-0.325 [-2.798, +1.941] seconds**. Brackets are pointwise paired bootstrap intervals, conditional on the validation choices.

## Arrival and pickup conditions

Positive completion deltas and negative wait deltas favor the alternative. Each contrast has 20 paired episodes.

| Block | Contrast | Completion delta pp [95% interval] | Capped wait delta seconds [95% interval] |
|---|---|---:|---:|
| arrival-bursty | adaptive_vs_fixed | +0.020 [-0.119, +0.181] | +1.406 [-0.450, +3.324] |
| arrival-bursty | immediate_vs_fixed | +0.023 [-0.118, +0.165] | +0.638 [-0.903, +2.314] |
| arrival-bursty | adaptive_vs_immediate | -0.003 [-0.160, +0.155] | +0.767 [-1.126, +2.518] |
| arrival-independent | adaptive_vs_fixed | +0.031 [-0.117, +0.177] | -0.444 [-1.996, +1.219] |
| arrival-independent | immediate_vs_fixed | +0.026 [-0.128, +0.178] | +0.388 [-1.564, +2.337] |
| arrival-independent | adaptive_vs_immediate | +0.005 [-0.114, +0.125] | -0.832 [-2.264, +0.869] |
| arrival-persistent | adaptive_vs_fixed | -0.034 [-0.161, +0.084] | +1.004 [-0.743, +2.605] |
| arrival-persistent | immediate_vs_fixed | -0.037 [-0.226, +0.170] | +0.403 [-1.175, +2.068] |
| arrival-persistent | adaptive_vs_immediate | +0.003 [-0.122, +0.123] | +0.601 [-1.887, +2.771] |
| risk-bursty-cv0.25 | adaptive_vs_fixed | +0.063 [-0.116, +0.250] | +0.682 [-0.952, +2.319] |
| risk-bursty-cv0.25 | risk_at_fixed | -0.931 [-1.165, -0.698] | -16.185 [-19.000, -13.482] |
| risk-bursty-cv0.25 | risk_at_adaptive | -1.052 [-1.266, -0.818] | -15.961 [-18.977, -13.288] |
| risk-bursty-cv0.25 | adaptive_vs_fixed_risk | -0.058 [-0.285, +0.173] | +0.906 [-0.843, +2.801] |
| risk-bursty-cv0.5 | adaptive_vs_fixed | +0.067 [-0.294, +0.374] | +1.638 [-0.970, +4.067] |
| risk-bursty-cv0.5 | risk_at_fixed | -0.946 [-1.209, -0.688] | -16.288 [-18.919, -13.732] |
| risk-bursty-cv0.5 | risk_at_adaptive | -1.024 [-1.334, -0.709] | -16.780 [-19.801, -14.033] |
| risk-bursty-cv0.5 | adaptive_vs_fixed_risk | -0.011 [-0.316, +0.305] | +1.147 [-0.944, +3.178] |
| risk-coupled-cv0.25 | adaptive_vs_fixed | +0.099 [-0.162, +0.373] | -1.299 [-3.062, +0.418] |
| risk-coupled-cv0.25 | risk_at_fixed | -0.929 [-1.167, -0.697] | -15.797 [-17.656, -13.954] |
| risk-coupled-cv0.25 | risk_at_adaptive | -0.949 [-1.185, -0.706] | -15.375 [-17.709, -13.241] |
| risk-coupled-cv0.25 | adaptive_vs_fixed_risk | +0.079 [-0.149, +0.328] | -0.877 [-2.446, +0.733] |
| risk-coupled-cv0.5 | adaptive_vs_fixed | +0.093 [-0.162, +0.357] | -0.409 [-2.430, +1.823] |
| risk-coupled-cv0.5 | risk_at_fixed | -1.036 [-1.329, -0.723] | -15.129 [-17.898, -12.302] |
| risk-coupled-cv0.5 | risk_at_adaptive | -1.194 [-1.462, -0.901] | -14.662 [-16.940, -12.473] |
| risk-coupled-cv0.5 | adaptive_vs_fixed_risk | -0.065 [-0.310, +0.162] | +0.058 [-1.602, +1.747] |
| risk-independent-cv0.25 | adaptive_vs_fixed | +0.158 [-0.009, +0.324] | +1.510 [-0.399, +3.380] |
| risk-independent-cv0.25 | risk_at_fixed | -1.169 [-1.496, -0.848] | -11.321 [-13.110, -9.471] |
| risk-independent-cv0.25 | risk_at_adaptive | -1.192 [-1.485, -0.892] | -14.598 [-16.524, -12.572] |
| risk-independent-cv0.25 | adaptive_vs_fixed_risk | +0.136 [-0.095, +0.366] | -1.767 [-3.299, -0.188] |
| risk-independent-cv0.5 | adaptive_vs_fixed | -0.135 [-0.352, +0.090] | +3.553 [+0.212, +6.374] |
| risk-independent-cv0.5 | risk_at_fixed | -1.271 [-1.675, -0.861] | -11.998 [-14.037, -9.897] |
| risk-independent-cv0.5 | risk_at_adaptive | -1.127 [-1.409, -0.874] | -16.497 [-19.459, -13.354] |
| risk-independent-cv0.5 | adaptive_vs_fixed_risk | +0.009 [-0.347, +0.303] | -0.947 [-3.171, +1.370] |
| risk-persistent-cv0.25 | adaptive_vs_fixed | +0.094 [-0.109, +0.307] | -0.763 [-3.054, +1.612] |
| risk-persistent-cv0.25 | risk_at_fixed | -1.026 [-1.325, -0.740] | -14.373 [-18.039, -11.007] |
| risk-persistent-cv0.25 | risk_at_adaptive | -1.059 [-1.318, -0.800] | -12.946 [-16.452, -9.703] |
| risk-persistent-cv0.25 | adaptive_vs_fixed_risk | +0.061 [-0.146, +0.256] | +0.664 [-1.354, +2.799] |
| risk-persistent-cv0.5 | adaptive_vs_fixed | -0.112 [-0.335, +0.107] | +0.928 [-1.114, +2.901] |
| risk-persistent-cv0.5 | risk_at_fixed | -1.055 [-1.335, -0.762] | -12.563 [-16.311, -8.796] |
| risk-persistent-cv0.5 | risk_at_adaptive | -1.215 [-1.504, -0.927] | -13.020 [-16.672, -9.377] |
| risk-persistent-cv0.5 | adaptive_vs_fixed_risk | -0.272 [-0.603, +0.039] | +0.471 [-1.791, +2.778] |
| timing-selection | adaptive_vs_fixed | +0.021 [-0.136, +0.179] | -0.325 [-2.798, +1.941] |
| timing-selection | immediate_vs_fixed | -0.012 [-0.134, +0.112] | -0.313 [-2.384, +1.871] |
| timing-selection | adaptive_vs_immediate | +0.033 [-0.136, +0.196] | -0.011 [-1.647, +1.961] |

## Neighborhood ripple and timing within the event

The following baseline contrasts compare selected adaptive with selected fixed. Walking is separately counted in the source artifacts; capped request wait begins only after the walk. Event labels and party links remain private to the dispatcher.

| Group | Completion delta pp [95% interval] | Capped wait delta seconds [95% interval] |
|---|---:|---:|
| background | -0.003 [-0.261, +0.257] | +0.145 [-2.760, +2.825] |
| event_inbound | -0.496 [-1.430, +0.398] | +1.406 [-4.132, +6.901] |
| event_outbound | +0.414 [-0.223, +1.071] | -2.966 [-7.215, +1.414] |
| event_outbound_park_edge | +0.039 [-1.068, +1.208] | +0.364 [-4.514, +5.838] |
| event_outbound_neighborhood | +0.948 [-0.187, +2.094] | -8.544 [-16.740, -0.728] |
| background_neighborhood | -0.235 [-0.657, +0.165] | +2.876 [-0.992, +6.791] |

| Relative minute window | Completion delta pp | Capped wait delta seconds |
|---|---:|---:|
| 0–30 | +0.021 | +0.922 |
| 30–60 | -0.040 | -2.331 |
| 60–90 | -0.399 | +2.069 |
| 90–120 | +0.174 | -2.410 |
| 120–150 | +0.116 | +2.892 |
| 150–180 | -0.098 | -0.842 |
| 180–210 | +0.112 | -6.097 |
| 210–240 | +0.204 | -1.109 |
| 240–270 | +0.052 | -0.644 |
| 270–300 | +0.072 | +5.123 |
| 300–330 | -0.059 | +0.468 |
| 330–360 | +0.000 | -1.000 |

Full window-by-stream results, scorer/timing interactions, subgroup effects and bootstrap intervals are in the machine-readable results. A benefit for event riders with a loss for background riders is a tradeoff, not an unqualified service gain. More solves or candidate builds are reported alongside service differences; runtime does not isolate scheduler quality from computation.

## Generated demand and accounting

All arrival arms target the same 1,066 expected scored requests; realized episode counts differ. Background request counts are identical across arrival arms for each seed. Within every arm/seed, tape hashes agree across policy and pickup-CV variants.

| Arrival model | Mean scored count | Episode count SD |
|---|---:|---:|
| coupled | 1066.40 | 38.86 |
| independent | 1070.50 | 38.84 |
| bursty | 1071.05 | 67.78 |
| persistent | 1055.20 | 119.08 |

## Runtime and provenance

Campaign execution: **21.14 minutes** using two workers, one numerical thread each. Comparison artifacts: **3.781 GB**. Maximum worker-process peak RSS: **118.9 MB**, a lifetime high-water mark. Audit verified **9,440 artifact files** across **240 comparison bundles**. Hashing/analysis time is separate from the simulation wall time.

- Plan hash: `16a85997d68615f40a8374fd5c1cc5a89289f8fdc77caf184b951dfc82328bad`
- Simulator source hash: `b2cae418ab05b61328d73f2a666ade1b78bbf0e2efbf5a3c5e840e9cbbf15eb8`
- Scenario hash: `8093fe84d3b340e69527354bf336ab535725553f71d9df67af0bbfb95822c5ff`
- Frozen timing selection hash: `24b937d16fcf4cb7c20a258d7242de3e5a8b1749c43a719b8b83a45b5bcb7e73`
- [Machine-readable results](MIDSUMMER_CAMPAIGN_RESULTS.json)
- [Frozen campaign plan](../configs/campaigns/midsummer_campaign_v1.json)
- Live/final campaign index

## Limits and next interpretation

Completion/wait comparisons remain simulation results under declared mode shares, pickup distributions, exogenous walking/attendance, fixed fleet and no repositioning. This campaign does not test fleet/load/density variation, learned continuation values, real street geography, latent patience or attendance feedback. Four arrival models and two pickup CVs are deliberate parameter settings, not independently sampled real-world conditions.

All uncertainty intervals are pointwise exploratory summaries. Episodes receive equal weight rather than pooling riders. The bootstrap uses PCG64 with SHA256-keyed contrast seeds; its NumPy version and analysis source hash are in the results JSON. There is no familywise adjustment, and choosing the best methods on validation can favor them. Do not call a selected policy validated for deployment or a real event. Use these results to narrow mechanisms and propose an untouched evaluation protocol; held-out execution remains locked.
