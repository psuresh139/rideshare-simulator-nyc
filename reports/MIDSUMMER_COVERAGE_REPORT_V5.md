# Multi-cohort service feedback — v5

Completed and verified 2,136 full-horizon simulations. Coverage gates: 0/2; contention timing gates: 0/6.

Selection uses 12 development episodes per fleet. Confirmation uses 20 fresh episodes; correlated-pickup stress uses 20 different fresh episodes. All intervals below are paired episode Student-t 95% intervals. Primary directional intersection-union tests use Holm adjustment separately for coverage and timing. Other comparisons are exploratory.

Feasible deficit candidates in development: 2. Selected: `fixed-5-forecast-weight-0-age-0-future-0.1-value-duration-deficit-0.5-1`.

## Full development tradeoff

| Duration | Age | Long deficit | Neighborhood deficit | Total completion 30/40 (%) | Long delta 30/40 (pp) | Neighborhood delta 30/40 (pp) |
|---:|---:|---:|---:|---|---|---|
| 0.0 | 0.0 | 0.0 | 0.0 | +74.719 / +88.966 | +0.000 / +0.000 | +0.000 / +0.000 |
| 0.1 | 0.0 | 0.0 | 0.0 | +78.078 / +90.241 | -14.840 / -6.699 | +0.462 / +0.032 |
| 0.2 | 0.1 | 0.0 | 0.0 | +76.636 / +89.568 | +5.636 / +4.740 | +0.003 / -0.174 |
| 0.1 | 0.0 | 0.5 | 0.5 | +74.604 / +89.595 | +12.925 / +1.012 | -0.658 / -0.199 |
| 0.1 | 0.0 | 0.5 | 1 | +74.161 / +89.603 | +11.899 / +0.978 | +0.706 / -0.158 |
| 0.1 | 0.0 | 1 | 0.5 | +73.576 / +89.359 | +15.479 / +2.557 | -1.113 / -0.379 |
| 0.1 | 0.0 | 1 | 1 | +72.708 / +89.398 | +14.989 / +2.523 | -0.565 / -0.276 |
| 0.1 | 0.0 | 2 | 1 | +70.998 / +89.119 | +17.032 / +3.666 | -1.421 / -1.050 |
| 0.1 | 0.0 | 1 | 2 | +72.552 / +89.382 | +13.709 / +2.489 | +1.281 / -0.255 |

## Primary fresh confirmation: balanced versus fixed baseline

| Fleet | Total completion (pp) | Long completion (pp) | Neighborhood completion (pp) | Capped wait (seconds) | Adjusted p | Pass |
|---|---|---|---|---|---|---|
| confirmation-f30-cv0.25 | -0.579 [-0.987, -0.170] | +12.100 [+10.735, +13.465] | +2.224 [+1.147, +3.301] | -17.391 [-20.070, -14.712] | 1 | False |
| confirmation-f40-cv0.25 | +0.923 [+0.633, +1.212] | +1.815 [+0.675, +2.956] | -0.704 [-1.445, +0.036] | -14.545 [-17.359, -11.731] | 1 | False |

## Contention timing versus fixed5: selected score

| Stress cell | Completion (pp) | Long (pp) | Neighborhood (pp) | Wait (s) | Adjusted p | Pass |
|---|---|---|---|---|---|---|
| stress-f30-independent | +0.262 [-0.089, +0.613] | +0.536 [-0.257, +1.330] | -0.037 [-0.732, +0.659] | -2.207 [-4.504, +0.090] | 0.5385 | False |
| stress-f30-neighborhood | +0.029 [-0.255, +0.314] | +0.048 [-0.773, +0.870] | -0.033 [-0.605, +0.539] | -0.591 [-2.876, +1.694] | 1 | False |
| stress-f30-district | +0.194 [-0.173, +0.562] | -0.282 [-1.103, +0.539] | +0.523 [-0.106, +1.153] | -1.569 [-4.008, +0.869] | 0.5385 | False |
| stress-f40-independent | -0.037 [-0.314, +0.240] | -0.096 [-0.574, +0.381] | -0.208 [-0.875, +0.458] | +0.165 [-1.851, +2.182] | 1 | False |
| stress-f40-neighborhood | -0.057 [-0.278, +0.163] | -0.163 [-0.715, +0.389] | +0.015 [-0.342, +0.371] | +0.956 [-1.057, +2.970] | 1 | False |
| stress-f40-district | +0.110 [-0.130, +0.349] | +0.139 [-0.399, +0.678] | +0.228 [-0.342, +0.797] | +0.836 [-1.497, +3.168] | 1 | False |

## Controls and computational comparisons

All selected-score/control effects across both CV values and three timings, and paired computational differences, are retained in the results JSON. Candidate builds, solves, and wall time are distinct costs. Wall time includes sequential execution effects and is descriptive.

The service target .90 is a feedback reference, not a quota or an achieved-service guarantee. Neighborhood-origin protection includes event and background riders; background-neighborhood coverage is evaluated separately. Past pickups are public; private streams and future demand never enter policy. Overlapping long/neighborhood memberships receive both bonuses.

No new learned-value evidence was tested. The learned gate remains closed; original held-out seeds and historical April remain reserved.

Verification: 20,792 artifact hashes, 2,435,321 independently replayed assignments/utilities, terminal conservation and duration/neighborhood metric reconstruction. Source archive and physical pairing checked.
