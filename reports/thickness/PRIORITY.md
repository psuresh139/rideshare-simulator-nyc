# Does the choice of who gets a ride change the conclusion?

At 4,000 starting cars, the simulated mean loss per 100 waiting appearances was 0.24 [−0.06, 0.81] in the low-supply group and 1.40 in the high-supply group. Splitting increased low-group matches on 10 of 12 dates. Without February 13, when the group lost 23 matches in 699 appearances, its mean loss would be −0.04. The high-group loss drives the contrast. The main comparison keeps all dates. The difference is **−1.16 percentage points**. We expected the opposite. This page asks whether the choice of assignment explains the sign.

The groups are the bottom and top 20 zones by the ratio of physically present idle cars to waiting riders over the pooled snapshots. Each rider counts where they requested a ride. The low group already has fewer matches available to lose. Under pooling, only 6.55 of 100 waiting appearances get a car in that batch, compared with 25.99 in the high group. At 4,000, splitting increases the low group's isolated share by 11.75 points, while its share with links but no match falls by 11.52 points. Losing every available link can change how a shortage looks without increasing the number left waiting by nearly as much. [Components](starting-shortage.csv)

## What counts as a loss?

The planned measure divides by waiting appearances each day, then averages across dates. In this exploratory alternative, sum losses over dates and divide by the band's total pooled matches. Resample entire dates in pairs and recompute both ratios on every draw.

| Initial cars | Low group loss | High group loss | Low minus high, points [95%] |
|---:|---:|---:|---:|
| 4,000 | −0.84% | 6.77% | −7.61 [−10.64, −4.58] |
| 6,000 | 3.21% | 2.43% | +0.78 [−1.04, 2.58] |

The high-fleet point estimate now changes sign. If instead we keep equal date weights and divide by each day's own pooled matches, the differences are −7.78 and +0.93 points. Neither alternative changes the planned decision. At 4,000 the low band has 3,443 pooled matches and 3,472 split matches when summed across dates. Its positive mean loss on the planned scale reflects very different daily queue sizes. The queue also enters the ranking that defines the bands. Long waits can put a zone in the low-supply group.

The [sensitivity calculations](sensitivity.json) change weights or denominators. The bounds below change only which assignments are selected.

## Every way of breaking a tie

We kept the same riders, cars and street links and asked for the smallest and largest possible low-minus-high contrast. Each row averages 12 daily values. All figures are in percentage points.

| Starting cars | Recorded assignment | Same match count and pickup total | Same match count only |
|---:|---:|---:|---:|
| 4,000 | −1.160 | −1.176 to −1.077 | −27.434 to +23.316 |
| 6,000 | −1.030 | −1.084 to −1.001 | −25.636 to +21.899 |

The sign survives any tie-break that preserves both objectives. The last column lets each state and each market favor opposite sides, with no penalty for slower pickups. It describes the widest feasible range. It says little about a consistently applied policy.

For a date with L low and H high waiting appearances, give each matched low rider weight H and each matched high rider weight −L. Give others zero. The difference between the pooled and split weight totals times 100/(LH) is exactly the contrast. Each fixed state can be optimized separately. Multiply the primary integer objective by one plus the sum of absolute weights so that the contrast can only break ties. Check every solution with a feasible assignment dual of equal value. [Daily extrema](priority-bounds.csv) · Solver

## What if the same priority applies everywhere?

We scored a matched low-group rider as if pickup were a chosen number of seconds shorter. A positive credit favors that rider. A negative credit penalizes them. Both arms always maximize match count first, then minimize the adjusted total, then minimize actual pickup time. Actual arrival times and eligibility never change. The region labels use the full sample, so this is a retrospective scenario.

| Credit | Split low matches per 100 | Split high matches per 100 | Extra seconds per split assignment | Low-minus-high contrast |
|---:|---:|---:|---:|---:|
| −120 s | 5.40 | 25.48 | 5.65 | −1.275 |
| 0 s | 6.30 | 24.61 | 0 | −1.091 |
| +120 s | 7.19 | 23.53 | 6.09 | −0.991 |
| +480 s | 8.58 | 21.34 | 43.89 | −0.153 |

These rows use 4,000 cars. The zero-credit row uses an independent solver and lands on a different equal-cost assignment within the verified range. All 13 tested mean contrasts stayed negative at both fleet sizes. At 6,000 the +480 result approached zero at −0.016. These are point values under one solver's remaining ties. We did not carry changed assignments into the next batch. No conclusion about two-hour service or statistical significance follows from this exercise.

[All days and both fleets](priorities.csv) · Common priority solver · Rider explorer
