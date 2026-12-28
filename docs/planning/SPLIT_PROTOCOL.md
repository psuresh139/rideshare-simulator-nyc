# Split-market protocol: one city, two apps

27 December 2026. Handoff for Astra medium. Run window 09:03–14:03 UTC. Extends PLAN.md, and uses [SPLIT_SOURCES.md](SPLIT_SOURCES.md) and SPLIT_AUDITS.md.

**Labels.** *Measured*: I computed it today from local files. *Assumed*: a design choice, reported as a range. *Prediction*: written before the experiment and scored afterwards.

## 1. Question and goal

**First experiment.** Take the same cars, riders, streets and trips. How much worse is service when they are divided between two apps than when one dispatcher sees everyone? Where and when is it worst, and how much does driving for both apps recover?

**Goal beyond the goal.** Learn how small local markets add up to a city: which borders between them matter (app, neighborhood, time), and when a change in one neighborhood is felt in another.

**Expected mechanism.** Splitting may barely change how many riders are matched at one instant. It makes pickups longer, longer pickups use up cars, and fewer free cars make later pickups longer still. A snapshot alone will therefore understate the cost. Measure both.

| Ambition type | Use here |
|---|---|
| Altitude | The ladder below |
| Depth | Raw trips, legal street directions, exact matching, closed-form checks, held-out days |
| Range | Spatial statistics (nearest-car scaling), queueing (Little's law), network science (removing links at random against in blocks), causal inference (paired shocks and spillovers) |

**Ladder**
1. **Measure** the split cost on a real street map, by place and time, with its uncertainty.
2. **Explain** it. Separate fewer options, poor coordination and knock-on car shortages, and predict the cost from local density.
3. **Generalize.** Compare cutting the city by app, neighborhood and dispatch rule on one scale, then test whether local effects add up to the citywide effect.

Finish rung 1 before starting rung 2. Rung 3 is attempted only if the clock gates allow it.

## 2. What is ready

| Item | State (measured unless noted) |
|---|---|
| Trips | `~/uber-data/processed/train-v1/staged-00..03.parquet`, requests 1 Jan–29 Feb 2024. Reading one filtered set took 8 s with pyarrow |
| Trap | `train-v1/trips/` holds only trips inside Manhattan. Use the `staged` files, or boundary trips vanish |
| Streets | City centerline snapshot, 14,116 rows, SHA-256 in SPLIT_SOURCES. Drivable directed graph: 8,795 nodes, 15,100 edges. Largest mutually reachable part: 6,878 nodes with road levels, 7,405 without |
| Routing | All 6,878 × 6,878 times: 5.5 s, 180 MB as float32 |
| Exact matching | 1,000 cars × 400 riders, pooled plus split: about 8 ms with SciPy |
| Python | Use `/opt/anaconda3/bin/python3` (NumPy, SciPy, Shapely, pyproj, pyarrow, Matplotlib, pytest; no DuckDB). In `.venv`, DuckDB imports, but importing NumPy hung for 60 s because its files are offloaded to iCloud. Use `.venv` for DuckDB only |
| Machine | 8 GB RAM with 8.0 of 9.2 GB swap already used; 9.0 GiB disk free |

**Demand by request hour.** Tue–Thu, 9 Jan–29 Feb (24 days), standard unshared trips starting in the 61 eligible zones:

| Hour | Requests/day | Leave the domain | Lyft share | Request-to-pickup median / p90 | Enter from outside/day |
|---:|---:|---:|---:|---:|---:|
| 04 | 1,936 | 60% | 31% | 223 / 391 s | 578 |
| 08 | 12,711 | 16% | 26% | 250 / 500 s | 3,012 |
| 13 | 8,704 | 26% | 22% | 171 / 335 s | 1,732 |
| 17 | 14,005 | 22% | 25% | 226 / 457 s | 2,136 |
| 18 | 15,330 | 20% | 26% | 240 / 496 s | 2,299 |
| 22 | 11,431 | 34% | 28% | 254 / 514 s | 2,142 |

At 18:00 the median zone gets about 237 requests an hour, or four a minute, and 3% of trips stay in their zone. Local markets really are small, and trips between zones are the norm.

These counts exclude shared, wheelchair-accessible and Access-A-Ride trips. The raw counts in SPLIT_AUDITS include them, so the two tables should differ. Reconcile them in Stage 0.

## 3. Rules that do not bend

- **No April.** Load only an explicit list of allowed files, and assert every request date is before 1 March 2024. March stays sealed in this run.
- **No old artifacts.** Do not read `artifacts/`, old campaign results or old fitted parameters. Geography, staged trips and hashes are allowed.
- **Never thin demand to save compute.** Thinning changes density, which is the effect being studied. Shrink the area, hours or days instead.
- **Never tune to the split result.** Fix fleet, speed and return settings on development days, before confirmation arms run.
- **Resources.** At most 2 workers and 1.5 GB total memory across them. Share the time table by memory map. New data under 1 GB in `~/uber-data/split-v1/`. Stop if free disk falls below 5 GiB. Store summaries, seeds and 20 full example logs only.
- **No commits, no delegates, no scraping, no new installs** unless a gate fails without one.
- Code goes in `src/manhattan_matching/split/`, tests in `tests/split/`, results in `reports/split/`. Do not edit the old engine.

## 4. Model

### Street map and reachability
- Join segments at endpoints by position **and** level code. Direction: FT forward, TF backward, TW both, NV excluded. Start with road types 1, 2, 3, 4 and 9, after confirming their meaning in the city's documentation. Inspect the roughly 500 nodes lost when levels are used: genuine overpasses or a join error?
- Place cars and riders **along** segments. The average segment is about 86 m, or some 17 s at 5 m/s, so snapping to corners distorts short pickups. Handle a rider ahead of or behind a car on the same one-way block.
- Pickup time = remaining block + routed time + rider's block + access time (*assumed* 30 s; test 0 and 60).
- Speeds: road-class base × area-and-hour multiplier, fitted to occupied trip times on development days. Do not claim single-street speeds. Repeat headline results at 0.75× and 1.25× pickup speed.
- Zones locate trips; exact points are synthetic. Sample by street length inside the zone, and repeat with clustered points.

### Matching
- An edge exists if the car is idle, the app link allows it, pickup is ≤480 s, and arrival is before the rider's 600 s limit.
- Every 10 s, maximize matches, then minimize total pickup seconds. Use integer seconds and a match bonus larger than the largest possible total pickup time. Break ties by fixed keys that never contain the app name.
- Cars do not reject trips or cancel. Prices and demand do not respond. This isolates the physical effect.

### Cars over time
- A matched car drives to the rider, carries them for the **recorded** occupied time, then becomes idle in the destination zone. This is what links neighborhoods.
- Trips leaving Manhattan remove the car. Recorded inbound trips add a car, with that trip's app label, at drop-off. Some departed cars return empty: *assumed* share and delay, drawn once per trip and reused in every arm. Run none, slow (60 min) and fast (30 min).
- Fleet size is unknown. Sweep it. On development days, keep every fleet size whose split arm gives a median request-to-pickup time of 180–300 s; the 18:00 record is 240 s, including queueing and boarding. Two separate fleet ranges may fit, one scarce and one plentiful. If so, carry both.
- Weekday evening run: warm up 16–17, score requests from 17–19, continue demand to 19:30, then drain. Test a 2-hour warm-up once.

### App labels
- Riders keep the app on their record. Drivers get labels at the same citywide share, then separately at 50/50.
- Each driver has one fixed random number. A driver who uses both apps at 25% still does at 50%, so each step only adds links.
- The recorded trips were already served by a split market. Riders who gave up are missing in every arm. State this beside every completion figure.

## 5. Experiments

### A. Local market atlas (snapshots)
61 zones × 6 times: Tue–Thu 08, 13, 18 and 22; Saturday 22; Sunday 17. For each cell, draw 200 markets: riders waiting in that zone plus all cars that can reach them in 480 s.
- Pool requests over 60 s; repeat at 10 s. Place idle cars in proportion to recent drop-offs, at 500, 1,000 and 2,000 idle citywide. Later, replace this with idle cars taken from Experiment B.
- Run each market **alone** and **embedded** (neighboring zones' riders also compete). The difference is the local neighbor effect.
- Report cars and riders per market, links per rider, riders with no link, matches, pickup time, separate clusters, and results for trips within the zone, between zones and leaving Manhattan.

### B. Whole-city paired days (headline)

| Arm | Driver access | Dispatch | Isolates |
|---|---|---|---|
| B0 Pooled | All riders | One joint match | Best case |
| B1 Split | Own app | Two separate matches | Full split cost |
| B2 Half on both apps, joint | 50% see both | One joint match | Value of access |
| B3 Half on both apps, separate | 50% see both | Each app matches alone; if both pick a car, the nearer rider wins and the other waits | Coordination loss (B3 − B2) |
| B4 Random cut | All riders | One joint match after deleting as many links **at random** as B1 deletes | Fewer options against a divided market |

For B4, delete links by a fixed car–rider key, so a deleted link stays deleted. Match B1's average deletion rate and report the rate achieved.

- **Development:** Tue–Thu from 9 January to 1 February. **Confirmation:** the 12 Tue–Thu days from 6 to 29 February. Check the calendar and weather, flag unusual days, and keep them.
- 12 days × 5 arms × 3 fleets = 180 confirmation runs, one seed each. Use development days to compare seed noise with day-to-day variation.
- After that: B0 and B1 on Saturday night, Sunday 17:00 and weekday 08:00.

**Main measures**
1. Empty pickup minutes per completed trip.
2. Completed trips per 100 requests.
3. Mean wait, counting unserved riders as 600 s.
4. **Extra cars the split market needs** to match pooled mean wait, read from the fleet sweep. This is the figure to lead with.

Also report results by trip length, app, area and within/between-zone, plus pickup time for riders served in **both** arms. Average pickup time alone can improve because the hard riders were dropped.

### C. Other ways to organize (rung 2)
Use the same days, the middle fleet and 3 development days, then confirm only the two most informative on 6 days.
- **Nearest free car, immediately**, against 10 s and 30 s batches.
- **Neighborhood dispatch:** cars serve only riders in their current reporting group. This cuts by place instead of app. Compare it with the app split per share of links removed.
- **Overflow sharing:** a rider unmatched for 60 s becomes visible to the other app.
- **Destination-aware:** add the project's simple trip-duration penalty and report long-trip losses.

### D. Neighbors and the whole city (rung 3)
1. Add 10% more idle cars in one of 8 areas and rerun the paired days. Record the change in every area in 15-minute steps. This gives an 8 × 8 spillover table over time.
2. Predict adding cars to all areas by summing the eight effects, then run it. The gap measures how much effects overlap or reinforce each other.
3. Block pickups across area borders while cars still travel with passengers. This separates **reaching across a border** from **being carried across by a trip**.

## 6. Predictions to freeze first

With many spread-out cars and few riders, the nearest car's distance scales as 1/√density. If a rider's app has share *s* and a fraction *m* of drivers use both apps:

pickup ratio, split to pooled = Σ sₖ / √(sₖ(1 − m) + m)

| Shares | No drivers on both | Half on both |
|---|---:|---:|
| 50/50 | 1.41 | 1.15 |
| 75/25 | 1.37 | 1.12 |

So half the drivers using both apps should remove about **two-thirds** of the added pickup time. By Little's law, extra busy cars ≈ trips per hour × added pickup seconds / 3,600. At 15,330 trips an hour, 30 added seconds ties up about 128 cars.

*Measured feasibility check, not a result:* with uniform points at 5 m/s on the real graph, the split lengthened pickups 1.19–1.51×, while matches changed by at most 3.6 points and usually under 1. Access time is absent from this formula, so compare driving time only. Departures from the prediction are findings, not errors to tune away.

## 7. Using outside work

| Source | Use | Limit |
|---|---|---|
| Uber batched matching | Joint match and the contested-car test | Public description, not the production system |
| Uber H3 cells | Index and own small areas; shift the cell grid and check that answers hold | Cells never decide reachability; directed time does |
| Lyft ETA reliability | Report ETA error by area and hour; count riders whose last link vanishes when times worsen | Their accuracy figures do not transfer |
| Lyft and DiDi future driver value | Motivates destination-aware dispatch | It must beat the simple duration rule |
| Rosaia, NYC competing platforms | Compare direction and idle-car density | Includes strategic prices; do not tune to its 15% waste figure |
| TLC records | Times, zones, app, distance, duration | No idle cars, lost riders, driver identity or exact points |

Links are in SPLIT_SOURCES and PLAN_OPUS.md. I did not reopen them for this protocol.

## 8. Acceptance tests

| # | Test | Pass |
|---|---|---|
| T1 | Trip accounting | Every staged row is in one named group; SPLIT_AUDITS counts for 9 and 14 January reproduced exactly from raw data |
| T2 | Street directions | Fifth Avenue south, Madison north, 34th and 42nd Streets two-way; no illegal segment in 100 sampled routes |
| T3 | Map distance, judged by recorded trip miles | On held-out days, median error ≤15% across zone pairs with ≥100 trips |
| T4 | Trip time, held out | Median error ≤20% by zone pair and hour, and lower than one citywide speed |
| T5 | Matcher | Same optimum as brute force on 1,000 small random graphs, including no-link and tied cases |
| T6 | Contested car | Car X reaches riders 1 and 2, car Y only rider 1: joint match serves both |
| T7 | Links | Zero missing or extra links against exhaustive calculation on 200 snapshots |
| T8 | **Pooled identities** | One app with a 100% share, and all drivers on both apps with joint matching, each equal B0 event for event |
| T9 | Label swap | Renaming the apps changes nothing |
| T10 | Added links | In one snapshot, more shared access never lowers the match count. Not required over time, where early matches change later ones |
| T11 | Scaling | On a uniform wraparound plane, nearest-car ratios within 2% of Section 6 |
| T12 | Conservation | A separate log checker finds no lost, duplicated or teleported car and no rider served twice |
| T13 | No future knowledge | Changing hidden later trips leaves all earlier matches unchanged |
| T14 | Paired inputs | Rider, position, duration and initial-car hashes are identical across arms |
| T15 | Reproducible | The same seed gives the same summary hash in a fresh process |

T8 is the most valuable single test: any label leak or extra randomness breaks it. The T12 checker must not import the simulator.

**Statistics.** The day is the unit. Report the paired mean difference, all 12 daily values and a 95% day-bootstrap interval for each fleet. Call an effect practically important if its whole interval exceeds 0.5 completed trips per 100 requests or 15 s of mean wait. Fleet and return assumptions are separate scenarios; never average them into one interval.

## 9. Order of work and stop rules

Clock times are hard limits, not targets to fill.

| Stage | By (UTC) | Output | If it fails |
|---|---|---|---|
| 0 Freeze | 09:40 | Trip accounting, predictions, day split and config hash | Fix data before modeling |
| 1 Map | 10:25 | Routable graph, T2–T4, first map | T3 or T4 missed: publish the error, call the map "stylized timing", continue with speed ranges. T2 missed: stop and fix |
| 2 Matcher | 10:55 | T5–T11, Experiment A | T5–T9 missed: no results until fixed |
| 3 City engine | 11:40 | T12–T15, fleet and return ranges on development days | Engine late: reduce to 17:00–18:00 scoring and 8 days, never lower density |
| 4 Headline | 12:30 | Experiment B confirmation | Finish B0 and B1 for all fleets before B2–B4 |
| 5 Explain | 13:10 | C, then D if C is finished | Drop D first, then C |
| 6 Report | 13:50 | Map page, short report, limits | Always deliver; no new runs after 13:15 |

**Say "no conclusion" if** the sign of the B1 − B0 difference changes across fleet, speed or return settings that all pass calibration. Then report which assumption flips it. A small or zero split cost is a valid result.

**Known weak points**
- Two unknowns, fleet and pickup speed, can produce the same waits.
- 2026 streets stand in for 2024, and turn restrictions are missing.
- Fixed demand hides riders who would leave after longer waits.
- Random app labels may miss real clustering of Uber and Lyft drivers.
- February days share a season, so confirmation is not proof for other months.

## 10. Deliverables

1. **Map page**, `reports/split/map.html`: one self-contained file under 8 MB with real street lines. Pick a place and time to see areas reachable in 2, 4, 6 and 8 minutes, the local cars, riders and links, and the chosen matches. Toggle pooled, split and shared drivers. Mark positions "synthetic" on the page. Save a PNG too.
2. **Report**, `reports/split/REPORT.md`, two pages: extra cars needed, where and when the cost is highest, predictions against results, every test with its number, and what would change the answer.
3. **Four charts:** split cost against local density (with the predicted curve), zone-by-time atlas, extra cars by share of drivers on both apps, and the area spillover table if finished.
4. **Tables and config:** one summary row per run, hashes, seeds, and one command that rebuilds the figures.

## 11. Rewritten prompt

```text
Execute manhattan-matching-research/docs/planning/SPLIT_PROTOCOL.md. Window ends 14:03 UTC.
Work alone. No commits, no April, no March, no files from artifacts/ or old campaigns.

Find out what it costs Manhattan when the same cars and riders are divided between two apps
instead of one dispatcher seeing everyone. Express it as extra cars needed, extra empty
minutes and lost trips, by place, time, trip length and share of drivers using both apps.
Then explain it: fewer options, poor coordination, or cars tied up on longer pickups.

Start from raw request rows and the city's legal street directions. Build a real routable
map where reachability is directed travel time. Show small driver-rider markets changing
across neighborhoods and hours, and cars linking them as trips end elsewhere.

Before running anything, write down the Section 6 predictions, day split and settings.
Keep riders, positions, durations and starting cars identical across arms. Run full demand
density. Finish pooled and split before any other arm, and rung 1 before rung 2.

Judges, none of which is your own opinion: recorded trip miles and times on held-out days,
brute-force matching on small cases, the 1/sqrt(density) law, exact equality of the pooled
identities (T8), and a log checker that does not import the simulator.

Pass: T1, T2 and T5-T15 all pass, T3 and T4 are met or their misses published, and the
split effect is reported with daily values for every plausible fleet size. If its sign
depends on an assumption, say so and name it. Do not change a threshold after seeing a
result. Deliver the map page, the two-page report and the run table by 13:50 even if later
stages are unfinished, and list what was not done.
```

## 12. Next

Rung 1 can be finished and checked with what is on this machine. Start Stage 0 now. Its first two actions are to write the frozen config and to reproduce the SPLIT_AUDITS boundary counts.
