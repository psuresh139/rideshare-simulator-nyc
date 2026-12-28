# Where should the fleet be at 17:00?

**The location matters. The evidence does not support ordering this immediate drive.** At 7,000 starting cars the winning layout beat all three alternatives when placed instantly. Driving to it used 468 empty car-hours per evening on average. That left an advantage over Stay, with uncertain gains over Demand and Greedy. The first quarter-hour was worse than Stay when cars had to drive.

![Change in parked cars and quarter-hour gains over Stay](out/map.png)

## Judgment at 7,000 cars

Each number is an equal-weight average across 27 September and October 2024 evenings. Gains are seconds saved per request from 17:00 to 19:00, with a 600-second charge for misses. Service changes are percentage points. Parentheses give one-sided 95% lower bounds from 20,000 whole-week draws. The [interval table](out/intervals.csv) includes two-sided intervals.

| Treatment | Against | Seconds saved (lower) | Service change (lower) | Worst date and seconds saved |
|---|---|---:|---:|---|
| Instant | Stay | 21.01 (17.03) | +0.967 (+0.750) | Sep 26, +2.03 |
| Instant | Demand | 3.97 (1.59) | +0.055 (−0.030) | Sep 26, −8.11 |
| Instant | Greedy | 3.97 (1.36) | +0.150 (+0.026) | Sep 24, −9.36 |
| Driven | Stay | 6.36 (2.45) | +0.843 (+0.631) | Sep 18, −12.83 |
| Driven | Demand | 0.48 (−1.90) | +0.012 (−0.070) | Sep 24, −12.25 |
| Driven | Greedy | 0.91 (−1.43) | +0.134 (+0.013) | Sep 24, −13.45 |

H2 passed. H3 passed against Greedy, the best baseline on the 25 selection evenings. The instant gain from 18:00 to 19:00 averaged 6.91 seconds with a lower bound of 3.79. H4 failed on waiting time against both moving baselines. All service lower bounds cleared −0.10 points.

An average of 1,886 Uber and 550 Lyft cars were free at the fork. The winner moved 1,224. Its average evening median and 90th percentile drives were 18.9 and 46.3 minutes. Among riders already waiting before 17:00, mean capped waits were 291.7 seconds under Stay, 195.4 under instant placement and 303.9 under driven placement. These riders are excluded from the headline.

## Worked evening and larger fleet

On September 3, 3,061 Uber and 800 Lyft cars were free. Of 24,406 requests, Stay served 24,373 with mean capped wait 156.67 seconds. Moving 1,320 cars instantly served 24,397 at 140.95 seconds. Driving them took 485.74 empty hours and served 24,396 at 143.91 seconds. Demand did better that evening at 136.49 instant and 140.29 driven. The [zone counts](out/layouts.csv) include zeros and [flows](out/moves.csv) show the moves by app.

At 10,000 starters, the same rule was descriptive only. On average 4,285 Uber and 1,208 Lyft cars were free. Stay averaged 163.63 seconds. The winner averaged 133.29 instant and 136.73 driven. Demand averaged 132.76 and 136.18. Greedy averaged 141.62 and 144.50. See [daily records](out/evenings.csv), [rider gains and losses](out/riders.csv) and [breakdowns](out/breakdowns.csv).

## Checks

H1 passed with Spearman 0.9791, overlap 79 of 102 and a 12.95-second top-32 benefit. Correcting a temporary-array lifetime bug changed no pilot score. Search had 113,125 changed wait totals and 113,128 changed records including served and moved counts. The [saved-run audit](code/check_saved.py) reconciles the recovered diagnostic and corrected shortlist. The diagnostic crashed in cleanup after its final row. Its cleanup fix was not rerun.

The [transfer check](out/transfer.json) passed with Spearman 0.9795 and 259.39 seconds for shortlisted maps versus 265.30 for controls. [Frozen rule 13456](out/frozen.json) has alpha 0.505475 and retention zero. Four evenings matched the reference engine byte for byte with instant and driven moves. All 378 judgment records were generated once. An [independent calculation](code/independent.py) using quarter-hour totals replicated all 26 headline estimates and bounds to within 5 × 10⁻¹⁵. See the [verdict](out/verdict.json) and [log](out/judgment.log).

This is a conditional replay with fixed recorded requests, modeled supply, common sampled locations and full compliance. Unsuccessful requests are unobserved. Few weeks and shared monthly inputs limit precision. The drive calculation charges lost availability and excludes fuel and earlier opportunity cost.
