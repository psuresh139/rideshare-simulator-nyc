# Baseline-relative target confirmation

**All 480 confirmation runs completed. Methods, targets, margins and sample counts remained frozen.** Each fleet has 60 paired confirmation episodes. No follow-on study is launched by this report.

## Decision and interpretation

The calibration tradeoff holds up: baseline-relative feedback (FR) improves total completion over absolute-.90 feedback (F90) in both fleets under the prespecified multiplicity correction. Against the original baseline, FR gains 2.865 percentage points with 30 drivers and 0.914 points with 40, while reducing capped wait by 30.9 and 12.5 seconds. The 40-driver gain is smaller than the pilot's 1.511-point estimate; the direction persists, not the exact pilot magnitude.

**None of the four adoption claims passes. Retain the original baseline as the adoption anchor in both fleets.** All candidates meet the estimated .5-point overall-gain requirement and have enough group episodes, but the coverage requirements fail:

- FR loses 3.423 points of long-trip completion with 30 drivers (descriptive 95% interval −4.102 to −2.745), entirely beyond the allowed 2-point loss. With 40 drivers, the loss is 2.267 points (−2.798 to −1.737): protection is not established, although this interval does not establish a loss beyond 2 points.
- The age control loses 3.693 points of medium-trip completion with 30 drivers and 2.681 points with 40. Both descriptive intervals lie beyond the allowed 2-point loss.
- Aggregate neighborhood gains conceal background-neighborhood losses at 40 drivers: −0.639 points for FR and −0.834 for the age control. FR's unadjusted one-sided noninferiority p=.01285 is insufficient for a standalone claim under the adoption family's strictest Holm threshold (.00625); the age control's p=.1700 also leaves protection unresolved. These do not establish losses beyond the 1-point margin. The actual prespecified adjustment applies to whole composite claims, all of which already fail on duration coverage.

Calibration therefore demonstrates a useful mechanism, but not an eligible replacement under the adopted objective. Descriptively, FR beats the age control on overall completion by .421 and .289 points, while shifting service from long to medium trips; the study did not reserve a confirmatory FR-versus-age superiority claim. The result supports planning a separate coverage-aware objective or constraint study, with fresh seeds and a separately frozen protocol, rather than changing this study's thresholds after seeing the results. No such follow-on has been launched.

## Integrity and resources

Independent post-run verification passed for all 480 confirmation runs: source-archive and artifact hashes, score/physics replay, paired requests, reconstructed cohort metrics and recomputed inference all agreed with the saved stage record. There were zero execution failures across all 576 study runs.

| Stage | Runs | Active seconds | Replayed assignments |
|---|---:|---:|---:|
| calibration | 24 | 86.8 | 27,182 |
| preflight | 8 | 37.3 | 9,084 |
| pilot | 64 | 264.1 | 72,508 |
| confirmation | 480 | 1944.6 | 542,481 |

Retained output: 379.3 MB. Free disk at report: 4.60 GB. Maximum confirmation batch time: 17.61 seconds; maximum process peak RSS: 139.6 MB. Resource limits remain 300 seconds per batch, 768 MB memory, 3 GB retained output and a 4 GB free-space floor plus batch reserve.

Plan hash: `ab1a5ccefff96a75941e7e1177e17b0f14fa122c21706fd93a878691368db134`. Target hash: `1f591b7fd44af2247f15990fe9add38aa8ecc2cfc8a0833db726a0ed06d32bc6`. Completed stage records contain byte-checked artifacts, independent score/physics replay, paired tapes and reconstructed cohort outcomes. The analysis is conditional on this single independently calibrated target artifact, not repeated recalibration.

## Prespecified mechanism family

FR is baseline-relative feedback; F90 is absolute-.90 feedback. The two-sided total-completion tests use Holm adjustment across fleets at family alpha .025. Descriptive intervals below are paired two-sided 95% t intervals, not simultaneous bounds.

| Fleet | FR−F90 total completion (pp) | Raw p | Holm p | Mechanism test passes |
|---|---|---:|---:|---|
| 30 | +3.547 [+3.313, +3.781] | 1.17408e-37 | 2.34816e-37 | True |
| 40 | +0.324 [+0.198, +0.450] | 3.15937e-06 | 3.15937e-06 | True |

## Service and coverage versus baseline

B is original fixed5. A is the prior age control. Completion changes are percentage points; wait changes are seconds. Each row uses 60 paired episodes. F90 contrasts are descriptive, not new adoption claims.

| Fleet / method | Total | Short | Medium | Long | All neighborhood | Background-neighborhood | Capped wait |
|---|---|---|---|---|---|---|---|
| 30 / FR | +2.865 [+2.665, +3.065] | +19.099 [+18.193, +20.006] | +0.568 [+0.121, +1.016] | -3.423 [-4.102, -2.745] | +7.553 [+7.025, +8.082] | +0.427 [-0.175, +1.030] | -30.912 [-32.453, -29.372] |
| 30 / A | +2.444 [+2.244, +2.643] | +20.652 [+19.723, +21.581] | -3.693 [-4.144, -3.243] | +4.371 [+3.699, +5.044] | +7.083 [+6.520, +7.645] | -0.072 [-0.655, +0.511] | -19.794 [-21.140, -18.449] |
| 30 / F90 | -0.682 [-0.944, -0.420] | +9.113 [+8.052, +10.173] | -8.273 [-8.762, -7.784] | +11.169 [+10.528, +11.811] | +9.954 [+9.318, +10.590] | +2.069 [+1.398, +2.740] | -16.765 [-17.993, -15.536] |
| 40 / FR | +0.914 [+0.735, +1.093] | +7.378 [+6.600, +8.157] | +0.275 [-0.071, +0.620] | -2.267 [-2.798, -1.737] | +2.624 [+2.196, +3.052] | -0.639 [-0.955, -0.324] | -12.456 [-13.607, -11.306] |
| 40 / A | +0.625 [+0.463, +0.787] | +7.861 [+7.115, +8.607] | -2.681 [-2.957, -2.404] | +3.623 [+3.188, +4.058] | +2.393 [+1.937, +2.849] | -0.834 [-1.179, -0.489] | -4.817 [-6.140, -3.493] |
| 40 / F90 | +0.590 [+0.404, +0.777] | +6.980 [+6.210, +7.750] | -1.555 [-1.905, -1.205] | +1.282 [+0.838, +1.725] | +2.166 [+1.717, +2.616] | -1.126 [-1.500, -0.751] | -10.469 [-11.801, -9.137] |

## Prespecified adoption family

Each claim requires positive total completion with estimated gain at least .5 pp, all three duration losses within 2 pp, both neighborhood losses within 1 pp, and capped-wait increase below 5 seconds. Seven one-sided components form an intersection-union test; four claims receive Holm adjustment at family alpha .025.

| Fleet / candidate | Composite p | Holm p | Estimated gain ≥.5 pp | Enough group episodes | Adoption gate passes |
|---|---:|---:|---|---|---|
| 30:A | 1 | 1 | True | True | False |
| 30:FR | 0.999954 | 1 | True | True | False |
| 40:A | 0.999996 | 1 | True | True | False |
| 40:FR | 0.841378 | 1 | True | True | False |

Individual one-sided component p-values follow. A failed noninferiority test means protection was not established; it is not automatically proof of a loss beyond the margin. The descriptive effect intervals above distinguish estimated tradeoffs from stronger evidence of deterioration.

| Claim | Component | One-sided p |
|---|---|---:|
| 30:A | all_neighborhood | 1.06563e-36 |
| 30:A | background_neighborhood | 0.00115194 |
| 30:A | passenger_duration:long>900 | 4.32773e-27 |
| 30:A | passenger_duration:medium301-900 | 1 |
| 30:A | passenger_duration:short<=300 | 1.10083e-49 |
| 30:A | total | 6.43577e-33 |
| 30:A | wait | 9.68569e-43 |
| 30:FR | all_neighborhood | 1.38693e-39 |
| 30:FR | background_neighborhood | 7.0105e-06 |
| 30:FR | passenger_duration:long>900 | 0.999954 |
| 30:FR | passenger_duration:medium301-900 | 5.57175e-17 |
| 30:FR | passenger_duration:short<=300 | 1.58282e-48 |
| 30:FR | total | 1.11377e-36 |
| 30:FR | wait | 1.42419e-48 |
| 40:A | all_neighborhood | 5.77099e-22 |
| 40:A | background_neighborhood | 0.170032 |
| 40:A | passenger_duration:long>900 | 3.4463e-34 |
| 40:A | passenger_duration:medium301-900 | 0.999996 |
| 40:A | passenger_duration:short<=300 | 1.03109e-34 |
| 40:A | total | 8.33524e-11 |
| 40:A | wait | 7.06455e-22 |
| 40:FR | all_neighborhood | 1.2507e-24 |
| 40:FR | background_neighborhood | 0.0128498 |
| 40:FR | passenger_duration:long>900 | 0.841378 |
| 40:FR | passenger_duration:medium301-900 | 1.60932e-19 |
| 40:FR | passenger_duration:short<=300 | 1.53851e-32 |
| 40:FR | total | 5.4629e-15 |
| 40:FR | wait | 5.15866e-38 |

## Comparison with the simpler age control

FR−A comparisons are descriptive; the protocol did not assign a confirmatory superiority claim to them.

| Fleet | Total (pp) | Long (pp) | Medium (pp) | Wait (s) |
|---|---|---|---|
| 30 | +0.421 [+0.274, +0.569] | -7.795 [-8.491, -7.098] | +4.262 [+3.842, +4.682] | -11.118 [-12.299, -9.937] |
| 40 | +0.289 [+0.173, +0.406] | -5.891 [-6.413, -5.368] | +2.956 [+2.694, +3.217] | -7.640 [-8.791, -6.489] |

The tighter .5-pp neighborhood sensitivity is retained in the stage analysis as descriptive unadjusted tests; it does not replace the adopted 1-pp gates. All inference uses paired episodes, not requests or dispatch decisions. Background membership is evaluation-only and did not enter the policies.

Sources: confirmation stage record, [frozen protocol](../docs/DISPATCH_TARGET_CALIBRATION_PROTOCOL.md), [pilot review](DISPATCH_TARGET_PILOT_REVIEW.md).
