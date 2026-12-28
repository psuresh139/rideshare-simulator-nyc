# Where should the fleet be at 17:00?

Written before the pilot. Choose one reusable rule for placing every free car on each app. How much waiting can it prevent over the next two hours, how long does that advantage last, and what survives if the cars must drive there? This is a joint planning benchmark with separate dispatch pools. It assumes cooperation and full compliance.

Use 7,000 starting cars. In GATES_PROTOCOL the January median pickup was 229 seconds against 227 recorded. At the utilization-based 10,000 it was 144. The closer fit leaves room to improve service. A severe shortage could leave few free cars to position. Report the actual idle counts by app. Repeat the frozen comparisons at 10,000 descriptively, without choosing again.

## What we know

Public trip records give times, zones, app, trip length and recorded waits for trips that happened. They miss unsuccessful requests and idle locations. Treat recorded requests as fixed even if service changes. Follow gates/build.py and city2.Evening for the trip filters, incoming cars and sampled street points. The starting fleet, app assignments for those cars, road speeds, return behavior, dispatch and all alternative outcomes are modeled. Initial cars are sampled from recent destinations. The reference is where cars actually finish the simulated warm-up. No GPS claim is possible.

Use exactly the build.study calendar in the following months, in date order. Check it against flows.json before scoring.

| Use | Months | Evenings |
|---|---|---:|
| Fit maps and search | Sep–Dec 2023, Jan–Feb 2024 | 66 |
| Exact selection only | May–Jun 2024 | 25 |
| One final judgment | Sep–Oct 2024 | 27 |

Pilot on 2024-02-06 only. Keep March and April 2024 sealed and excluded. No other months. These splits are fresh for layout selection only. Other studies have used these dates.

For **all** simulations replace city2.empties in a private adapter with the identical gate formula summed only over the 66 fit dates. Otherwise it reads future months. Keep the existing monthly speed tables, same-evening app share and return draws inside the environment only. Those retrospective quantities make this a conditional replay, not a live forecast. Policies see only the learned maps and current idle cars by app and location. Never feed future trips, returns, speeds or scoring results from the judging dates to a policy.

## One intervention

Replay from 16:00. At the 17:00 tick remove busy entries and admit releases due through that tick, before dispatch. Copy that state including prior waiting riders. Only these idle cars can move, once. Keep busy cars, promised pickups, later arrivals, car IDs, apps, rider order, tastes, destinations and return clocks fixed across arms until dispatch changes them. Use city2's keyed draws unchanged. No pooling, refusals or new supply.

For each app independently use ascending eligible zone IDs. Learn the following vectors from pooled fit dates by app. D counts requests in [17:00,19:00). R counts requests in [17:00,17:15). B counts recorded drop-offs there in the same quarter hour, including inbound trips. Normalize D after adding one per zone.

* **Stay** leaves every car untouched.
* **Demand** assigns idle count N in proportion to D.
* **Greedy** places one car at a time where (R−B)/66 minus cars already placed is greatest. Break ties by smaller zone ID. This gives credit for expected incoming supply.
* **Search** uses the candidate shares and retention fraction in JOBS.json. Save the winning shares and actual zone counts, including zeros, for both apps.

Round fractional targets by flooring then giving remaining cars to the largest remainders, smaller ID first. Keep as many cars as possible at their kerbs in each zone, lowest car IDs first. Fill deficits in ascending zone order from surplus cars. For reproducibility choose the nearest remaining origin zone by directed zone_cost.npy to each deficit, lower zone ID then lower car ID on ties. Sample deficit kerbs with Network.sample using NumPy default_rng([271224, evening.key, app, zone, 801]) for each zone, common prefixes across maps (generate a fixed bank of N points per zone, then slice). Use this same assignment in both treatments. It is a cheap route plan, with no claim of minimum total travel.

First place cars instantly to isolate the value of geography. Then rerun **all** maps from the same fork with movers unavailable until 17:00 plus ceil(directed reach / destination-area speed at 17). No access charge for repositioning. Stay costs zero. Record movers, total empty car-hours, median and p90 drive and incremental rides per empty hour when defined. Lost availability is charged in the replay. This does not price fuel or earlier foregone work.

## Outside judge and pass marks

Use moves.cpp advance and thickness/engine.cpp assign with the original split rule, measured returns and full tail through end+610 exclusive. Every ten seconds maximize matches then minimize total pickup time. Require ETA including 30 seconds access ≤480 and request age plus ETA strictly <600 seconds. Preserve pending requests and invalidate stale moved-car edges. Verify unchanged replay against run2.whole on identical inputs.

For requests in [17:00,19:00), loss is mean seconds from request to pickup, assigning 600 to each miss. Each evening weighs equally. Gain is comparator loss minus candidate loss. Report paired service differences in percentage points, served-only pickup median and p90, gained and lost rider IDs as counts, and gain by app, origin zone and 15-minute request interval. Also report outcomes for the pre-fork queue separately. Show raw evening differences and the worst evening. Never count riders or layout draws as independent evenings.

1. **Can the GPU pick good maps?** On 1,024 pilot maps require Spearman rank correlation ≥0.60 and at least 32 of the GPU top 102 among the exact top 102. Also require positive exact improvement of the GPU top 32 mean over the pilot median. Fail any and stop.
2. **Does placement help?** On the 27 judgment dates the instant winner must save ≥2 seconds per request on average against each instant baseline, with lower confidence bounds above zero and service difference lower bounds above −0.10 percentage points. Two seconds at 34,650 requests would save about 19 rider-hours. The margin allows about 35 fewer pickups at that volume.
3. **Does it persist?** Against the baseline with lowest mean instant selection loss, require positive lower bound for instant gain in [18:00,19:00). A first-quarter gain alone cannot pass.
4. **Can it pay for the drive?** Require positive lower bounds for driven gain against each driven baseline including Stay, with the same service guard as H2. A failed H4 rules out recommending this immediate move on these criteria.

Freeze baseline ties in listed order. Test H2–H4 only at 7,000. Resample whole Monday-start calendar weeks with replacement 20,000 times using default_rng(271224), retaining all evenings in each sampled week and identical draws across contrasts. Use the fifth percentile as the one-sided lower bound. Report two-sided 95% percentile intervals too. Require every contrast within each claim. Treat H2 as primary and H3–H4 as secondary diagnostics. Few weeks and shared monthly fits limit precision. Report misses and uncertainty even when H2 fails. No second choice after judgment.
