# Exploratory 17:00 queue diagnostic

The primary H3 cohort remains requests made from 17:00 inclusive to 19:00 exclusive. This diagnostic asks how adding requests already waiting at 17:00 changes the accounting for the same interventions. It does not change H3, simulate another arm or measure behavior outside the model.

For each day and fleet, start from the split log just before the 17:00 dispatch. Include riders with request second strictly between 60,600 and 61,200 who had no dispatch before 61,200. Riders dispatched exactly at 17:00 are eligible. The queue is identical across all zone interventions because the ten appended cars only enter at 17:00. Check that identity directly against each replay. A completion means a request assigned with a feasible pickup, regardless of when the trip ends.

In `backlog.csv`, one row is a date, fleet and placement zone. Day 36 is February 6, 2024. All columns are counts for a group of ten, without division. The event digest is SHA-256 over the full six-column changed log. No raw logs are saved here.

- `own_trips` and `city_trips` reproduce the frozen two-hour own and net totals. Net means changed service count minus baseline.
- `backlog_size` and `backlog_baseline_served` repeat across zones within a date and fleet. Count them once per date and fleet when describing the underlying queue.
- `backlog_own` counts those earlier requests served by the ten added cars. `backlog_net` counts the increase in city matches on those requests. `backlog_gained` and `backlog_lost` are the separate service transitions. `backlog_switched` counts riders served in both worlds by different cars.
- `combined_own` and `combined_net` sum the respective disjoint cohorts. This expansion only addresses the initial queue. It does not account for later requests beyond the 19:00 scoring boundary.

## Reproduce on PBS

From the project root with the frozen thickness inputs, split baseline logs, private compiled libraries and Python environment in place, run

```bash
bash scripts/thickness_boundary/run.sh
python3 scripts/thickness_boundary/check.py
```

The launcher takes the nonblocking CPU lock, disables bytecode writes and uses five single-threaded workers. Each worker handles alternating sorted zones within a day and fleet. Only compact intermediate CSVs go in the boundary output's parts directory. The default run regenerates all of them. The merge action can collect complete date and fleet panels from a previously interrupted job. The standalone checker requires full coverage.

For each replay the runner checks the paired input and baseline digests, added-car digest, full changed event digest, vehicle chronology, eligibility, pre-fork equality and the frozen scored totals. The latter include net, own, each app, inside and outside wait sums, gains, losses, switches and car reuses. The checker independently verifies every output key and event digest, queue invariance, bounds and accounting identities against the frozen atlas.
