# Does replanning every ten minutes shorten Friday waits?

On eight September–October 2024 Fridays, GPU replanning **failed the preset test** because 18:40 forecast coverage reached 90.13% against a 90% ceiling, although it saved 11.0 seconds per request against Stay. The simple rule saved 13.8 seconds, **2.8 seconds more**, for 742 empty car-hours per evening against 281 for GPU replanning.

## September–October · single judgment · FAIL

| Policy | Seconds saved per request | Rider-hours saved per evening | Empty car-hours per evening |
|---|---:|---:|---:|
| Stay | 0 | 0 | 0 |
| One plan at 17:00 | 2.71 | 49.2 | 91.8 |
| GPU replanning | 11.02 | 198.4 | 281.2 |
| Simple rule | 13.85 | 249.0 | 742.3 |

![Rider time saved versus empty driving on the eight judgment Fridays](tradeoff.svg)

All savings are relative to Stay. Each Friday has equal weight. Rider-hours come from each evening’s total wait from 17:00 to 21:00, charging 600 seconds for a miss. Empty hours count the fleet’s repositioning drives, excluding pickups. The simple rule saved another 50.6 rider-hours for 461.2 more car-hours. Their relative economic value is unknown.

The [protocol](POLICY_JUDGE_PROTOCOL.md) required all three checks to pass.

- **Forecast failed.** The predicted range for idle cars narrowed 34.24%, above the 25% requirement. Coverage rose from 85.81% at 17:00 to 90.128% at 18:40. Both had to fall within 70–90%. The miss was small, and eight dates give little precision.
- **Placement passed.** At 19:00 the misplaced share fell from 66.95% under Stay to 44.06%, a 34.19% relative reduction against a 20% requirement. One plan at 17:00 did not improve placement. Its share was 67.93%.
- **Riders passed.** GPU replanning saved 11.02 seconds against Stay and 8.32 against one plan, using 281 empty hours versus 0 and 92. Both exceeded two seconds. Paired fifth percentiles were 8.07 and 5.42 seconds. Service before 19:00 rose 0.147 and 0.101 percentage points, clearing the 0.10-point loss limit.

The simple rule beat GPU replanning on seven dates. The 95% interval for its advantage was 0.59–5.55 seconds. The 95th percentile of simple minus GPU wait was −0.90 seconds, meeting the separate rival criterion. With half the orders accepted, GPU replanning saved 10.57 seconds against Stay and 8.85 against one plan, using 223 hours versus 0 and 47. [Judgment report](evidence/judgment-report.json) · [Friday totals](evidence/judgment-totals.csv)

## Fit Fridays · 23 dates

All three checks passed in development. GPU replanning saved 12.43 seconds against Stay and 8.83 against one plan for 324 empty hours versus 0 and 91. The simple rule saved 15.83 seconds against Stay for 774 hours. GPU and simple replanning saved 238.4 and 299.5 rider-hours per evening respectively. Forecast coverage passed on average, but only six dates fell within 70–90% at 18:40. [Fit results](evidence/fit-notes.md) · [Initial GPU check](evidence/first-test.md)

## May–June 2024 · nine dates reported before judgment

**Forecast failed.** Width narrowed 53.1%, but coverage reached 92.8% and 91.0%. **Placement passed** with 23.49% less misplacement. **Riders passed.** GPU replanning saved 11.32 seconds against Stay and 7.62 against one plan for 301 empty hours versus 0 and 107. Fifth percentiles were 7.95 and 4.60 seconds. Early service rose 0.387 and 0.247 percentage points. The simple rule won on seven dates, saving another 5.56 seconds for 824 hours (95% interval 1.18–10.60 seconds). [First report](evidence/first-report.json) · [Friday totals](evidence/first-totals.csv)

## Exploratory check · fit Fridays only

Counting drivers already heading to a zone cut the simple rule’s empty hours from 774 to 637 per evening (17.7%) and shortened wait by 1.52 seconds per request. Driving fell on all 23 dates and waits fell on 20. Excluding the two dates that prompted the idea, the wait reduction was 1.62 seconds for 628 versus 763 hours. This [exploration](evidence/transit.json) used no later Fridays and changes no verdict.

## Limits

- Stay leaves idle drivers where their last trip ended. Real drivers already reposition, so real gains are probably smaller. The simulator conditions on monthly speeds and the evening’s app mix.
- The GPU policy required a move to beat Stay in 48 of 64 futures. The simple rule sent the full feasible flow using current idle counts. It drove much more. The comparison cannot isolate the effect of forecasting.
- **7,000 cars is the January fit.** Fleet size remains unsettled. On six common fit Fridays, GPU savings against Stay were 0.11 seconds with 5,000 cars (1.4 empty hours), 11.14 with 7,000 (269 hours) and 30.74 with 10,000 (847 hours). The simple rule saved 2.50, 16.80 and 35.30 seconds for 265, 780 and 1,186 hours. Across 94 other evenings the 7,000-car simulation gave a 242-second median pickup against 277 recorded. The broader comparison favored 5,000 cars. [Fleet results](evidence/fleets.json)
- Map 13456 was chosen on May–June 2024 weekdays and judged on September–October weekdays, so the map had already been tested in both periods. Both later Friday forecasts used only the 23 earlier fit Fridays. The two sets were never pooled. The [review](REVIEW.md) preceded release. March and April 2024 stayed closed.

[Verification record and GPU accounting](evidence/verification.md)
