# One city, two apps

Street map and pickup graphs · Explore neighborhood spillovers · [Methods](METHODS.md) · [Daily results](daily.csv) · [All runs](runs.csv) · [Reproduce](REPRODUCE.md)

**Five of eight baseline fleets and 21 of 28 eligible cases overall met the protocol’s practical importance rule.** At 2,000, 4,000, 6,000, 6,500 and 7,000 starting cars, the entire 95% bootstrap interval exceeded at least one threshold — 15 seconds of added mean wait or 0.5 percentage points of lost completion. An additional, stricter reading requiring both thresholds gives 2 of 8 baseline fleets (4,000 and 6,000) and 13 of 28 eligible cases overall. [Threshold audit](practical-thresholds.csv)

**Across eight baseline starting fleets, splitting access added 10.39–20.39 seconds to mean capped wait and reduced completion by 0.566–0.911 percentage points.** Under baseline assumptions alone, matching pooled wait took an estimated 423–536 extra initial idle cars across those fleets. [Paired estimates](intervals.csv)

These are paired simulations of previously completed TLC requests. Riders who gave up before service are missing. The twelve February Tuesday–Thursday evenings each receive equal weight. Scoring covers 17:00–19:00 after one hour of warm-up. Brackets give 95% paired day-bootstrap intervals.

**The 4,000-car example had the largest completion loss.** With 25.3% of initial cars assigned to Lyft, split access served 83.68% of historically completed inputs on an average day. Wait rose 19.32 seconds [18.35, 20.47] and completion fell 0.911 points [0.806, 1.010]. The [ledger](daily.csv) also counts about 7,997 inbound arrivals per day including warm-up and tail. Under baseline assumptions, matching pooled wait required an estimated **499 extra initial idle cars** [475, 523]. Matching completion alone took about [149 in an exploratory interpolation](completion-equivalent-exploratory.csv).

**The 6,000-car example more closely reproduced two development averages.** In confirmation, split access served 95.90%, added 20.39 seconds [18.96, 22.00] and reduced completion by 0.781 points [0.513, 1.104]. The baseline estimate for matching pooled wait was **524 extra initial idle cars** [450, 602]. No sensitivity setting was run at 6,000. The citywide agreement hides local gaps. Northern Manhattan averaged 246.5 seconds of capped wait on recorded development starts versus 153.6 in split confirmation on different dates. The completion threshold is sensitive to interval choice. An exploratory paired *t* interval for split minus pooled was [−1.136, −0.427] points, which includes losses below 0.5 points.

**Who gets served changes more than the net count at 4,000.** Of 350,577 requests, 295,506 were served when pooled and 292,305 when split. [Exploratory matching by request](switch-counts.csv) found 25,166 pooled-only (7.046% on an average day), 21,965 split-only (6.135%), 270,340 in both and 33,106 in neither. Raw totals weight busy days more heavily. Mean wait including 600 seconds for unmet requests rose 310.0 → 329.3 seconds. Served-only daily medians averaged 235.2 → 259.2 seconds. Empty driving for those served in both rose 136.6 → 154.2 seconds.

**The assumed driver mix matters.** A [coarse interpolation](METHODS.md) from 4,000 to 7,000 estimates 502 extra baseline cars to match pooled wait and 183 to match completion, versus 499 and 149 on the finer grid. With 50/50 initial labels the coarse estimates rise to 646 and 1,028 respectively. This setting has no support above 7,000. With 50/50 initial labels and recorded inbound labels unchanged, split completion fell 4.15 points at 4,000 and 6.64 at 7,000. Wait rose 17.6 and 50.5 seconds. **No conclusion on the direction of empty driving per served trip** across mixes. At 7,000 the estimate flipped to −0.21 minutes [−0.49, +0.10] as the served cohort changed.

## The wait screen cannot identify the fleet

Development kept all stocks with median served wait 180–300 seconds. The 18:00 development median was 222 seconds versus 240 in the prior broader summary. February also entered the snapshot policy atlas before dynamic confirmation. The screen and dynamic choices stayed fixed.

Across 353,449 historically served starts on development evenings (17:00–19:00), capped wait averaged 250.24 seconds and 96.736% had pickup before 600 seconds, weighting dates equally. On the same inputs, [split simulations](development.csv) averaged 329.18 seconds and 84.38% served at 4,000 versus 250.00 seconds and 96.79% at 6,000. The median of recorded daily medians was 223.5 seconds overall and 220.0 among pickups before 600 seconds. The historical share measures timely pickup among completed trips. It cannot identify actual completion or fleet size. All eight stocks remain in the analysis.

| Initial idle | Dev served median, s | Dev served, % | Dev capped mean, s | Confirmation served, % pooled → split | Extra wait, s [95%] | Extra empty min / served | Baseline extra cars |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 500 | 293 | 56.5 | 436 | 57.43 → 56.87 | 10.4 [9.5, 11.2] | 0.38 | 431 |
| 1,000 | 290 | 60.2 | 423 | 60.89 → 60.30 | 11.6 [10.6, 12.6] | 0.38 | 461 |
| 2,000 | 281 | 67.7 | 397 | 68.09 → 67.40 | 14.0 [12.4, 15.7] | 0.40 | 461 |
| 3,000 | 273.5 | 75.6 | 367 | 76.14 → 75.45 | 15.8 [14.6, 17.0] | 0.36 | 423 |
| 4,000 | 263 | 84.4 | 329 | 84.59 → 83.68 | 19.3 [18.3, 20.5] | 0.32 | 499 |
| 6,000 | 238.5 | 96.8 | 250 | 96.68 → 95.90 | 20.4 [19.0, 22.0] | 0.24 | 524 |
| 6,500 | 218.5 | 98.2 | 231 | 98.25 → 97.57 | 18.5 [17.2, 19.8] | 0.21 | 497 |
| 7,000 | 191.5 | 99.0 | 212 | 99.20 → 98.62 | 18.2 [15.6, 20.8] | 0.20 | 536 |

[Wait interpolation](extra.csv) uses comparison-only stocks above 7,000. Removing one date at a time yielded [493–508 extra cars at 4,000](interpolation-audit.csv). Nine [sensitivity settings](sensitivity-intervals.csv) covered 500, 4,000 and 7,000. All 28 passing baseline and sensitivity cases increased wait and reduced completion. Of the 21 that met the protocol rule, 13 cleared both thresholds, four cleared only wait and four cleared only completion. Seven cleared neither. [Threshold audit](practical-thresholds.csv)

## Where the gaps appear

**At 4,000 cars, both groups waited longer, but completion rates moved in opposite directions.** Compared with pooling, split access added 57.2 seconds of mean wait for Lyft-labeled requests and 6.0 seconds for Uber-labeled requests. Across 12 dates, the simulation completed 5,445 fewer Lyft-labeled trips and 2,244 more Uber-labeled trips, a net loss of 3,201. The daily completion rate fell on all 12 dates for Lyft-labeled requests (mean change −5.737 percentage points). It rose on eight dates and fell on four for Uber-labeled requests (mean change +0.826 points).

The [mean completion changes](headline-subgroups.csv) had these same signs at all eight starting fleet sizes, though individual days varied. The request labels come from recorded trips. The simulation holds demand fixed and assumes initial driver availability, locations, app assignments and access rules. These differences describe those assumptions and cannot establish how either provider performed in practice.

**The [area leaders](heterogeneity.csv) are the largest point estimates.** In 9 of 16 comparisons across eight starting fleets and two outcomes, the exploratory 95% interval for the gap between first and second included zero. At 4,000 cars, lower/central neighborhoods exceeded Harlem/East Harlem by an estimated 3.62 seconds of added wait [−4.09, 11.42]. Ranges in the table span the tested starting fleets in each row.

| Initial idle | Largest wait increase (seconds) | Largest completion loss (percentage points) |
|---|---|---|
| 500–3,000 | Harlem/East Harlem (18.7–28.7) | Northern Manhattan (1.48–1.97) |
| 4,000 | Lower/central neighborhoods (28.7) | Northern Manhattan (1.76) |
| 6,000–7,000 | Northern Manhattan (27.4–29.5) | Downtown (1.16–1.69) |

One comparison changes direction. The split wait penalty in lower/central neighborhoods minus that in Northern Manhattan was +13.22 seconds [5.83, 20.68] at 4,000 and −10.45 [−17.39, −4.98] at 6,000. We selected these comparisons after seeing the estimates and made no adjustment for multiple comparisons.

The rankings compare split with pooled service within the simulation. [Local fit](METHODS.md) is a separate question. At 6,000, equal-date capped waits in Harlem/East Harlem averaged 235.7 seconds in the development records versus 155.3 in split confirmation. The corresponding values were 264.4 versus 303.2 in Midtown East and 320.9 versus 334.7 Downtown. These are different dates and include capped failures in simulation.

At 4,000, the two leading areas above had 58,170 and 16,230 requests respectively. Wait rose by 18.0 seconds for within-zone trips, 19.7 for between-zone trips and 18.1 for exiting trips.

**Time comparisons also change the hour, window length and fit of the starting fleet.** At 4,000 cars, one-hour wait penalties averaged 13.4 seconds on weekday mornings at 08:00, 15.4 on Saturdays at 22:00 and 21.0 on Sundays at 17:00. Split completion averaged 85.48% on Saturdays and 97.49% on Sundays. Weekend pickups and map bands use weekday speeds, with unknown error direction. We retained all four dates per weekend window. [February 11](hours-daily.csv) had 15,305 starts and a 28.24-second penalty versus 18.57 seconds on average across the other three Sundays. Completion fell 2.05 points that day versus 0.55 on average across the other three. [Super Bowl kickoff](https://www.nbcsports.com/nfl/news/where-is-the-2024-super-bowl-location-date-kick-off-time-and-more-for-chiefs-vs-49ers-game) was scheduled for 18:30 ET, after the 17:00–18:00 scoring window. The comparison cannot attribute the difference to the game. Across all four Sundays completion changed by −0.926 points, with a [bootstrap interval](hours-intervals.csv) of [−1.692, −0.380] and an exploratory paired *t* interval of [−2.175, +0.324]. [Breakdowns](heterogeneity.csv)

At 18:00 with 1,000 fresh synthetic idle cars and 60-second batches, splitting lost 38 matches in 50,195 sampled appearances. [Exploratory accounting](SHORTFALL.md) assigns 30 to extra isolation, five to connected shortages and three to neighbor competition in this cell alone. Driving ratios were 1.307× split and 1.106× half-shared versus predictions of 1.366× and 1.118×. Half-sharing recovered 65% of extra driving, close to two thirds. In contrast, [34 replayed batches](idle-summary.csv) from February 6 with 4,000 starting cars in the split simulation yielded 1,139 split versus 1,408 pooled matches on those same states. Neither snapshot identifies the cause of a full-day difference. [Atlas](atlas.png) · [Density](density.png)

**The [prediction](../../src/manhattan_matching/split/freeze.json) that dynamic wait penalties would exceed snapshot pickup penalties remains unsupported.** At 500, 1,000 and 2,000 fresh idle cars, [18:00 snapshots](atlas-summary.csv) with 60-second batches added 30.127, 23.128 and 18.287 driving seconds per rider matched in both arms. Dynamic capped wait rose 10.39, 11.60 and 14.00 seconds per request at those starting stocks. The numerical ordering runs the other way, but the endpoints, batches and available cars differ. In [February 6 replays](idle-replay.csv), pooled and split states averaged 252 and 271 idle cars at 4,000 initial cars, and 2,597 and 2,547 at 7,000. These comparisons cannot isolate feedback at matched supply. The illustrative calculation of 15,330 trips/hour × 30 extra seconds ÷ 3,600 ≈ 128 busy cars assumes steady throughput. It does not estimate the extra starting fleet.

## Access, dispatch and neighbors

Against myopic pooling at 4,000, splitting added 19.32 seconds, half-shared joint access 9.28 and random cuts 14.13. Half-sharing recovered 52% of mean delay, ranging from 47–61% across fleets. Separate half-shared dispatch beat joint by just 0.78 seconds. Its 11,855 daily conflicts count repeated simultaneous offers including warm-up and tail. Individual resolutions and rematch delays were not logged. [Shared drivers](extra.png) · [Contrasts](intervals.csv)

The random cut removed its own shadow mismatch count each batch. Total removals differed from split in all 96 day–fleet pairs. At 4,000, random, [fixed-threshold](sticky-daily.csv) and split cuts removed about 36.6%, 42.2% and 43.5% of repeated edge appearances. Fixed cuts added 16.67 seconds. Different car histories preclude unique attribution.

**The policy comparisons below, area additions and border restrictions were tested only at 4,000 starting cars.** They describe relatively scarce supply and may change at higher starting stocks.

On six dates, penalizing predicted duration lowered wait 25.6 seconds and raised completion 6.46 points but cut five-mile-plus completion 6.62 points. Nearest-first added 181 seconds and 0.81 completion points. It changes timing and retry order. Development-only 30-second batching and 60-second overflow changed wait by −1.1 and +13.9 seconds versus pooling. All 12 rerun baseline event hashes matched at 4,000. [Development](policies-dev-effects.csv) · [Confirmation](policies-effects.csv)

Adding 10% initial cars in all areas cut pooled wait 17.0 seconds. Summing eight separate changes predicted 18.3. The 1.3-second gap [−1.4, 4.5] is inconclusive. In an exploratory sum of the eight overlapping single-area simulations, **71.1% [68.42%, 73.50%] of signed wait savings occurred outside the area receiving cars**, compared with [84.4% if savings were proportional to request counts](METHODS.md). This share describes the separate interventions.

**The data do not establish that the outside share grew.** The estimate moved from 55.6% in the first 15 minutes to 83.2% in the last, a change of +27.6 percentage points [−2.12, 50.89]. The final share is unstable because its denominator, total savings per city request, was 9.55 seconds [−1.28, 22.85] and could be near zero. [Spillovers](spill.png) · Quarter-hour table

**Selected example.** At 16:00, 10% more starting cars meant 93–108 cars in Midtown West versus 19–25 in Northern Manhattan. Midtown West → Upper West Side had the largest first-quarter improvement among 56 cross-area pairs (−9.82 seconds). The two-hour change was −6.04 seconds. Only 6 of 12 dates improved in the last quarter (mean −2.01 seconds), so the example cannot establish reliable fading. Inspect each day and quarter-hour.

Blocking cross-area pickups lowered city wait 7.5 seconds but lost 2.30 completions per 100. Upper West Side wait fell 82.30 seconds and completion rose 2.21 points. Midtown East wait rose 32.24 seconds and completion fell 9.12 points. The border cut was not matched to the app cut in size. Without combining border restrictions with car additions, we cannot separate pickup spillovers from vehicles carried across borders by passengers.

## Checks and limits

T1 reconciled 39,024,511 rows and 20 raw fixture counts. T2 found zero violations in 7,295 route arcs, retaining three one-way pieces on 42nd. T3 median absolute distance error was 7.0% over 2,827 pairs, but median signed errors were −20.6% within zones and −15.4% for pairs with recorded medians ≥5 miles. T4 time error was 14.8% over 76,251 OD-hour medians versus 25.7% at city speed. These occupied-trip checks cannot validate pickup times. Each pickup uses the rider area's speed multiplier throughout, which can create jumps at borders.

T5 matched 1,000 brute-force cases. T6 served both contested riders. T7 checked 80,000 candidate pairs and replayed 204 live batches. T8 both pooled identities, T9 label swaps and T10 nested snapshot counts passed. T11 plane ratios 1.417, 1.153, 1.370 and 1.117 passed 2%. T12 independent conservation, T13 suppressed future arrivals, T14 input pairing and T15 fresh-process replay passed. Tests · Final checks
