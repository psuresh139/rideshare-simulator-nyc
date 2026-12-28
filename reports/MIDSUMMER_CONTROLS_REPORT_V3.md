# Continuation controls and frozen transfer — v3

Completed **800 full-horizon runs**, zero failures, 17.27 minutes, 463.5 MB retained comparison artifacts. All original held-out seeds 9001–9040 and historical April remain reserved.

## Main interpretation

Development selects `duration` on the `mean` base. Independent confirmation compares duration, static and full continuation directly; fresh transfer tests the frozen score under all three dispatch rules and both pickup CVs. The full model passes 1/4 comparisons required to open the learned-value gate. The predeclared learned-value gate is closed; no training was opened.

The frozen duration rule passes the primary service gate in 12/12 transfer contrasts. Timing alternatives with that score pass 0/8 joint comparisons against fixed five seconds. Adaptive timing reduces candidate builds by about half while modestly increasing solves; counts and time costs remain distinct.

The throughput objective has a material trip-length allocation tradeoff: at 30 cars, >900-second passenger trips change completion by -18.79 pp; at 40 cars, >900-second passenger trips change completion by -9.97 pp. These are exploratory strata, but large losses should be assessed alongside aggregate gains before changing the objective or training a value model.

## What was executed

This campaign implements all three next priorities: explain the earlier continuation gain, separate score from waiting on direct paired controls, and assess whether an independent learned-value study is warranted. It keeps the eight-zone Midsummer world, fleet proportions, request generation, patience and physical travel rules fixed.

The experiment uses 160 development runs (7001–7010; two bases × four controls × two fleets), 160 independent confirmation runs (8001–8020; four controls × two fleets), and 480 transfer runs on a third fresh range (11001–11020; baseline/selected score × fixed5/adaptive0/immediate × CV .25/.50 × two fleets). The same twenty transfer seeds are deliberately paired across timing, CV and stock. Confirmation outcomes cannot reselect the transfer control.

Development freezes common base **mean** and nonzero control **duration** by completion first, then capped wait, pooling both fleet regimes equally. Weight 0.2, horizon 900 seconds, scarcity scale 8 and urgency 0.30 are declared before outcomes; there is no coefficient retuning.

## The four scoring controls

Every continuation score adds `0.2 × [exp(-(pickup+occupied)/900) V(destination, expected return time) − exp(-15/900) V(current zone, now+15)]` to the same selected base. Feasible edges, solver, actual travel and cancellations are shared.

| Control | Value signal | Information excluded |
|---|---|---|
| Baseline | No continuation term | No continuation forecast |
| Duration | Constant V=1 everywhere | No zone demand, clock, pending queue or idle counts |
| Static | Known whole-window mean request rate per zone, scaled by 8 and capped at 1 | No current clock, pending queue or idle counts |
| Full | Exact v2 horizon mean demand + surviving current pending, divided by 8 × (1+current idle) | No realized future demand, travel, private labels or release schedules |

The duration control has unit value; static values can be lower. Equal coefficient/upper bound is not equal average bonus amplitude. Static-versus-duration differences combine spatial shape and signal magnitude. Full combines time, queues and supply; this four-control study does not isolate those components individually.

All reported uncertainty uses paired independent episodes with pointwise 95% Student-t intervals. Completion differences are percentage points; negative capped-wait differences help. Every failed request contributes its full 600-second patience to wait. Comparisons and method selection remain exploratory, with fresh confirmation and transfer providing the distinct checks.

## Independent mechanism confirmation

| Fleet / control vs baseline | Completion Δ pp [95% CI] | Capped wait Δ seconds [95% CI] |
|---|---:|---:|
| 30 / duration | +4.078 [+3.726, +4.429] | -36.470 [-39.831, -33.108] |
| 30 / static | +3.435 [+3.120, +3.751] | -31.262 [-33.884, -28.640] |
| 30 / full | +3.386 [+3.059, +3.714] | -31.039 [-33.515, -28.564] |
| 40 / duration | +1.212 [+1.019, +1.406] | -14.408 [-17.013, -11.802] |
| 40 / static | +0.832 [+0.510, +1.155] | -8.002 [-10.935, -5.069] |
| 40 / full | +0.985 [+0.612, +1.359] | -10.254 [-12.918, -7.591] |

Full versus the stronger cheap controls (the predeclared learning gate):

| Fleet / full vs comparator | Completion Δ pp [95% CI] | Capped wait Δ s [95% CI] | Joint gate |
|---|---:|---:|---|
| 30 / duration | -0.691 [-0.962, -0.420] | +5.430 [+2.899, +7.961] | False |
| 30 / static | -0.049 [-0.356, +0.258] | +0.222 [-2.048, +2.492] | False |
| 40 / duration | -0.227 [-0.503, +0.049] | +4.153 [+2.450, +5.856] | False |
| 40 / static | +0.153 [-0.140, +0.446] | -2.252 [-4.170, -0.334] | True |

## Frozen score transfer and direct timing controls

Selected `duration` versus the common `mean` baseline on identical transfer tapes. Joint gate: positive completion lower bound plus nonpositive wait upper bound, or negative wait upper bound plus completion lower bound at least −0.2 pp.

| Fleet / CV / dispatch | Completion Δ pp [95% CI] | Capped wait Δ s [95% CI] | Joint gate |
|---|---:|---:|---|
| 30 / 0.25 / fixed | +3.973 [+3.434, +4.512] | -36.807 [-40.047, -33.568] | True |
| 30 / 0.25 / adaptive | +3.998 [+3.536, +4.459] | -35.147 [-38.739, -31.556] | True |
| 30 / 0.25 / immediate | +3.995 [+3.697, +4.294] | -36.181 [-38.902, -33.460] | True |
| 30 / 0.5 / fixed | +4.030 [+3.601, +4.460] | -35.873 [-39.228, -32.518] | True |
| 30 / 0.5 / adaptive | +4.214 [+3.686, +4.742] | -35.764 [-38.828, -32.700] | True |
| 30 / 0.5 / immediate | +3.646 [+3.207, +4.084] | -34.577 [-38.401, -30.754] | True |
| 40 / 0.25 / fixed | +1.199 [+0.900, +1.499] | -15.080 [-18.004, -12.156] | True |
| 40 / 0.25 / adaptive | +1.262 [+0.848, +1.675] | -15.101 [-18.174, -12.029] | True |
| 40 / 0.25 / immediate | +1.056 [+0.680, +1.432] | -14.130 [-17.425, -10.835] | True |
| 40 / 0.5 / fixed | +1.081 [+0.610, +1.552] | -12.633 [-15.202, -10.064] | True |
| 40 / 0.5 / adaptive | +0.991 [+0.696, +1.286] | -14.579 [-16.750, -12.409] | True |
| 40 / 0.5 / immediate | +0.744 [+0.352, +1.135] | -9.850 [-12.767, -6.932] | True |

12/12 score-transfer contrasts pass the declared joint service gate.

Dispatch timing with the selected `duration` score, each versus fixed 5 seconds:

| Fleet / CV / dispatch | Completion Δ pp [95% CI] | Capped wait Δ s [95% CI] | Builds Δ % | Solves Δ % | Joint gate |
|---|---:|---:|---:|---:|---|
| 30 / 0.25 / adaptive | +0.002 [-0.317, +0.320] | -0.033 [-2.477, +2.411] | -52.0 | +5.2 | False |
| 30 / 0.25 / immediate | +0.145 [-0.158, +0.449] | -1.154 [-2.970, +0.662] | -60.1 | +7.2 | False |
| 30 / 0.5 / adaptive | +0.040 [-0.256, +0.336] | +0.560 [-1.843, +2.964] | -51.7 | +5.2 | False |
| 30 / 0.5 / immediate | -0.065 [-0.391, +0.260] | +0.671 [-1.818, +3.160] | -59.9 | +7.2 | False |
| 40 / 0.25 / adaptive | +0.236 [+0.052, +0.420] | +0.573 [-1.836, +2.982] | -48.4 | +3.2 | False |
| 40 / 0.25 / immediate | +0.007 [-0.172, +0.185] | +0.296 [-1.843, +2.435] | -57.7 | +8.5 | False |
| 40 / 0.5 / adaptive | -0.012 [-0.264, +0.240] | -2.078 [-4.116, -0.041] | -48.2 | +2.9 | False |
| 40 / 0.5 / immediate | -0.074 [-0.377, +0.230] | -0.181 [-2.281, +1.918] | -57.7 | +8.4 | False |

## Exploratory trip-length allocation audit

These are post hoc descriptive strata using the declared passenger OD matrix, not realized served duration. The bands are fixed at ≤300, 301–900 and >900 seconds; all failures remain in denominators. This checks whether throughput gains redistribute service across trip lengths. It does not change selection or the campaign gates.

| Fleet / length / control vs baseline | Mean requests | Mean completed Δ | Completion Δ pp [95% CI] | Capped wait Δ s [95% CI] |
|---|---:|---:|---:|---:|
| 30 / short<=300 / duration | 185.2 | +38.6 | +20.822 [+19.403, +22.242] | -119.509 [-127.847, -111.171] |
| 30 / short<=300 / full | 185.2 | +32.0 | +17.250 [+15.803, +18.698] | -89.733 [-94.639, -84.826] |
| 30 / medium301-900 / duration | 627.0 | +50.6 | +8.057 [+7.132, +8.981] | -45.964 [-50.502, -41.427] |
| 30 / medium301-900 / full | 627.0 | +40.6 | +6.488 [+5.680, +7.296] | -40.189 [-44.429, -35.950] |
| 30 / long>900 / duration | 245.1 | -46.0 | -18.787 [-19.912, -17.663] | +50.768 [+45.899, +55.638] |
| 30 / long>900 / full | 245.1 | -36.9 | -15.039 [-16.312, -13.767] | +37.149 [+32.942, +41.356] |
| 40 / short<=300 / duration | 185.2 | +14.8 | +8.020 [+6.819, +9.221] | -54.459 [-58.564, -50.354] |
| 40 / short<=300 / full | 185.2 | +13.1 | +7.049 [+5.809, +8.288] | -36.981 [-43.217, -30.745] |
| 40 / medium301-900 / duration | 627.0 | +22.5 | +3.594 [+2.990, +4.198] | -22.555 [-26.134, -18.977] |
| 40 / medium301-900 / full | 627.0 | +16.6 | +2.627 [+2.096, +3.158] | -17.449 [-20.390, -14.508] |
| 40 / long>900 / duration | 245.1 | -24.5 | -9.968 [-11.068, -8.869] | +36.715 [+32.605, +40.825] |
| 40 / long>900 / full | 245.1 | -19.1 | -7.766 [-8.626, -6.907] | +28.553 [+22.933, +34.172] |

## Learned-value decision

Gate: **closed_incremental_value_unestablished**. Defer training; retain duration/static/full controls and report where full has or lacks incremental benefit.

No learned model was trained. A closed gate means this bounded evidence does not establish the incremental case for training; it does not prove learning cannot help. An open gate would warrant a separate public-state/target/training protocol rather than treating a known-mean heuristic as an ML result.

## Verification and reproducibility

Verified 800 complete manifests, 14,440 artifact hashes, 5,663,318 invariant checks and 1,052,816 terminal request evaluations including warm-up and continuation. All 20 transfer seed fixtures preserve request tapes across fleet counts and preserve entire fixtures across CV. The executed source archive hash is verified.

The implementation passed 76 tests before execution. Full-horizon preflight confirms all three zero-weight controls exactly match baseline metrics. An independent check on 100 public observations reproduces the archived v2 full-control scores exactly. Defaults preserve existing scoring behavior; new mode fields change run identities as expected. Existing v1/v2 artifacts remain immutable.

The campaign freezes [its plan](../configs/campaigns/midsummer_controls_v3.json), [selection](../artifacts/campaigns/midsummer-controls-v3/selection.json), [conditional gates](../artifacts/campaigns/midsummer-controls-v3/gates.json), and a source/config archive under `artifacts/campaigns/midsummer-controls-v3/execution-source`. Full numeric means, strata, effort and effects are in [results JSON](MIDSUMMER_CONTROLS_RESULTS_V3.json).

Simulation source hash: `5f0ea755ac7b80bc7a83f26bdd5d4706f2e958a0531009621e7f34ba47b41f93`. Run with `PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python scripts/run_controls_campaign.py`; analyze with `PYTHONPATH=src .venv/bin/python scripts/analyze_controls_campaign.py`. Changed protocols require a new version and fresh outputs.
