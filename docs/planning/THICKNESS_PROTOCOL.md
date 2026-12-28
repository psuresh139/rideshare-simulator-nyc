# Thickness protocol: why was this rider missed, and what would one more driver change?

27 December 2026. Window 18:07:35–19:47:35 UTC. Extends the split study (`~/uber-data/releases/split-3c44a0536c02`, [SPLIT_PROTOCOL.md](SPLIT_PROTOCOL.md)). All times UTC.

**Labels.** *Recorded*: in the TLC file. *Synthetic*: we placed it. *Rule*: a dispatch setting we chose. *Scenario*: an assumed behavior. *Checked*: I confirmed it while planning. *Prior result*: from the split report. Every number and map mark in the product carries one of the first four.

## 1. Outcome

A reader clicks a rider the simulation failed to serve, sees the cars and riders around them, and reads a reason that can be proved: "7 riders here can be reached by only 6 cars." They change one rule and watch the effect spread through Manhattan over the next two hours.

**Goal beyond the goal:** a proof-backed way to say where a ride market is thin, why, and what one more driver is worth there.

**One idea joins all three phases.** The search that proves a rider could not be served also marks every street where one extra car would raise the match count. Build it once and use it for the click, the Hall diagrams and the driver atlas.

## 2. What we start from

| Fact | Status |
|---|---|
| PBS is SSH host `gpu-box`. RTX 3060, 12,288 MiB, 1,040 already used. All three locks were free at 18:09 | Checked |
| CUDA 13.3 at `/usr/local/cuda/bin/nvcc`; `g++` present; no Node. Python env `.venv`. 7 GB RAM, 16 threads | Checked |
| Inputs in `~/uber-data/split-v1/` on PBS: `trips.parquet`, `network.npz` (6,387 nodes, 12,251 arcs), `cost.npy` (6,387² float32, 163 MB), `speed.npy`, `lines.json` | Checked |
| The cache holds Tue–Thu, Sat and Sun, 6 Jan–29 Feb 2024. No Monday or Friday | Checked |
| The C++ engine ran one evening in 0.42 s (1,000 cars), 1.05 s (6,000), 3.39 s (10,000) on the Mac | Prior log |
| At 4,000 cars, splitting two apps added 19.3 s of capped wait and lost 0.91 points of completion. A random cut added 14.1 s, but removed a different number of links | Prior result |
| Adding 10% cars by area was tested at 4,000 cars only. 71% of savings fell outside the area that got them, against 84% if proportional to requests | Prior result |

**Two consequences.**
- The CPU is already fast for one evening. The GPU earns its place only on batched work: many states, or many possible driver positions, at once. Report its speed with transfers included, even if it loses.
- 6–29 February has already been seen, and March is off limits. There is **no untouched test set**. Call these "prespecified tests on previously viewed dates", never "held-out confirmation".

## 3. Rules

- Data: assert `dayid <= 59`. No March, no April, no `artifacts/`, no old campaign results as inputs.
- Do not edit or rerun `split/`, `reports/split/` or any release. `split/campaign.py` is closed after 13:15; leave its guard alone. Copy `engine.cpp` into the new package and record both hashes.
- New code `src/manhattan_matching/thickness/`, tests `tests/thickness/`, results `reports/thickness/`, cache `~/uber-data/thickness-v1/` on PBS (<2 GB).
- All simulation runs on PBS. The Mac only edits files and opens the page. At most 6 CPU workers and 4 GB RAM.
- **CPU lock:** `flock -n ~/lab/cpu.lock`. **GPU lock:** take `~/gpu-box/gpu.lock`, then `~/lab/gpu.lock`, always in that order. Hold GPU locks for one chunk of 5 minutes or less, use 8 GB VRAM or less, and never stop someone else's job. If busy, continue on the CPU path.
- No commits, no child agents, no new dependencies.

## 4. The mathematics to build

For one dispatch moment: riders *R*, idle cars *C*, a link when the rule allows it, pickup ≤480 s and arrival is before 600 s of waiting. The solver maximizes matches, then minimizes pickup seconds.

**Hall certificate.** From an unmatched rider, follow any link to a car, then that car's match to another rider, and repeat. The riders reached, *S*, can be reached only by the cars found, *N(S)*, and |S| = |N(S)| + 1. That is the proof of shortage. Starting from every unmatched rider gives |S| − |N(S)| = all unmatched riders. The citywide set does not depend on which best matching was chosen; one rider's own set can, so call it "a certificate", not "the cause".

**Marginal value of a driver, exact for that moment.** Let *B* be the match bonus, *V* the best total of (B − pickup seconds), and *P(i) = V − V(without rider i)*. A new car at point *p* is worth

`gain(p) = max(0, max over riders i it can reach of [B − eta(p,i) − P(i)])`

A gain near *B* means one more match; a small gain means seconds saved. Obtain all *P(i)* from the solver's shortest paths, or by re-solving if that is not working by 18:50. Evaluate *gain* at every street piece on the GPU, for a car labeled Uber, Lyft and both.

**Report the certificate and the gain as current-moment facts.** Later effects come only from paired simulation.

**Why a rider was missed.** Classify each 10 s batch while they waited, in this order:
1. No idle car close enough by street.
2. Cars close enough, all removed by the rule.
3. Has links, but sits in a Hall shortage.
4. A better matching existed and the rule missed it (possible for nearest-first and separate dispatch).

**Trap:** near 600 s of waiting every rider loses all links, because arrival would be too late. The last batch would blame distance for everyone. Lead with the first batch after the request, and show the full timeline beside it.

## 5. Hypotheses, frozen before the runs

| # | Prediction | Would count against it |
|---|---|---|
| H1 | On identical states with **exactly equal** numbers of links removed, cutting by app loses more matches than cutting at random | Paired difference ≤0, or a 95% interval that includes 0 |
| H2 | The added Hall shortage per 100 riders is larger in the lowest third of zones by idle cars per waiting rider than in the highest third | Interval includes 0 or reverses |
| H3 | A new driver completes more trips than the city gains, because some trips would have been served anyway: city gain ÷ own trips < 1 | Interval includes 1 |
| H4 | Snapshot gain ranks zones like the two-hour simulated gain: Spearman ≥0.5 | Below 0.5. Then say plainly that the snapshot atlas does not forecast |

H1 is strict because the earlier random cut did not match link counts. The day is the unit: 12 Tue–Thu days from 6 to 29 February, 10,000 paired day resamples, all daily values published. H1–H4 are the main tests; everything else is descriptive. Use 9 January–1 February for debugging and choices.

## 6. Work by phase

### Phase 1 · Graph engine (compute)
1. Port link building to CUDA in **double precision**, compiled with `--fmad=false`, matching the CPU order of operations. Keep exact matching on the CPU, which is the reference. A GPU matcher is optional and comes last.
2. CPU code for the certificate, the reason classes and *P(i)*. GPU code for batched links and *gain(p)*.
3. Benchmark one state, 64 states and the full street-point atlas, both devices, median of 5.

### Phase 2 · Fragmentation (direction A)
- **Frozen states:** take pooled-arm states every 5 minutes, 17:00–19:00, at 4,000 and 6,000 starting cars. On each state apply: 1, 2, 3 and 4 equal apps (synthetic nested labels); recorded 75/25 shares; 0, 25, 50 and 100% of drivers on both apps; area borders; and a random cut with the app cut's exact link count (20 draws).
- Record matches, pickup seconds, isolated riders, Hall shortage, and its split into isolation and shared shortage.
- **Whole evenings:** 12 days × 2 fleets × {pooled, split, half on both apps, area borders}. These show feedback; the frozen states show mechanism. Never add one to the other.
- Diagram: riders on one side, cars on the other, *S* and *N(S)* highlighted, with the count written out.

### Phase 3 · Marginal driver atlas (direction B)
- **Snapshot atlas:** *gain(p)* on every street piece at 17:00, 17:30, 18:00, 18:30 and 19:00, averaged over the 12 days. Show chance of an extra match and seconds saved separately.
- **Simulated atlas:** add 10 cars to one zone at 17:00, for each of the 61 zones, 12 days, split rule, 4,000 cars: 732 runs. Divide by 10 and call it "average effect per car in a group of 10". Then 6,000 cars if time allows. For the 6 zones spanning the ranking, compare with 1-car runs, 20 placements each.
- Report own trips by the added cars, net city trips, wait change inside and outside the zone, and net change by app. **A map without uncertainty is not finished:** hatch zones whose interval includes 0.

### Scenarios · Directions C and D, only if G3 passes by 19:05
- **C, participation and price:** reuse simulated service at several fleets and at 80, 90 and 100% of demand. Assume driver entry responds to trips per car-hour and riders respond to wait and price. Show the resting point for a grid of assumed responses. Public data here do not identify those responses.
- **D, competition:** two apps, assumed driver switching toward the app with more trips, varying the share on both apps. Show when shares settle in the middle and when they tip.
- Each sits in a tab marked **Scenario**, with every assumed number visible and no welfare, profit or forecast claims. If skipped, list them as not done. Do not ship an empty tab.

## 7. The product

One offline file, `reports/thickness/index.html`, under 12 MB, opening on a chosen missed rider with the answer already visible.

1. **City map.** Real streets. One example evening (6 February, 4,000 cars, split rule), missed riders clickable, time slider.
2. **Why.** One sentence, then the rider's timeline, then the local graph. Links the rule removed are dashed. If over 40 nodes, trim and state how many are hidden; the certificate count always uses the full set.
3. **Change one rule.** Pooled apps; half on both; 600 s pickup limit; 30 s batches; +10 cars in this rider's zone. Everything else stays fixed.
4. **Watch it spread.** Baseline and changed worlds are identical until the rider's request time, then diverge. Color riders newly served, newly missed and served by a different car. Running totals show **gains and losses separately**, then net. Say whether the clicked rider was helped; often they may not be.
5. **Tabs:** Fragmentation, Driver atlas, Scenarios (if built), Methods and limits.

Rule changes at an arbitrary rider's request time cannot all be stored. Precompute **12 forks**, one per 10 minutes from 17:00, for each of the first four rules. A click uses the last fork at or before the request and says so. "+10 cars" uses the 17:00 zone run for this day. The rider must still be unserved in the baseline at the fork.

**Permanent label:** "Requests, zones and trip times are recorded. Exact positions, idle cars and dispatch are simulated. These riders did complete trips in real life; 'missed' means missed in this simulation. Riders who gave up are not in the data."

## 8. Pairing and invariants

- Rider order, positions, durations, speeds and starting cars are hashed and equal across arms.
- **Append added cars after the inbound cars.** The old `inputs(shock=...)` inserts them before, which renumbers cars and can change tie breaks.
- **Placebo:** an added car that never becomes available must reproduce the baseline event for event.
- **Fork test:** forking with no rule change must also reproduce the baseline event for event.
- Rule changes at a fork apply to all riders and cars from that second on. No information about later trips is used.
- Small added supply can reshuffle many matches. Never present one day's one-car result as the value of a driver.

## 9. Gates

| Gate | By | Pass | If missed |
|---|---|---|---|
| G0 Freeze | 18:22 | Config, hypotheses and input hashes written; copied engine reproduces three old event digests in `reports/split/parity.json` | Fix before anything else |
| G1 Core | 18:45 | Tests below pass; page shell runs on fixture data | Ship CPU path; GPU becomes "not verified" |
| G2 Mechanism | 19:00 | Phase 2 frozen states done for both fleets; first real rider clickable | Drop 6,000 cars, then the 3- and 4-app cuts |
| G3 Atlas | 19:12 | 732 runs done, placebo passes | Publish completed days, all zones, with day count |
| G4 Data freeze | 19:20 | No new runs. Files handed to UI with hashes | Leave out unfinished tabs |
| G5 Audit | 19:35 | Independent checks and browser checks pass | Remove the failing claim or feature |
| G6 Release | 19:45 | Report, page, manifest, reproduce steps, not-done list | Ship the last passing build |

**Independent tests.** The checker must not import the engine being checked.

| # | Test | Pass |
|---|---|---|
| K1 | GPU links against CPU on 200 real states, including one-way same-street cases | Identical link set and integer pickup times; zero differences |
| K2 | Matching against SciPy on 1,000 random small graphs and 50 real states | Same match count and total seconds |
| K3 | Hall certificate recomputed with Python sets from raw links | Every neighbor of *S* is in *N(S)*; \|S\| − \|N(S)\| equals unmatched riders, in every state |
| K4 | *gain(p)* against adding the car and re-solving, 500 random cases over all three labels | Exact integer equality |
| K5 | Zero links, one rider with no car, 2 riders sharing 1 car, contested car, ties | Hand-worked answers |
| K6 | Placebo and no-change fork | Identical event digest |
| K7 | Vehicle and rider ledger from logs | No car in two places; no rider served twice; newly served − newly missed = net |
| K8 | H1 link counts | Exactly equal in every state and draw |
| K9 | Page against tables: 20 riders, all rules | Every displayed count matches the data; works offline, by keyboard, at 390 px; no console errors |

## 10. Who does what

| Owner | Owns | First move |
|---|---|---|
| **Astra compute** | `thickness/` engine, runs on PBS, tests K1–K8 written alongside, `reports/thickness/data/` | Copy and compile the engine, match the three digests, write `fixture.json` by 18:25 |
| **Astra UI** | `thickness/ui/`, `index.html`, K9. Runs no simulations | Build against `fixture.json`; do not wait for real data |
| **Coordinator** | Freeze file, sources, independent K3/K4/K7 rechecks, statistics review, claims, release | Freeze Section 5 now; check sources; write the limits text |

Neither Astra edits the other's files. Compute may change the schema only by telling UI first.

**Data contract** (JSON, integer seconds after midnight, longitude/latitude to 5 decimals):
- `riders.json`: `id, t, zone, app, xy, dest_zone, served, car, dispatch, eta, first_reason, timeline[[t, reason, links]]`
- `graphs/`, bundled into the page: `rider, t, riders[], cars[], links[[r, c, eta, allowed]], match[[r, c]], S[], N[], full_S, full_N`
- `forks.json`: `rule, fork_t, changes[[rider, old_car, new_car, old_dispatch, new_dispatch, old_eta, new_eta]], totals`
- `fragmentation.csv`: `day, t, fleet, cut, m, draw, zone, riders, cars, links, removed, matches, seconds, isolated, shortage`
- `gain.csv`: `t, piece, label, p_match, seconds, days`
- `atlas.csv`: `day, fleet, zone, k, draw, own_trips, city_trips, wait_in, wait_out, uber, lyft`

If size threatens the 12 MB limit, keep every missed rider's reason and timeline, and full graphs for 300 riders spread across zones and reasons.

## 11. Claims

**Allowed:** "In this simulation, with these recorded requests and 4,000 synthetic starting cars, changing only X changed Y by Z [interval]."

**Not allowed:**
- "Uber or Lyft would…", "drivers should go to…", or any real driver's earnings.
- Calling a Hall set *the* cause of a miss, or a snapshot gain a forecast.
- Describing a completion loss as lost real riders. Everyone in the file was served.
- Treating fleet size as known. The earlier wait check could not identify it, so show 4,000 and 6,000 side by side, never averaged.
- Reading scenarios C or D as estimates.

**Sources for the coordinator to open before citing** (named from memory, not checked today): TLC trip records and driver-pay rules; Frechette, Lizzeri and Salz on NYC taxi frictions; Buchholz on spatial taxi search; Castillo, Knoepfle and Weyl on "wild goose chases"; Nikzad on thickness and competition in ride-sharing; Rosaia on NYC competing platforms (already in [SPLIT_SOURCES.md](SPLIT_SOURCES.md)); Dulmage–Mendelsohn decomposition. Use them for mechanisms and context. Do not tune to their numbers.

## 12. If time runs short

Protect, in order: a clickable rider with a verified certificate; one rule change spreading citywide; H1 and H2; the simulated driver atlas; the GPU atlas; 6,000 cars; scenarios. A smaller page whose every number checks out beats a full one that does not.

## 13. Prompt for both builders

```text
Execute docs/planning/THICKNESS_PROTOCOL.md for your role in Section 10. Hard stop 19:47:35 UTC.

Let someone click a rider our Manhattan simulation missed, see a provable reason, change one
rule, and watch who gains and who loses across the city. Measure what fragmentation costs on
identical states, and what one more driver adds, by place.

Start with the smallest working path: one real rider, one certificate, one rule. Then widen.
Write each check before the result it judges. The judges are SciPy, brute-force re-solving, a
set-based Hall check, the placebo car and the no-change fork, not your own opinion.

Do not touch split/, its reports, its releases, March or April. Respect the CPU and GPU locks.
If a gate fails, cut scope as its row says and record it. Do not change a hypothesis or a
threshold after seeing a result. Finish with what passed, what failed and what was not done.
```
