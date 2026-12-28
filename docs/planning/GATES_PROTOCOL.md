# Measured gates: rules written before the runs

Written 27 December 2026, before any run on this system beyond one gate check on 6 February. It replaces the unrun parts of MOVES_PROTOCOL.md (predictions 6 and 7 and the refusal scenario, whose outputs were never produced). March and April 2024 stay unopened.

## What changed, and why
| Part | Before | Now | Basis |
|---|---|---|---|
| Evenings | 24 | 118, Tuesday to Thursday, ten months | Public records |
| Trips kept | about 83% | about 97% | Shared requests, wheelchair vehicles and out-of-town trips are back. Trips matched with a stranger and trips booked ahead stay out |
| Cars that leave Manhattan | half return after 60 minutes, half never | by gate: recorded arrivals carry riders, and the shortfall returns empty | Over a day, trips in ÷ trips out |
| Time to return | 60 minutes | the length of a recorded trip the other way in the same hours | Public records |
| Where they come back | where they left | where a recorded trip from that gate ended | Public records |
| Share on each app | 25.3% Lyft, fixed | that evening's recorded share | Public records |
| Speeds | January and February | fitted month by month | Public records |
| Starting fleet | 4,000 and 6,000 | set by utilization | The city's rule: time with a rider ÷ time available, near 53% in 2024 |

**Still assumed:** the fleet ends each day the size it began; New York's citywide utilization holds in Manhattan at 17:00; cars wait where trips end; random kerbs within an area; each car on one app; our dispatch rule.

## Starting fleet
Run the split rule on the January evenings at 1,000 to 8,000 starting cars. The **main fleet** is the multiple of 500 whose average utilization (straight line between runs) is nearest 53%. The one nearest 58%, the figure written into the pay rule, is the comparison. If 53% cannot be reached, use the closest and say so.

## Judging
- **Main sample:** the 94 evenings never used in this project. The 24 from January and February are shown beside them.
- The evening is the unit. 95% percentile intervals, 10,000 resamples of evenings, seed 271224.
- **Every replay is compared with shuffled evenings, not one baseline.** A shuffle moves ten cars to other kerbs in their own area, so supply is unchanged. The average of an evening's 61 shuffles is its reference. This removes the luck of a single baseline run.

## Predictions
1. **G1.** Ten added cars make more trips than the city gains. Held if gain ÷ own trips has an interval below 1. 61 areas × 2 placements an evening.
2. **G2.** One pool completes more rides than two apps. Held if the difference in rides an evening has an interval above 0.
3. **G3.** Cancelling ten recorded arrivals costs the city fewer rides than those cars would have made. Held if the ratio's interval is below 1, all five gates together (Brooklyn, Queens, Bronx, LaGuardia, JFK). By gate: descriptive.
4. **G4.** Moving ten cars instantly is worth the gain at the destination less the loss at the origin. Held if the slope's interval lies within 0.75 to 1.25.
5. **G5.** A good move pays for its drive. The 24 known evenings choose the 100 best moves. Held if their average on the 94 new evenings has an interval above 0.

One look at each. Scenario, not a test: drivers refusing trips over 20 minutes, 0 to 100% of drivers, with 0 or 50% on both apps.

## Amendment 1, after the first fleet run and before any test run
The version above has SHA-256 `3d55350c…`. The first fleet run stopped at 8,000 cars, where utilization was still 64%. Both targets fell on that ceiling, so the main and comparison fleets were the same. The runs that followed were stopped before writing a file.
- **Range:** 1,000 to 14,000 starting cars, same evenings, same rule for choosing.
- **A third fleet, added:** the multiple of 500 whose median pickup time is nearest the recorded one on the same January evenings. Utilization is a citywide, all-day figure. Recorded pickup times are for these trips at these hours, so this is the more local check. In the first run it was near 7,000 cars. Predictions G1 and G2 are also run there and shown beside the main result. They do not change a verdict.
- **Seen when this was written:** January averages by fleet, including that pooling added 141 to 278 rides an evening at every size from 1,000 to 8,000. No prediction, judging rule or analysis code changed.

## Fleets chosen, and a fix with no effect on inputs
Main 10,000 cars (54% utilization), comparison 9,000 (58%), matched 7,000 (69%). At 7,000 the simulated pickup time is 229 seconds at the median and 435 at the 90th percentile. The records say 227 and 439. At 10,000 the median is 144, so the utilization target puts more cars in Manhattan at rush hour than the pickup records support. The main fleet stays the judge because that was the rule. The matched fleet is shown beside it.

The first test run was stopped before writing a file because the workers ran out of memory. Each now loads only its own evening. On six evenings from six months, every input array was byte-identical before and after.

## Faster engine for the later studies
Pooling, refusals and ten added cars at 10,000 used the original engine. Ten added cars at 7,000 and 9,000, cancelled arrivals, moves and best moves used `experiments/tenx/memo.cpp` (SHA-256 `aa55d27a…`) through `run2fast.py`: same jobs, same columns. Before the switch, all 183 replays of 6 February 2024 at 10,000 cars were identical in every column. Earlier checks compared every output byte on ten evenings, 1,000 to 14,000 cars. No result had been read when the switch was made.

## Results, 27 December 2026
Judged by the frozen `analyze2.py` at 10,000 starting cars on the 94 new evenings. `site/tools/check.py` recomputed the main figures from the raw replays without that code and agreed. 116,094 runs in all.

| | Result | 95% interval | Verdict |
|---|---|---|---|
| G1, city gain ÷ new drivers' trips | 0.050 | 0.040 to 0.061 | Held |
| G2, rides an evening gained by one pool | 84 | 67 to 103 | Held |
| G3, city loss ÷ cancelled arrivals' trips | 0.063 | 0.049 to 0.077 | Held |
| G4, slope of actual on expected value of a move | 0.957 | 0.907 to 0.982 | Held |
| G5, rides per chosen move of ten cars | 5.0 | 4.4 to 5.6 | Held |

**Shown beside the verdict, matched fleet of 7,000:** G1 0.456 [0.408, 0.503]; G2 286 [259, 314].

**Read with care.** At 10,000 cars 99.4% of riders are served, so small ratios are expected and no cost of driving could be measured (the estimate is slightly below zero). All 100 chosen moves end in six Lower Manhattan areas. G3 to G5 have not been run at 7,000. The website leads with the 7,000 figures for G1 and G2 because they fit recorded pickups better. That was decided after seeing both.

## Amendment 2, 28 December 2026: the same tests at 7,000 cars
Written after the results above and before any of these runs. Cancelled arrivals (G3), moves (G4), chosen moves (G5) and the refusal scenario are repeated with 7,000 starting cars, on the same 118 evenings.
- **Jobs, engine, analysis:** the same. `matched.py` only changes folders. The reference for each evening is its 61 shuffles from the finished 7,000-car run of ten added cars.
- **Lines to clear:** the same as at 10,000. The 24 known evenings choose a new set of 100 moves, judged once on the 94 others. These evenings have already been used at 10,000, so this is a second look at the same nights, not fresh evidence.
- **What it can change:** nothing in the verdicts above. Results are shown beside them, whatever they are.
- **Engine check first:** 19 real jobs on 14 May 2024 through the original and the fast engine must agree in every byte, or nothing runs.

## Results at 7,000 cars, 28 December 2026
Same frozen analysis, the 94 evenings outside January and February. `matched.py verify` first found 19 real jobs byte-identical in both engines.

| | Result | 95% interval | At 10,000 |
|---|---|---|---|
| G3, city loss ÷ cancelled arrivals' trips | 0.479 | 0.433 to 0.525 | 0.063 |
| G4, slope of actual on expected value of a move | 0.936 | 0.878 to 0.944 | 0.957 |
| G5, rides per chosen move of ten cars | 7.5 | 6.4 to 8.6 | 5.0 |

All three clear the line set for 10,000 cars. **Two descriptions do not carry over from 10,000:**
- **Where good moves go.** At 10,000 all 100 end in Lower Manhattan. At 7,000 they end in 31 areas, but 95 of the 100 start in Harlem, East Harlem or further north.
- **Whether refusing pays.** When a quarter of drivers refuse trips over 20 minutes, the refusers earn less than the others at 10,000 cars ($37 against $44) and more at 7,000 ($55 against $41).

The 100 moves were expected to add 15.6 rides from the 24 known evenings and added 7.5 on new ones. Choosing the best of 3,660 picks up luck as well as value.

## Amendment 3, 28 December 2026, 00:35: the size that fits the 94 evenings
Written before any run at another size and before the fleet fit is known. 7,000 was fitted to January pickup times. ROBUST_PROTOCOL.md fits the 94 evenings instead.
- **If the best-fitting multiple of 1,000 is not 7,000,** every study is repeated at that size: ten added cars (two placements and a shuffle per area), cancelled arrivals, moves, chosen moves and refusals. Same jobs, engine, analysis and lines to clear. The robustness changes are also repeated there.
- **The website leads with the fitted size,** whatever it shows, with 7,000 and 10,000 beside it.
- These evenings have been used twice already, and pickup times on them choose the size. So this describes the best-fitting model. It is not a fresh test, and the verdicts above stay as they are.

## Results at 5,000 cars, 28 December 2026
The size that fits pickup times best on the 94 evenings (ROBUST_PROTOCOL.md). Same frozen analysis. `matched.py verify` found 19 real jobs byte-identical in both engines first.

| | 5,000 cars | 95% interval | Clears its line | At 7,000 | At 10,000 |
|---|---|---|---|---|---|
| G1, city gain ÷ new drivers' trips | 0.918 | 0.876 to 0.960 | Yes | 0.456 | 0.050 |
| G3, city loss ÷ cancelled arrivals' trips | 0.818 | 0.788 to 0.848 | Yes | 0.479 | 0.063 |
| G4, slope of actual on expected value of a move | 0.742 | 0.630 to 0.785 | **No** | 0.936 | 0.957 |
| G5, rides per chosen move of ten cars | 0.1 | −1.1 to 1.3 | **No** | 7.5 | 5.0 |

**G4 and G5 do not carry over to 5,000 cars.** Moves deliver about three quarters of what the two ends predict, and the 100 chosen moves add nothing on new evenings. They were expected to add 17.2 rides. Each minute of empty driving costs about 0.08 rides for ten cars, against 0.02 at 7,000. When a quarter of drivers refuse trips over 20 minutes, refusers average $66 and the others $36.
