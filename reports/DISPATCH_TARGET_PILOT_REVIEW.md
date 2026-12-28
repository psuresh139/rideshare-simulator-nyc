# Calibration, preflight and pilot review

**Status: 96 runs complete and verified; confirmation has not started.** Targets, coefficients, cohorts, thresholds and confirmation sample count remain unchanged. The pilot-review acknowledgement remains false.

## Execution and integrity

| Stage | Runs | Active seconds | Assignments independently replayed |
|---|---:|---:|---:|
| calibration | 24 | 86.8 | 27,182 |
| preflight | 8 | 37.3 | 9,084 |
| pilot | 64 | 264.1 | 72,508 |

All runs completed with no failures. Total stage execution was 6.47 minutes, with 108,774 assignment replays. Each stage verified prerequisites and physical pairing; a separate read-only pilot verification also passed, including archived source, byte hashes, target provenance, score/physics replay, cohort reconstruction and inference recomputation.

## Frozen feedback targets

These are means of 12 independent baseline calibration episodes per fleet, not guaranteed service floors. The implemented targets retain full precision. Intervals are descriptive 95% episode-t intervals.

| Fleet | Long-trip target (%) | Neighborhood-origin target (%) |
|---|---|---|
| 30 | +68.28 [+66.30, +70.26] | +76.40 [+74.41, +78.40] |
| 40 | +84.86 [+83.35, +86.37] | +90.00 [+88.45, +91.55] |

Target artifact hash: `1f591b7fd44af2247f15990fe9add38aa8ecc2cfc8a0833db726a0ed06d32bc6`. Targets were frozen before preflight and pilot; pilot outcomes did not alter them.

## Pilot service tradeoffs

Eight paired episodes per fleet. Completion changes below are percentage points versus original fixed5 baseline; wait changes are seconds. Intervals are exploratory two-sided 95% paired-t intervals, not simultaneous or confirmatory evidence. FR is baseline-relative feedback; A is the prior age control; F90 is the original absolute-.90 feedback.

| Fleet / method | Total completion | Long completion | Medium completion | Background-neighborhood completion | Capped wait |
|---|---|---|---|---|---|
| 30 / FR | +2.98 [+2.29, +3.66] | -2.75 [-4.96, -0.54] | +0.41 [-0.90, +1.72] | +0.55 [-0.89, +1.98] | -31.88 [-36.64, -27.12] |
| 30 / A | +2.75 [+2.40, +3.10] | +3.93 [+0.94, +6.93] | -3.48 [-4.74, -2.23] | -0.31 [-1.44, +0.81] | -20.79 [-24.66, -16.92] |
| 30 / F90 | -0.66 [-1.27, -0.05] | +12.26 [+10.50, +14.03] | -8.61 [-9.91, -7.31] | +2.14 [+1.16, +3.12] | -17.79 [-22.74, -12.84] |
| 40 / FR | +1.51 [+1.04, +1.98] | -2.44 [-3.55, -1.33] | +0.62 [-0.04, +1.28] | -0.93 [-1.85, -0.00] | -17.96 [-22.01, -13.92] |
| 40 / A | +1.36 [+1.17, +1.55] | +3.56 [+2.72, +4.40] | -2.26 [-2.58, -1.95] | -0.91 [-1.39, -0.42] | -11.84 [-15.26, -8.42] |
| 40 / F90 | +1.12 [+0.63, +1.62] | +1.66 [+0.66, +2.67] | -1.43 [-1.94, -0.92] | -1.72 [-2.80, -0.65] | -14.76 [-18.77, -10.75] |

Additional FR coverage outcomes:

| Fleet | Short-trip completion | All neighborhood-origin completion |
|---|---|---|
| 30 | +19.21 [+15.76, +22.65] | +7.36 [+5.79, +8.94] |
| 40 | +9.77 [+7.92, +11.61] | +3.61 [+2.73, +4.50] |

The target substitution improves FR total completion versus F90 by **3.64 points at fleet 30** and **0.39 points at fleet 40**. Medium service improves relative to F90, but long service declines. This supports examining a redistribution mechanism; it does not show that all adopted service limits can be met.

Against baseline, FR long-trip point estimates are −2.75 and −2.44 points, beyond the adopted 2-point loss allowance. The age control instead has medium-trip estimates of −3.48 and −2.26 points. At fleet 40, FR background-neighborhood service is close to the 1-point limit (−0.93-point estimate), with uncertainty extending below it.

FR versus age total-completion differences are +0.23 points at fleet 30 (interval −0.24 to +0.70) and +0.15 points at fleet 40 (−0.32 to +0.62). The pilot does not establish FR as a better overall replacement for age control. More importantly, the age control is not exempt from the newly adopted medium-trip gate.

**No adoption gate has been assessed as a confirmation pass/fail.** Pilot adoption flags are deliberately disabled, and eight episodes are below the minimum 20 valid group episodes required for adoption. Point estimates outside a margin motivate review; they are not substitutes for the frozen confirmation tests.

## Precision outlook for 60 confirmation episodes

Projected descriptive 95% half-widths use the eight-episode pilot standard deviations. These estimates are uncertain, conditional on the frozen targets, and are not power calculations or multiplicity-adjusted bounds.

| Fleet / comparison | Total (pp) | Short (pp) | Medium (pp) | Long (pp) | All neighborhood (pp) | Background (pp) | Wait (seconds) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 30 / FR-B | 0.21 | 1.07 | 0.40 | 0.68 | 0.49 | 0.44 | 1.47 |
| 30 / A-B | 0.11 | 0.88 | 0.39 | 0.92 | 0.37 | 0.35 | 1.20 |
| 30 / FR-F90 | 0.24 | 1.24 | 0.38 | 0.48 | 0.59 | 0.50 | 0.99 |
| 40 / FR-B | 0.14 | 0.57 | 0.20 | 0.34 | 0.27 | 0.29 | 1.25 |
| 40 / A-B | 0.06 | 0.47 | 0.10 | 0.26 | 0.26 | 0.15 | 1.06 |
| 40 / FR-F90 | 0.12 | 0.40 | 0.11 | 0.16 | 0.30 | 0.37 | 1.37 |

If the pilot means persisted, more precision would clarify some coverage failures rather than make an inadmissible policy acceptable. Do not relax the 2/1-point coverage margins or retune targets to manufacture a passing result. The current mechanism comparison remains scientifically useful even if no new policy qualifies for adoption.

## Resource readiness and next decision

Current campaign output occupies 71.0 MB. Free space at review is 5.02 GB, above the 4.15 GB next-batch requirement but below the preferred 7 GB cushion. No additional evidence was deleted.

Pilot maximum batch time was 16.47 seconds against a 300-second limit. Maximum process peak RSS was 129.2 MB against 768 MB, and maximum batch output was 2.71 MB against 150 MB. Pilot comparisons used 245.0 seconds in total. A simple scaling suggests roughly 30–35 minutes and about 311 MB additional output for the 480-run confirmation block, including a rough allowance for replay time. These are estimates, not guarantees; live guards still apply.

**Recommendation for review:** the engineering/resource checks support proceeding with the unchanged confirmation design if the aim is to establish the effect of target calibration and document the remaining tradeoff. Do not expect confirmation to automatically deliver an adoptable policy. If the priority has shifted to finding a policy that actively enforces all coverage groups, park this study and design a separately versioned allocation/protection study instead of retuning this candidate on confirmation.

No confirmation seeds have been opened. Launch remains pending user review; the explicit pilot-review acknowledgement has not been set. The frozen protocol and source remain unchanged. See the [pilot stage record](../artifacts/campaigns/midsummer-target-calibration-v6/stages/pilot/result.json) for every paired contrast and episode record.
