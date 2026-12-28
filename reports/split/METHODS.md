# What the experiment measures

Each trial starts with an assumed number of idle cars, sampled from the spatial distribution of the previous 30 minutes of drop-offs. The initial number is not a count of unique active drivers over a shift. The previous hour of requests builds service in progress before scoring. Cars wait where they finish. Idle cars outside the boundary cannot serve pickups inside until an inbound drop-off or modeled return. Each external arrival is a new car with the recorded app. An outbound trip consumes its recorded occupied time, then either leaves permanently or returns to a fresh point in its origin zone after the specified delay. This return is a model assumption. The ledger keeps these cars separate from inbound additions.

**Exposure.** February descriptions appeared in the protocol before any policy experiments. We reserved February 6–29 Tue–Thu for paired policy comparisons. All twelve days stay in the sample, including [snow on the 13th and rain on the 27th and 28th](https://weatherspark.com/h/m/147190/2024/2/Historical-Weather-in-February-2024-at-New-York-City-Central-Park%3B-New-York%3B-United-States), Valentine's Day and the [school recess](https://pwsblobprd.schools.nyc/prd-pws/docs/default-source/default-document-library/school-year-2023-24-calendar-corrected.pdf) on the 20th–22nd. The fixed speed model does not adapt to weather. Development 18:00 request-to-pickup median was 222 seconds, compared with the exposed 240-second reference. The acceptance window remains 180–300 seconds.

**Accounting.** [TLC](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) records served trips only. We used valid-time, standard-service HV0003/5 requests with a study-zone origin or destination. The four staged files carry dates inside January and February, including 2,295 rows from adjacent pickup partitions. Only January and February raw files were opened. Coverage fingerprints check source row, request, provider and endpoints. They are not a byte comparison of every field. The raw boundary examples precede service and quality exclusions. See account.json for both populations. Recorded occupied time is drop-off minus pickup, including when simulation shifts the pickup clock. No model for prices, refusal, abandonment before logging, repositioning or extra demand.

**Streets.** [NYC roadway classes](https://data.cityofnewyork.us/api/views/spax-mybh/files/9a274c14-c43e-41d8-893d-5b524f505dfe?download=true&filename=truck_route_nyc_metadata.pdf) 1, 2, 3, 4 and 9 are streets, highways, bridges, tunnels and ramps. Use status 2 and directions FT, TF or TW. Merge each multipart record in digitized order. Join only matching endpoints at the same level. The largest strongly connected component excludes disconnected pieces, including some bridges and limited-access connectors. There is no guarantee every grade separation is correct. Current street geometry proxies 2024 and omits turn bans. Origin and destination curbs are synthetic, sampled along ordinary streets clipped to TLC polygons in EPSG:2263, with a random legal direction on two-way roads. The clustered alternative picks four fixed length quantiles per zone before sampling within the chosen pieces.

The routing weight is meters divided by a road-class factor (1, 1.8, 1.4, 1.4, 1.2 respectively). For every OD pair, use 512 independent point pairs to estimate median shortest distance and median route weight. Divide median weight by observed median occupied seconds per OD-hour, then take trip-count-weighted medians by origin area and request hour on development days. Weekend pickup times and map travel-time bands reuse Tuesday–Thursday development speeds at the corresponding hour and origin area. The direction of weekend error is unknown. Refit a single scalar for comparison. These checks judge OD medians. They cannot validate individual pickup estimates. [Lyft ETA engineering](https://eng.lyft.com/eta-estimated-time-of-arrival-reliability-at-lyft-d4ca2720bda8) motivates area-hour diagnostics and first-link loss under slower travel. Access adds 30 seconds, excluded from empty driving minutes.

**Dispatch.** [Uber's matching description](https://www.uber.com/us/en/marketplace/matching/) motivates joint batches. [Uber's H3 article](https://www.uber.com/us/en/blog/h3/) motivates spatial aggregation. Zone labels summarize travel. Standard matching never tests a grid boundary. In each 10-second batch, a link needs a car available now, a compatible app, rounded-up pickup time at most 480 seconds and arrival strictly before 600 seconds of wait. Maximize count, then minimize pickup seconds. Only the assignment uses the batch clock. Service and arrivals have second resolution. The separate-app case resolves a doubly assigned car by shortest pickup then fixed order, without immediate rematching. The random cut ranks physical edges by stable rider–car keys and removes the current shadow split count. Its cutoff can change over time. Neither pooled cardinality dominance nor monotonicity in shared access is guaranteed across time.

**Interpretation.** [Lyft dispatch research](https://arxiv.org/abs/2310.13810) and [DiDi's dispatch study](https://www.kdd.org/kdd2018/accepted-papers/view/large-scale-order-dispatch-in-on-demand-ride-sharing-platforms-a-learning-a) motivate tracking future supply. No value function is learned. [Rosaia](https://onlinelibrary.wiley.com/doi/10.3982/ECTA21773) attributes 21% of driver-generated traffic to waste from market power and fragmentation jointly in the published abstract. This supersedes the protocol’s 15% reference. Neither figure enters calibration. Our experiment holds demand fixed and cannot identify equilibrium or welfare effects. The order of effects may reverse when supply, speed, missing trips or behavior change.

**Snapshots.** Sample 200 day-and-minute combinations with replacement per period. The ten-second windows are the ends of the same sampled minutes. Use 500, 1,000 or 2,000 length-sampled idle cars drawn from the preceding half-hour of destination counts. All 61 zones share the same minute and cars. The stand-alone solutions reuse cars independently and must not be summed as a feasible city dispatch. Embedded matching includes all competing city riders. Each component contains at least one feasible link. Cars and components can be counted in multiple local graphs. The selected map minute is the first linked example. Use the aggregate panels for frequency estimates. A zone without a linked example still contributes its draws.

**Exploratory development comparison.** In staged trips, select Tuesday–Thursday dates January 9–February 1, positive pickup zones and local request seconds in [61,200, 68,400). Within each date compute the mean of `min(w,600)` and the fraction with `w < 600` across all recorded starts. Average those statistics equally over dates and compare with mean `wait` and `completion` for split arm 1 by fleet in [development](development.csv). Daily input counts match. For the served-wait comparison, take the median of daily medians, first using every recorded wait and then restricting recorded waits to under 600 seconds. The earlier 222-second figure covers the 18:00 hour only. These checks leave the original fleet screen intact.

**Interval sensitivity.** For each date, take `completion_alt − completion_ref` in percentage points for contrast `1-0`. Use [baseline](daily.csv) at 6,000 and [Sunday](hours-daily.csv) at 4,000 separately. The exploratory 95% paired interval is the daily mean difference ± the 97.5th percentile of Student’s *t* with `n−1` degrees of freedom times the sample standard deviation of differences divided by √n. Here n counts dates (12 and 4). Four Sundays give little information about the shape of the sampling distribution. The paired day bootstrap remains primary.

**Fleets.** The screen uses the median across twelve development-day served medians. Mean capped wait instead averages all requests, counting every unserved rider as 600 seconds. Blank fleet equivalents mean that the observed grid did not bracket the target. The point estimate interpolates mean waits at the first crossing above the reference fleet. Bootstrap intervals for extra cars condition on a bracket and report the fraction bracketed. Day-level intervals never pool sensitivity settings. The two-hour warm-up regenerates the rider and car samples, so its effect includes placement noise.

**Platform parity.** Some equal segment keys were ordered oppositely under ARM and x86 NumPy. The saved 440 tie positions restore the original curb choices and reproduced the reference three full-day event hashes on Linux. All baseline arms use identical random streams. Different initial fleet sizes share initial-car templates. Inbound indices shift with fleet, so random-cut edge ranks are coupled within a fleet only. Hashes are evidence of aligned inputs, not evidence for the behavioral assumptions.

**Supply response.** [Ghili and Kumar](https://arxiv.org/abs/2108.05954) find that thinner markets can draw supply toward busier locations. Here the only endogenous redistribution is the movement of assigned cars. Drivers neither relocate strategically nor change hours. Read each area's percentage-point gap beside its request volume and absolute difference in trips. [Guo and colleagues](https://bpb-us-e1.wpmucdn.com/sites.mit.edu/dist/8/1640/files/2024/02/guo_multihoming.pdf) study frictions in switching and working across platforms. The 50% scenario is an access assumption, not an adoption estimate. Conflicts count simultaneous offers over the whole run including warm-up and tail. They can recur for a rider. They do not identify individual rematch delays.

**Changing membership.** For each day, the pooled-only share is (pooled served − served in both) / requests. Similarly compute split-only. The difference between the two is the net completion gap with sign chosen for the reference arm. Both directions reflect a simulation with fixed recorded demand and synthetic drivers. A net loss does not imply every rider is worse off.

**Sources versus inferred data.** On the flow view the denominator is all included request dates for the hour. The request time fixes the hour for both origins and destinations, never the time of vehicle release. On the pickup view each zone's first linked example is selected independently, so moving to another zone can change the sampled minute. The sums of the sampling counts can include the same recorded request more than once. All completion percentages refer to a simulation conditional on previously completed TLC journeys.

**Interpolation audit.** At 4,000 initial cars, omitting one day at a time gave 493–508 extra cars. This checks date influence only. At 6,500 the full estimate stays inside the screened grid but five omissions require comparison-only support. At 7,000 all twelve do. [Leave-one-date-out brackets](interpolation-audit.csv)

**Monotonicity.** On an identical snapshot, access only adds feasible edges. Over time it also changes car locations and release times. In the exploratory access audit, increasing sharing from 50% to 75% at 1,000 cars shortened capped wait by 2.65 seconds on average, while completion fell on seven of twelve days. The mean decline of 0.076 percentage points is below the prespecified 0.5-point threshold. It is the only sign reversal in 32 adjacent-share mean completion comparisons. None of the 32 mean waits rose, although seven of the 384 individual day comparisons did.

**Two random cuts.** B4 ranks links by the fixed trip and car key, dropping exactly the number of mismatched edges on its own current graph. The threshold can shift on a subsequent batch. The [fixed-cut check](sticky-daily.csv) instead holds the hash threshold constant at each fleet's development mismatch fraction. On the 4,000-car confirmation runs it deleted 42.2% of edge appearances on an average day versus 36.6% for B4 and added 2.54 seconds to B4 mean wait. At 500 and 7,000 cars the corresponding wait differences were +0.13 and +0.42 seconds. A fixed cutoff guarantees persistence but cannot enforce exact instantaneous counts. Neither comparison is a unique causal partition of the wait penalty.

**Secondary policies.** Before observing C, choose the two alternatives with the largest absolute development mean-wait change from 10-second pooling. Test these on the first six February confirmation dates with 4,000 initial idle cars. Nearest tries waiting riders in request order at one-second resolution, reattempting older requests first after failed attempts. This changes queue discipline and timing together. The 30-second arm keeps joint optimization. The duration arm adds one tenth of predicted occupied seconds (rounded down) to the pickup cost after prioritizing maximum count. Forecasts are medians by OD on development days, excluding the day being scored, with an overall median fallback. Outside destinations share a single category. The implementation knows the reported destination but never uses the eventual occupied time in this score. Each long-trip comparison uses at least five recorded miles. No value is assigned to passenger welfare.

**Idle stocks from the simulation.** A separate replay takes 34 batches each from 500, 4,000 and 7,000 initial idle cars in both baseline arms on February 6. At 4,000 in the split-generated states there were 18,604 waiting rider appearances. Re-solving each instant with full access permits 1,408 matches versus 1,139 split. Riders can reappear in later batches. These replay counts are not full-day differences. Shifted square cell ordering tested the optimum independently of ownership. The engine does not require H3.

**Areas.** With pooled dispatch and 4,000 initial idle cars, add 10% of each area's starting cars rounded to the nearest car, then add the identical templates simultaneously (400 or 401 cars). [The matrix](spill-matrix.csv) averages within each pickup area weighted by scored requests over eight quarters on each day. The city comparison weights by requests before averaging dates. Individual additions differ in size. Midtown West received about 101 more cars, and Upper West Side riders saw about six seconds less mean wait. This estimates a particular intervention, not a per-car elasticity. The [joint minus summed effect](spill-intervals.csv) includes zero for both wait and completion. The border control still carries passengers across areas.

**Pickup load.** At 4,000, holding pooled completion volume fixed, extra driving implies about 65 car-equivalents over the two scored hours. Counting both the change in service volume and pickup time gives 59. These are [pickup-work equivalents](pickup-load.csv) calculated from service cohorts, not observed simultaneous busy cars. They omit boarding and driving before or after the scoring window is charged to the originating cohort. Neither is the interpolated starting stock needed to recover pooled wait.

**Reference cases.** In 34 February 6 pooled-state batches at 4,000, pooling and splitting matched 1,219 and 1,179. In 34 split-state batches they matched 1,408 and 1,139. The state sources differ. The normalized 1,000-car atlas is a separate sampling experiment and should not be read as a dynamic supply estimate. Two replicate seeds across three development dates put the within-day standard deviation of the 4,000-car delay penalty at 1.54 seconds versus 2.12 across date means. This is a small noise diagnostic, not a seed-integrated interval.

## Exploratory checks after review

**Paired intervals for areas and spillovers.** Sort the 12 confirmation dates by numeric day ID. Reuse the same resampled day indices from `np.random.default_rng(271224).integers(12, size=(10000, 12))` across areas, fleets, interventions and windows. Give each sampled date equal weight and take the 2.5th and 97.5th percentiles of each statistic.

For each area and date in [the subgroup table](headline-subgroups.csv), compute split minus pooled `wait_sum / n` and pooled minus split `100 × served / n`. For each outcome and fleet, select the two highest daily-average effects on the original sample. Keep those areas fixed in each resample and average their paired daily difference. Nine of 16 intervals included zero. The lower/central versus Northern Manhattan comparison uses the same procedure with those two areas fixed. These exploratory intervals account for neither selection nor multiple comparisons and cannot establish a complete ranking.

**Where the savings occur.** In each [single-area simulation](spill.csv), subtract the intervention's total capped wait seconds from the pooled baseline for each pickup area. Retain negative savings. Sum over all eight interventions, once for every pickup area and once excluding the area receiving vehicles in each intervention. Divide both sums by the same day's citywide request count, counted once. Average each rate over dates with equal weight, then divide the outside mean by the overall mean. Repeat within each quarter using that quarter's daily city counts.

| Scoring window | Outside seconds saved per city request | Total seconds saved per city request | Outside share | Proportional benchmark |
|---|---:|---:|---:|---:|
| 17:00–19:00 | 13.013 | 18.298 | 71.1% | 84.4% |
| 17:00–17:15 | 16.042 | 28.860 | 55.6% | 84.2% |
| 18:45–19:00 | 7.942 | 9.549 | 83.2% | 83.8% |

For the exploratory benchmark, allocate each intervention’s signed savings in proportion to request counts. For each date and window, multiply each intervention’s citywide savings per request by one minus the request share of the area receiving cars. Sum across interventions, average across dates and divide by the same overall mean as above. The final quarter approaches that benchmark, which alone cannot establish full mixing.

To reproduce the intervals from area results, use wait rows for the eight individual area origins. Sum `−n × delta` for each date and window, counting only rows with different destination and origin for the outside numerator. Divide each sum by the city request count for that window, counting each pickup area and quarter once across the eight interventions. In every resample compute 100 times the ratio of the two mean rates, then subtract the first quarter-hour share from the last. The final share’s interval extends from 54.78% to 106.25%. Total savings can approach zero or change sign, making this ratio unstable. The point estimate rises because total savings fall faster than outside savings. These are signed sums across overlapping simulations, not the response to adding cars simultaneously. A share can fall outside 0–100% if effects offset. The border-only arm permits occupied trips to cross but blocks cross-area pickups. It neither equalizes removed link counts with app splitting nor tests the same additions with borders closed. It cannot identify how much of the spillover passes through each channel.

**Border timing and distance.** Every segment of a pickup retains its road-class factor, but the entire route uses the speed multiplier for the rider's pickup group and request hour. Nearby riders across an area boundary can therefore receive discontinuous time estimates and different eligibility. For each supported [OD pair](distance.csv), signed error is 100 × (predicted median miles / recorded median miles − 1). With equal pair weights the median is −20.6% for 55 same-zone pairs and −15.4% for 685 pairs with recorded medians of at least five miles. These descriptive checks use the original ≥100 trips rule and leave the calibration unchanged. Read-only calculation · Results

## Exploratory checks on local fit

Run `python -B src/manhattan_matching/split/review_checks.py` from the project root on PBS. The read-only script reproduces the proportional benchmark and the two checks below.

**A citywide median cannot validate local waits.** Compare completed pickups inside the boundary on development Tuesdays through Thursdays, January 9–February 1, with split simulations on February 6–29 confirmation dates, both 17:00–19:00. The cohorts differ by date and by who received service. Historically, 3.38% waited at least 600 seconds and still received service, rising to 9.78% Downtown. The simulation imposes a 600-second cutoff.

| Pickup area | Recorded mean wait, s | 4,000 served wait, s (% completed) | 7,000 served wait, s (% completed) |
|---|---:|---:|---:|
| Downtown | 339.4 | 299.7 (67.2%) | 293.5 (93.2%) |
| Northern Manhattan | 256.9 | 217.4 (96.8%) | 137.0 (99.7%) |

These means weight served requests equally. In [confirmation subgroups](headline-subgroups.csv), compute `sum(wait_sum − 600 × (n − served)) / sum(served)` and completion `sum(served) / sum(n)` within area and stock.

**Occupied-trip duration errors vary with distance.** On the same development evenings, keep positive pickup and destination IDs, miles and duration. Group by pickup zone, destination zone and request hour, retaining cells with at least 30 records. Rebuild median route cost with the frozen seed and 512 endpoint pairs per zone pair. For each cell compute `100 × (cost / speed[origin area, hour] / median duration − 1)` using frozen speeds. Each cell has equal weight within its median recorded mileage band.

| Miles (lower bound excluded) | Cells | Median signed error |
|---|---:|---:|
| 0–0.75 | 76 | −31.20% |
| 0.75–1 | 262 | −16.22% |
| 1–1.5 | 626 | −4.45% |
| 1.5–2 | 532 | +0.60% |
| 2–5 | 1,144 | +4.55% |
| 5–20 | 115 | +20.99% |

These in-sample occupied trips cannot establish idle pickup speeds or show that the ±25% speed sensitivity covers pickup error.

## Exploratory fleet equivalents

For each setting in [headline](headline.csv) and [sensitivity](sensitivity.csv), average each metric over the 12 confirmation dates with equal weights. Let P be the pooled mean at 4,000 (arm 0), and A and B the split means at 4,000 and 7,000 (arm 1). For each of `wait` and `completion`, calculate extra initial idle cars as `3000 × (P − A) / (B − A)`. Round only the result. All targets lie between the endpoints. The calculation uses no extrapolation, retuning or new runs.

| Setting | Extra cars for pooled wait | Extra cars for pooled completion | 7,000 development screen |
|---|---:|---:|---|
| Baseline | 502 | 183 | Passed |
| 50/50 initial labels | 646 | 1,028 | Passed |
| No returns | 413 | 118 | Passed |
| 30-minute returns | 557 | 247 | Failed |
| 25% slower | 597 | 247 | Passed |
| 25% faster | 428 | 144 | Failed |
| Zero access seconds | 497 | 185 | Failed |
| 60 access seconds | 504 | 191 | Passed |
| Clustered positions | 481 | 170 | Failed |
| Two-hour warm-up | 584 | 229 | Passed |

All 4,000 endpoints passed the [development screen](practical-thresholds.csv). Failed 7,000 endpoints remain visible solely to show the arithmetic. The intervening stocks were untested under every sensitivity setting, including 6,000. No sensitivity has observations above 7,000. A straight line over 3,000 cars can hide curvature. On the finer baseline grid the [wait estimate](extra.csv) is 499 and the [completion estimate](completion-equivalent-exploratory.csv) is 149. The coarse estimates carry no uncertainty intervals.

## Local capped waits

Compare January 9–February 1 development and February 6–29 confirmation, Tuesdays through Thursdays, 17:00–19:00. For development, use the recorded starts defined above, join pickup zone to reporting group and average `min(w,600)` within each date and area. For confirmation, filter [subgroups](headline-subgroups.csv) to arm 1 and fleet 6,000, then use each area’s daily `wait_sum / n`, including 600 seconds per unmet request. Average the 12 daily means equally in each column. Unlike the served-only comparison, both columns retain every input. The dates differ, so the gaps combine cohort differences and model error.

| Area | Recorded development, s | Split confirmation at 6,000, s |
|---|---:|---:|
| Downtown | 320.9 | 334.7 |
| Harlem/East Harlem | 235.7 | 155.3 |
| Lower/central neighborhoods | 218.8 | 235.7 |
| Midtown East | 264.4 | 303.2 |
| Midtown West | 253.8 | 268.0 |
| Northern Manhattan | 246.5 | 153.6 |
| Upper East Side | 234.5 | 237.6 |
| Upper West Side | 218.7 | 194.0 |
