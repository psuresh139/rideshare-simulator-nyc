# Overnight throughput–coverage frontier and shared pickup delays — v4

Completed **4,960 full-horizon runs**, zero simulation failures, in 2.37 hours; 2.863 GB retained before final analysis.

## Answer to the core question

The 75% retention target is assessed separately from improvements in overall service and long-trip coverage. At 30 cars it retains 59.6% of the selected throughput policy’s gain, with total completion +2.28 pp, long-trip completion +5.53 pp and capped wait -18.3 seconds versus the baseline (adaptive0, CV .25). At 40 cars it retains 59.9% of the selected throughput policy’s gain, with total completion +0.78 pp, long-trip completion +3.25 pp and capped wait -6.8 seconds versus the baseline (adaptive0, CV .25).

The protected two-point-coverage policy meets the full prespecified retention/service test in **0/2 fleet regimes** after Holm adjustment (fleets: none). This test requires positive total completion gain, lower capped wait, at most a two-percentage-point long-trip completion loss, and retention of at least 75% of the selected throughput policy’s gain on independent confirmation episodes.

The frozen adaptive rule passes its protected-policy service test in **0/6 stress cells** after Holm adjustment. Shared-delay timing and interaction tests jointly support a stronger adaptive advantage in **0/4 shared-delay cells** (cells: none). A timing benefit under a shared law alone is not attributed to correlation without the difference-in-differences test.

The tables below quantify the tradeoff even where the joint claim fails. These are synthetic mechanism results for this coefficient grid and adaptive rule; failure does not prove no other controller or objective can work.

## Frozen experiment and interpretation

The same eight-zone park/neighborhood archetype runs through warm-up, six scored hours, continued demand and full drain. Fleet 30/40, fixed5/adaptive0/immediate dispatch and pickup CV .25/.50 are retained. Adaptive0 uses feasible queue threshold 2, maximum interval 15 seconds and age guard 45 seconds. Original held-out seeds 9001–9040 and historical April remain reserved.

Development uses 20 seeds 13001–13020, two fleet stocks and a 4×4 grid: duration coefficient 0/.05/.10/.20 and long-trip public age bonus 0/.10/.20/.40. The bonus applies only to predicted passenger duration >900 seconds. It changes utility; it does not enforce a service quota. Long-trip targets use per-fleet development point estimates and are tested on fresh data.

Four labeled slots yield **3 distinct policies**; duplicates are never rerun as independent evidence. Confirmation uses 60 fresh seeds 14001–14060 across both CVs, fleets and three timings. Stress uses another 60 fresh seeds 16001–16060 across three dependence laws, both fleets and fixed/adaptive timing, at CV .50. Policies freeze before either later stage; no reselection after seeing confirmation.

Common pickup models hold each fixed candidate/time query’s rounded lognormal marginal mean/CV law unchanged. The shared Gaussian variance fraction is .5, AR(1) persistence .8 and bin width 900 seconds. Neighborhood states are shared by P1+N1, P2+N2, P3+N3, O1, O2; district mode shares one state everywhere. Realized shared states stay private. Assigned/served travel averages may differ because policy and supply evolve endogenously; marginal preservation does not imply matched selected averages.

Primary directional tests use the maximum component p-value for an intersection-union claim, then Holm adjustment within separately prespecified families (coverage 2 cells, timing 6, interactions 4), α=.05. Descriptive intervals below are two-sided 95% Student-t, by independent episode. Other policy/stratum comparisons are exploratory. Every failure contributes 600 seconds to capped all-request wait.

## Selected frontier points

| Slot | Duration weight | Long age bonus | Development long Δ pp: 30 / 40 cars |
|---|---:|---:|---:|
| baseline | 0 | 0 | +0.00 / +0.00 |
| coverage_2pp | 0.2 | 0.1 | +4.63 / +4.49 |
| coverage_5pp | 0.2 | 0.1 | +4.63 / +4.49 |
| throughput | 0.1 | 0 | -15.94 / -7.40 |

## Development frontier (selection data only)

Each cell reports 30 / 40 cars. Completion changes are percentage points; wait changes are seconds. These 20-seed means selected the policies and are not independent evidence.

| Duration weight | Long age bonus | Total completion Δ pp | Long completion Δ pp | Capped wait Δ s |
|---:|---:|---:|---:|---:|
| 0 | 0 | +0.00 / +0.00 | +0.00 / +0.00 | +0.00 / +0.00 |
| 0 | 0.1 | -3.39 / -1.44 | +17.97 / +9.66 | +10.96 / +6.77 |
| 0 | 0.2 | -4.12 / -1.80 | +20.08 / +10.60 | +14.80 / +8.12 |
| 0 | 0.4 | -5.95 / -2.62 | +22.10 / +11.14 | +21.67 / +12.61 |
| 0.05 | 0 | +3.41 / +1.06 | -14.09 / -7.07 | -31.23 / -13.87 |
| 0.05 | 0.1 | -0.29 / -0.24 | +15.14 / +8.72 | -7.34 / -3.09 |
| 0.05 | 0.2 | -0.99 / -0.34 | +17.73 / +9.91 | -5.73 / -1.98 |
| 0.05 | 0.4 | -2.93 / -1.20 | +20.25 / +10.47 | +2.27 / +1.81 |
| 0.1 | 0 | +4.02 / +1.35 | -15.94 / -7.40 | -35.29 / -15.61 |
| 0.1 | 0.1 | +1.18 / +0.26 | +11.87 / +8.00 | -12.56 / -3.94 |
| 0.1 | 0.2 | +0.11 / +0.07 | +15.71 / +9.10 | -9.69 / -4.30 |
| 0.1 | 0.4 | -1.60 / -0.72 | +19.49 / +10.22 | -3.17 / -1.69 |
| 0.2 | 0 | +4.06 / +1.15 | -19.21 / -9.46 | -36.05 / -14.73 |
| 0.2 | 0.1 | +2.44 / +0.67 | +4.63 / +4.49 | -18.35 / -5.56 |
| 0.2 | 0.2 | +1.24 / +0.28 | +12.86 / +8.16 | -13.20 / -5.36 |
| 0.2 | 0.4 | -0.10 / -0.31 | +16.74 / +9.23 | -9.26 / -3.30 |

The `throughput` slot is the highest-completion point in the declared development grid; it may include protection if that improves the development objective. Pure duration-only controls are included in the full development grid. The full grid and all dominance tradeoffs are retained in results JSON.

## Independent confirmation: adaptive0, CV .25

| Fleet / point vs baseline | Total completion Δ pp [95% CI] | Capped wait Δ s [95% CI] | Long completion Δ pp [95% CI] | Gain retained, point estimate |
|---|---:|---:|---:|---:|
| 30 / throughput | +3.820 [+3.607, +4.032] | -34.010 [-35.920, -32.100] | -14.984 [-15.760, -14.209] | 100.0% |
| 30 / coverage_2pp | +2.275 [+2.053, +2.498] | -18.280 [-19.961, -16.598] | +5.530 [+4.865, +6.196] | 59.6% |
| 30 / coverage_5pp | +2.275 [+2.053, +2.498] | -18.280 [-19.961, -16.598] | +5.530 [+4.865, +6.196] | 59.6% |
| 40 / throughput | +1.298 [+1.113, +1.484] | -15.048 [-16.578, -13.517] | -7.303 [-7.883, -6.723] | 100.0% |
| 40 / coverage_2pp | +0.778 [+0.616, +0.940] | -6.812 [-8.152, -5.473] | +3.250 [+2.661, +3.839] | 59.9% |
| 40 / coverage_5pp | +0.778 [+0.616, +0.940] | -6.812 [-8.152, -5.473] | +3.250 [+2.661, +3.839] | 59.9% |

Primary coverage gate for the two-point target, including the paired 75%-retention contrast:

| Fleet | Unadjusted intersection p | Holm p | Pass |
|---|---:|---:|---|
| 30 | 1 | 1 | False |
| 40 | 0.9999 | 1 | False |

## Confirmation timing: identical protected score

Exploratory paired comparisons against fixed five-second dispatch, with the same protected score in every arm. Immediate dispatch still uses joint assignment; it is not greedy matching. Negative wait changes favor the listed timing. These descriptive intervals are not additional primary gates.

| Fleet / pickup CV / timing vs fixed | Completion Δ pp [95% CI] | Wait Δ s [95% CI] | Long completion Δ pp [95% CI] |
|---|---:|---:|---:|
| 30 / 0.25 / adaptive | +0.059 [-0.104, +0.222] | -0.609 [-2.067, +0.849] | +0.334 [-0.388, +1.057] |
| 30 / 0.25 / immediate | +0.132 [-0.027, +0.291] | -0.820 [-2.131, +0.492] | +0.083 [-0.561, +0.726] |
| 30 / 0.5 / adaptive | +0.198 [+0.018, +0.377] | -0.462 [-2.190, +1.265] | +0.447 [-0.133, +1.026] |
| 30 / 0.5 / immediate | +0.007 [-0.155, +0.169] | +0.692 [-0.644, +2.028] | +0.406 [-0.264, +1.077] |
| 40 / 0.25 / adaptive | +0.116 [-0.007, +0.240] | -0.384 [-1.541, +0.772] | +0.175 [-0.312, +0.662] |
| 40 / 0.25 / immediate | +0.065 [-0.048, +0.177] | +0.379 [-0.796, +1.555] | +0.384 [-0.085, +0.852] |
| 40 / 0.5 / adaptive | +0.070 [-0.112, +0.252] | +0.016 [-1.389, +1.420] | +0.516 [-0.049, +1.081] |
| 40 / 0.5 / immediate | -0.086 [-0.278, +0.106] | +0.299 [-0.972, +1.570] | +0.334 [-0.114, +0.781] |

## Correlated pickup stress: protected policy, adaptive vs fixed

| Fleet / pickup law | Completion Δ pp [95% CI] | Wait Δ s [95% CI] | Long completion Δ pp [95% CI] | Holm primary p | Pass |
|---|---:|---:|---:|---:|---|
| 30 / independent | -0.164 [-0.348, +0.020] | +0.400 [-0.986, +1.786] | +0.157 [-0.479, +0.794] | 1 | False |
| 30 / neighborhood | +0.087 [-0.087, +0.260] | -0.788 [-1.956, +0.380] | -0.290 [-0.814, +0.235] | 0.54663 | False |
| 30 / district | +0.196 [+0.052, +0.340] | -0.638 [-1.904, +0.628] | +0.024 [-0.615, +0.662] | 0.63469 | False |
| 40 / independent | +0.200 [+0.025, +0.374] | -0.721 [-1.894, +0.452] | +0.988 [+0.468, +1.507] | 0.55874 | False |
| 40 / neighborhood | -0.084 [-0.255, +0.088] | +0.232 [-0.972, +1.436] | -0.470 [-0.955, +0.016] | 1 | False |
| 40 / district | +0.076 [-0.102, +0.254] | -0.146 [-1.032, +0.740] | +0.326 [-0.107, +0.758] | 1 | False |

Interaction: a negative difference means shared delay improves adaptive’s wait effect relative to the independent arm.

| Fleet / shared law vs independent | Wait difference-in-differences s [95% CI] | Holm p | Joint support for stronger timing advantage |
|---|---:|---:|---|
| 30 / neighborhood | -1.188 [-3.079, +0.703] | 0.42714 | False |
| 30 / district | -1.038 [-2.735, +0.659] | 0.42714 | False |
| 40 / neighborhood | +0.953 [-0.712, +2.618] | 1 | False |
| 40 / district | +0.575 [-0.849, +1.999] | 1 | False |

## Computation and neighborhood ripple

| Fleet / pickup law, protected policy | Candidate builds Δ % | Assignment solves Δ % | Candidate edges Δ % |
|---|---:|---:|---:|
| 30 / independent | -52.0 | +5.5 | +6.2 |
| 30 / neighborhood | -52.1 | +5.4 | +5.9 |
| 30 / district | -52.0 | +5.4 | +6.5 |
| 40 / independent | -48.5 | +3.4 | +22.0 |
| 40 / neighborhood | -48.5 | +3.5 | +22.0 |
| 40 / district | -48.6 | +3.3 | +22.2 |

Neighborhood background service under adaptive0/CV .25 (exploratory; same riders paired across policies):

| Fleet / point | Completion Δ pp [95% CI] | Capped wait Δ s [95% CI] |
|---|---:|---:|
| 30 / throughput | +1.583 [+0.994, +2.171] | -36.857 [-40.086, -33.628] |
| 30 / coverage_2pp | -0.061 [-0.619, +0.498] | -23.334 [-26.271, -20.397] |
| 30 / coverage_5pp | -0.061 [-0.619, +0.498] | -23.334 [-26.271, -20.397] |
| 40 / throughput | -0.288 [-0.654, +0.078] | -10.897 [-13.185, -8.609] |
| 40 / coverage_2pp | -0.634 [-0.967, -0.301] | -6.875 [-9.128, -4.621] |
| 40 / coverage_5pp | -0.634 [-0.967, -0.301] | -6.875 [-9.128, -4.621] |

## Verification and limits

Verified the exact declared 4,960-run matrix, 640 immutable comparison bundles, 49,120 byte hashes, 38,499,026 engine invariant checks and 6,509,580 terminal request evaluations. Independently replayed **5,682,839 actual pickup draws and selected utilities**, vehicle locations/status, passenger durations, strict deadlines and final drain. Reconstructed primary and all duration-band metrics from raw ledgers. All fixture pairings across fleet/CV/dependence and all seed roles reconcile.

86 tests and 22 full-horizon preflight runs passed before execution, including exact legacy/zero-term parity, stationary matched marginal/spatial/temporal pickup laws, privacy, strict pairing, selection constraints and Holm calculations. The source/config archive and frozen plan retain execution provenance. No learned model or new historical dataset is used.

The age bonus may miss coverage targets under a different world; the experiment measures those misses. This study does not establish hard service guarantees, optimality over all possible dispatch rules, or real-event performance. Common congestion affects pickup only, on the declared time scale. More cases or a different coefficient grid must be a new protocol, not a continuation search until a win appears.

Source hash: `c8e0e821a011c419707de5b9cad6afad64c047259cd34919bb044a4a6bc680ec`. [Frozen plan](../configs/campaigns/midsummer_frontier_v4.json), [full numeric results](MIDSUMMER_FRONTIER_RESULTS_V4.json), [verified simulation index](../artifacts/campaigns/midsummer-frontier-v4/index.json), [verification record](../artifacts/campaigns/midsummer-frontier-v4/verification.json).
