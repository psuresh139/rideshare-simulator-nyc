# Which Manhattan riders lose a ride when apps split the driver pool?

Open the interactive replay · Recorded trip flows · The one pair · One extra car · [How to reproduce](REPRODUCE.md)

**In the simulation, the way apps divide the network matters even after holding the number of lost links fixed.** At 4,000 starting cars, splitting by app lost 21.25 matches across 24 snapshots of an average evening. Removing exactly as many links at random lost 14.15. In a separate two-hour experiment, pooling instead of splitting served an average of 267 additional requests. The two numbers measure different things. They cannot be added.

The [source](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) is a filtered set of **completed** NYC TLC rides in 2024. The records supply request times, zones, provider labels and trip durations. The model supplies street positions, available drivers, travel times to pickup, eligibility, dispatch and all misses. We cannot observe everyone who wanted a ride or gave up. No result estimates a real platform's acceptance, supply, earnings or welfare.

## Start with rider 10291

Open the replay on February 6. Select rider 10291 and inspect the first batch at 17:01. This rider and another person both need car 4055. It can get to the other person in 108 seconds, compared with 362 for 10291. Assigning the closer rider minimizes pickup time. The two riders together have only one available car. That proves a shortage, though a different priority could change which person loses.

Choose **Pool both apps**, press **Play changes**, then select **Follow the car**. The rule changes at 17:00, 58 seconds before this request. Car 4689 finishes an earlier trip at 17:01:23. Seven seconds later the split market sends it to 10216. Under pooling it goes to 10291. Pickup takes place at 17:03:23, after 145 seconds of waiting. Compare the two timelines as the car becomes available on different streets. They show paired histories. They cannot assign every subsequent change to one request.

With that common 17:00 start, 1,385 people gained service and 1,167 lost it, a net gain of 218. Another 20,376 got a different car. The rider screen selects the latest ten-minute fork at or before a request, or 17:00 for the added cars. Never sum the gains from different forks. [Three worked cases](STORIES.md) · [Paired records](common-fork.csv)

## What the graph proves

Dispatch runs every 10 seconds. A driver must be idle, be permitted by the market rule and reach the rider in at most 480 seconds, including 30 seconds of access time. Pickup must occur strictly before 600 seconds from request. The solver maximizes match count, then minimizes total pickup seconds. The citywide feasibility graph can connect neighboring taxi zones. Zone boundaries generally describe outcomes and do not prevent a match.

In the split replay 3,161 of 28,102 scored requests timed out. In their **first** batch, 439 had no reachable car, 564 had reachable cars only on the other app, and 2,158 had an eligible car but shared too few cars with other riders. Each first-batch shortage has a checkable witness. A first obstacle can change before timeout. The timeline shows subsequent batches. Twenty-six large witnesses are clipped for display. The full certificates remain available.

[Matching mathematics and research sources](MECHANISM.md) · [How this relates to the NYC thickness literature](NYC.md). Completed flows, options available at dispatch and the value of another car are three distinct measures.

## Four tests set before this run

The [decision record](../../docs/planning/THICKNESS_FREEZE.md) was recorded locally at 18:12 UTC on December 27. Its hashes check file integrity. They cannot independently establish the time of recording. The 12 Tuesday–Thursday evenings from February 6–29 had been viewed in earlier work. They are not an untouched validation sample. Intervals are 2.5th and 97.5th percentiles of 10,000 paired date resamples, without adjustment for multiple comparisons. They capture date variation conditional on the simulated inputs. They do not include uncertainty about supply, rider choices, travel times or the model. March and April were excluded.

| Question | 4,000 starting cars | 6,000 starting cars |
|---|---:|---:|
| H1 · Extra losses from the app cut versus equally many random deletions, per 24 snapshots | +7.10 [4.33, 9.85] | +12.98 [8.22, 17.47] |
| H2 · Low minus high supply, added misses per 100 waiting appearances | −1.16 [−1.64, −0.64] | −1.03 [−1.99, −0.14] |
| H3 · Net city gain divided by trips served by the added cars | 0.795 [0.557, 1.030] | 0.333 [0.219, 0.447] |
| H4 · Rank correlation of the 17:00 map with two-hour zone gains | 0.643 | 0.463 |

**H1 passed.** The app cut caused more lost matches than the average random cut on 11 of 12 dates at each fleet size. The pooled simulations provide 24 states per date and fleet, every five minutes from 17:00 through 18:55. Each state is held fixed. A person still waiting can appear more than once. The comparison uses 20 equal-count random cuts per state. Driver labels are synthetic, rider provider labels come from the records. [Daily values at 4,000](fragment-days-4000.csv) · [6,000](fragment-days-6000.csv)

**H2 went the other way per waiting appearance, giving each date equal weight.** At 4,000 cars the low group matched only 6.55 per 100 waiting appearances under pooling, compared with 25.99 in the high group. Fewer matches were available to lose. Losing all eligible links often replaced an existing shortage. This observation does not establish why the sign reversed. The groups use the 20 lowest and highest zones by idle cars physically present per waiting appearance. These bands come from the same states as the outcome. Long queues lower the measured supply ratio. A zone's misses depend on the chosen assignment. The reversal survived all equal-cost tie-breaks in these states. [Exact bounds and 13 neighborhood priorities](PRIORITY.md)

An exploratory check changes the denominator to the total number of pooled matches. Low minus high is −7.61 points at 4,000 but +0.78 [−1.04, 2.58] at 6,000. The latter changes sign and is imprecise. Weighting also matters. The 4,000 low group gained 29 matches across dates despite a positive equal-date mean loss of 0.24 per 100 [−0.06, 0.81]. Splitting increased low-group matches on 10 of 12 dates. February 13 alone accounts for the positive mean. That evening the group lost 23 matches over just 699 waiting appearances, the smallest daily count against a maximum of 13,744. Omitting that date as a sensitivity check gives −0.04 per 100. The high-group loss drives the contrast. The main test retains all dates. [Denominator and weighting checks](sensitivity.json)

**H3 was inconclusive at the prespecified 4,000.** Introducing ten cars in one zone at 17:00 yielded 3.11 own trips and 2.47 extra city trips per added car on average. The interval for their aggregate ratio includes one. With 6,000 cars those figures were 3.12 and 1.04. The second fleet is exploratory for H3 and H4. Own trips count requests placed during scoring. An added car can also take a ride requested before 17:00, affecting later dispatch without that trip appearing in the denominator. The ratio is not a fraction of individual trips attributable to an added driver. Neither fleet size is identified by public data. [Interventions](data/atlas.csv) · [Aggregate intervals](atlas-inference.json)

Each zone and date uses one draw of ten starting positions. Resampling dates carries that placement noise along with day variation. It cannot isolate the two. Both H3 and H4 inherit this limitation. At 4,000, the 12 daily H3 ratios range from 0.09 to 1.34, with four above one.

**What about the queue already waiting at 17:00?** Expanding both sides of the ratio to include those riders gives 0.744 [0.537, 0.940] at 4,000 and 0.330 [0.220, 0.438] at 6,000. At 4,000, these riders add 0.51 own trips and 0.22 net trips per added car. The interval now excludes one, but this check was motivated by the results. H3 remains inconclusive. All 1,464 event streams are identical to the original interventions. This changes who counts, with requests from 19:00 onward still excluded. [Queue definition](boundary/README.md) · [Paired changes](boundary/sensitivity.json)

**H4 passed the 0.5 point criterion at 4,000.** The instantaneous measure is the fraction of dates when a car with access to both apps adds a match on a pooled graph, averaged equally across street pieces in the zone. One seeded curb direction per piece is held fixed. The comparison is the two-hour gain per added car in groups of ten under split dispatch. This tests association across policies. It does not validate a placement forecast. The secondary fleet falls below 0.5. Exploratory [paired date resampling](rank-stability.json) gives ranges of 0.262–0.694 and 0.163–0.579. The 61 zone intervals are pointwise. Penn Station/Madison Square West was first in the two-hour ranking at 4,000, but its [resampled rank](rank-stability-4000.csv) ranged from 1 to 6.5 across the central 95% of draws. Fractional ranks indicate ties.

## What changes when the evening unfolds?

Each rule in this table starts at 16:00, including an hour of warm-up. Each date receives equal weight. Wait includes 600 seconds for a missed request. Changes are relative to split dispatch. The February 6 clickable replay instead keeps a common split warm-up and uses a later rule change.

| Starting cars | Rule | Requests served | Change in trips | Change in mean wait |
|---:|---|---:|---:|---:|
| 4,000 | Split | 83.68% | 0 | 0 |
| 4,000 | Half shared | 84.31% | +184 | −10.0 s |
| 4,000 | Pooled | 84.59% | +267 | −19.3 s |
| 4,000 | Same reporting area | 82.30% | −369 | −26.8 s |
| 6,000 | Split | 95.90% | 0 | 0 |
| 6,000 | Half shared | 96.55% | +197 | −11.7 s |
| 6,000 | Pooled | 96.68% | +235 | −20.4 s |
| 6,000 | Same reporting area | 90.47% | −1,566 | −27.2 s |

Day-to-day variation matters. At 4,000 the pooled advantage ranged from 164 to 384 additional requests served. At 6,000 it ranged from zero to 725. On February 13, both 6,000-car rules served 25,284 of 25,285 requests. Pooling still shortened mean capped wait by 16.8 seconds. On February 14, pooling served 31,691 of 32,262, compared with 30,966 under split dispatch. These dates illustrate variation without identifying its cause.

Half shared gives each car a 50% chance of joint access. The area rule replaces the app boundary with a geographic boundary. Its shorter average waits coexist with fewer people served. Choosing one metric alone would hide that tradeoff. [Date-level records](data/evenings.csv) · [All paired changes and intervals](evening-comparison.csv)

## Beyond the four tests

**Who keeps which links?** We randomized links separately within each rider's feasible set, keeping their exact number of options. Compared with splitting by app, this restored 3.66 matches [2.05, 5.42] at 4,000 and 7.96 [5.67, 10.13] at 6,000 on the H1 scale. Keeping each driver's degree instead restored 1.87 [0.82, 2.91] and 6.12 [2.90, 9.29]. Each control preserves one side, and their effects overlap. These secondary checks cannot isolate a causal contribution for each side. [Daily results](degrees/daily.csv)

**Can a few drivers bridge two markets?** In 329 of 576 snapshots pooling could serve more riders. In 43 of those snapshots, recovering the pooled count required more cross-app driver permissions than the number of missing matches. In the interactive example, neither driver helps alone. Only one of 11,628 pairs works. This is a selected case. The minimum counts optimize a single batch with no pickup-time objective or strategic driver behavior. [All states](bridges.csv)

**What if only one car arrives?** Explore 1,440 placements across six zones at 4,000 starting cars. These zones span the ranking observed for groups of ten. City trips decreased in 414 of 1,440 runs and stayed unchanged in 146. Changes ranged from −25 to +34 with a sample standard deviation of 8.33 trips. The single-car net-to-own ratio was 1.10 [0.30, 1.85], compared with 0.84 [0.60, 1.06] for groups of ten in the same six zones. The estimates do not establish a difference between the two ratios or an individual-driver ratio below one. All six paired date intervals for the difference between one car and ten per car include zero. This comparison cannot establish that the effects scale linearly. [Summaries](single-summary.csv)

**A car can change the queue before its first scored trip.** In 161 one-car replays the added driver served no requests placed during scoring. In 127 of those the served set still changed. In every such case the driver took a request placed before 17:00. A replay of all 161 cases plus every Midtown North placement matched the original event digests. The first changed batch always coincided with first dispatch of the new car, or neither occurred. [364 distinct traces](traces.csv)

## What if riders and drivers respond?

Change the assumptions. These two exploratory scenarios use 972 replays on 12 development dates from January 9 through February 1. Changes in participation and home app follow explicit update formulas. They do not identify true elasticities. [Formulas, grids and stopping rules](../../scripts/thickness_scenarios/README.md)

**C · Price and participation.** With split dispatch, a price response of 0.5, wait response of 0.02 per minute and entry coefficient of 1,000, raising the normalized price from 0.9 to 1.1 increased the fraction served among remaining requests from 94.18% to 97.87%. Retention fell from 93.94% to 85.32%. Multiplying retention by conditional service gives about 88.5% versus 83.5% of the original request pool served. These are interpolated scenario values. All 1,215 iterations from different settings and starts settled. In 54 cases the target hit an imposed bound.

**D · Driver switching.** The smaller app starts with a 25% choice probability at equal activity. With sensitivity 8, the split rule settled near 11.35%, versus 22.87% with half shared and 26.36% under pooling. At sensitivity 20 the split target hit the imposed 5% floor from all five starts, versus 17.79% with half shared and 31.00% under pooling. All 75 runs settled. The widest spread across starts for any one setting was below 0.006 percentage points. We found no material dependence on the tested starting shares. This does not prove uniqueness.

Under pooling, home labels made **no difference to the dispatch records**. Even so, sensitivity 20 produced a share near 31% because random driver cohorts had slightly different realized activity. The response rule amplified that noise. The same random home labels enter split and half-shared comparisons, so they can carry similar noise. Subtracting the pooled gap would not provide an exact correction. Dropping one date at a time gave a pooled range of 29.06%–32.85% across all starts at sensitivity 20. Giving both pooled cohorts equal activity by construction returned every starting share to 25% within tolerance. All 900 date-omission paths settled. The [ranges](behavior/switching-ranges.csv) measure sensitivity to inputs. Neither these shares nor the floor establish real-world tipping.

## What ran on the RTX 3060

The PBS machine used a 12 GB RTX 3060. GPU eligibility agreed with CPU results over 66,511,751 candidate pairs and 1,178,363 eligible links in 600 states. The atlas evaluated 428,216,061 rider-location pairs across 9,321 street pieces and 120 states, with three access labels. Independent checks covered 45,941 rider removals and 3,355,560 values. Full assignment with pickup-time tie-breaking and the event simulator ran on CPU.

| Workload | CPU median | RTX median |
|---|---:|---:|
| Eligibility, one graph | 0.60 ms | 1.10 ms |
| Eligibility, 64 graphs | 146.91 ms | 49.2 ms |
| 4,000-car atlas batch | 3,918.20 ms | 94.43 ms |

Five measured runs include transfers and synchronization. Initializing the GPU network took a separate 512 ms. These are component timings, excluding simulation, file preparation and rendering. The single graph was faster on CPU. [Measurements](data/core-cuda.json) · [Toolchain](data/environment.json)

Two additional CUDA experiments solved maximum match counts without a pickup-time tie-break. The [market-share grid](surface.csv) evaluated 10,517,760 masks across the same 576 states, including repeated controls. It took 7.88 seconds for transfers and solving across six jobs, 28.86 seconds summed runner time. The one-sided degree controls evaluated another 294,912 masks in 4.93 seconds of transfers and solving. All 14,400 and 5,760 respective SciPy sample checks agreed. The number of dates is still twelve.

## Scope

This is a stylized marketplace on a directed street network. Within Manhattan, a driver waits where a trip ends. The city’s [street centerlines](https://data.cityofnewyork.us/City-Government/NYC-Street-Centerline-CSCL-/inkn-q76z) are a proxy for the 2024 network. A street-level result depends on the assumed direction, curb and pickup speed. External arrivals, boundary exits and modeled returns can change supply. Observed trip durations are held fixed as dispatch changes. There is no live traffic feedback, street-level GPS ground truth, driver refusal model or observed queue of abandoned requests. The data do not identify a unique true fleet or a platform's proprietary rules.

**What remains untested.** The explorer replays stored rule changes at selected times. Arbitrary live interventions, actual adoption rates, commercial pricing and independent validation on fresh months remain open. The alternative denominators, expanded queue and single-car comparisons are exploratory additions. They leave the four original decision rules unchanged.

[Protocol](../../docs/planning/THICKNESS_PROTOCOL.md) · [Audit record](../../docs/planning/THICKNESS_AUDITS.md) · [Compute checks](data/STATUS.md)
