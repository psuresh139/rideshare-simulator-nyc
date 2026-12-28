# Does replanning every ten minutes help Friday riders?

Moving idle cars every ten minutes shortened waits on the 23 fit Fridays, and the simple rule saved riders **3.39 seconds more per request** than the rule that simulated 64 futures. The GPU policy used **450 fewer empty car-hours per evening**, but the simple rule sent a larger share of its plan, so the comparison cannot isolate the effect of forecasting.

| 7,000 cars, 23 fit Fridays | Capped wait (s) | Saved vs Stay (s) | Rider-hours saved | Empty car-hours |
|---|---:|---:|---:|---:|
| Stay | 233.53 | — | — | 0 |
| One plan at 17:00 | 229.93 | 3.60 | 70.7 | 91.3 |
| Replan with futures | 221.10 | 12.43 | 238.4 | 324.0 |
| Replan from idle cars | 217.70 | 15.83 | 299.5 | 774.2 |

![Rider time saved against empty driving](fit-tradeoff.svg)

## Limits

Stay leaves every idle driver where the last trip ended. Real drivers already reposition, so real gains are probably smaller. The 7,000 cars are the January fit. On 94 other evenings median recorded pickup time was 277 seconds against 242 simulated. The target map was selected on May–June 2024 Tuesday–Thursday evenings and judged on September–October weekdays. The later Fridays are separate from those dates, but the map has already been tested in those months. Forecast coverage passed on average. At 18:40 only 6 of 23 Fridays had 70–90% coverage. The ranges can miss badly on an individual evening.

The [initial GPU test](first-test.md) passed by 0.696 seconds per request. The [independent review](../REVIEW.md) found no leakage, scoring error or double-counted cars.

## What happened when drivers moved

With full acceptance, mean capped wait was 233.53 seconds for Stay, 229.93 for one move and 221.10 for replanning. Replanning beat each baseline on 21 of 23 dates. Its worst losses were 1.05 seconds against Stay on December 8 and 1.68 against one move on December 15.

All three [fit checks](../POLICY_PROTOCOL.md) passed.

- **Forecasts.** The average 10th–90th percentile range narrowed from 17.84 cars per app and zone at 17:00 to 17.19 at 18:00 and 12.25 at 18:40, a 31.4% reduction. Demand-weighted coverage was 83.3%, 85.0% and 83.8%. This measures the combined effect of later information and a shorter forecast horizon.
- **Position at 19:00.** The share of idle cars that would need to change zones fell from 68.18% with Stay to 44.89% with replanning, a 34.2% relative reduction. One move left 65.77% misplaced. No evening had zero idle cars.
- **Riders.** Against Stay and one move respectively, the one-sided 95% lower bounds on savings were 9.12 and 6.10 seconds. Paired 95% intervals were 8.58–16.44 and 5.64–12.22 seconds. Before 19:00, service rose 0.210 and 0.104 percentage points. Each contrast uses the same 20,000 resamples of calendar weeks.

**Driver cost.** Replanning generated 1,752 accepted moves per evening, against 320 for the single plan. The single plan took 91 empty hours. The rider metric puts no price on extra driving. These results do not establish a net economic gain.

**Half acceptance.** With paired driver draws, replanning saved 11.68 seconds against Stay and 9.81 against one move. Early service rose 0.175 and 0.125 percentage points. Misplacement fell 26.4% against Stay. Replanning took 250 empty hours per evening against 45 for one move.

## Descriptive comparisons after the fit freeze

**The simple rival won on rider wait.** Every ten minutes it filled feasible gaps using only currently idle cars and historical speed tables. Across all 23 dates it saved 15.83 seconds against Stay, beating GPU replanning by 3.39 seconds on average and winning 17 dates. That required **774 empty hours** per evening, 450 more than the GPU policy. Its early service was 96.32% and its misplaced share was 41.79%. The earlier pass against Stay and one move stands. These results give no evidence that simulated futures improve rider wait over frequent replanning alone. The rival also sends a larger share, so the comparison cannot isolate the effect of forecasting. See the [rules](../RIVAL_PROTOCOL.md) and [paired summary](simple.json).

**Wait versus driving.** On an average evening with 71,868 requests, GPU replanning saved 238.4 capped rider-hours against Stay for 324 empty car-hours. The simple rule saved 299.5 rider-hours for 774 empty car-hours. Its extra 61.1 rider-hours came with 450.3 additional car-hours. These units have different costs. Rider-hours include the 600-second charge for misses. The calculation subtracts each evening’s total capped wait before averaging. Multiplying the two separate averages would overstate the gain because high-volume dates tended to have smaller per-request savings.

**Fleet size changes the result.** On the same six fit dates, the figures below give seconds per request saved against Stay and empty car-hours per evening in parentheses. Stay incurs no repositioning hours.

- At 5,000 cars, one move saved 0.36 s (8.0 h), GPU replanning 0.11 s (1.4 h) and the simple rule 2.50 s (265.3 h).
- At 7,000 cars, one move saved 2.06 s (64.8 h), GPU replanning 11.14 s (269.1 h) and the simple rule 16.80 s (779.9 h).
- At 10,000 cars, one move saved 17.33 s (325.4 h), GPU replanning 30.74 s (847.3 h) and the simple rule 35.30 s (1,185.6 h).

The January fit is not a settled fleet size. The 5,000-car simulation came closest to recorded pickup times across the broader evenings. The main study uses 10,000. See [all fleet outcomes](fleets.json). 