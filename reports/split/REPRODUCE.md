# Reproduce the evidence

The [frozen protocol](../../docs/planning/SPLIT_PROTOCOL.md) references two earlier planning documents, `PLAN.md` and `PLAN_OPUS.md`. Neither ships in this release. Those two links will not resolve in the package. The protocol remains unchanged to preserve its checksum.

## Rebuild from the delivered tables, including after cutoff

Run from the project root in a working copy. The chart command reads `reports/split/atlas-0.csv` through `atlas-5.csv`, `extra.csv`, `spill-matrix.csv`, `docs/geography/zones-v1.csv` and the [frozen settings](../../src/manhattan_matching/split/freeze.json). It writes the atlas tables and four statistical PNGs. Missing extra or spill inputs silently omit those charts. This needs NumPy, pandas and Matplotlib, without raw trips or network access.

```sh
python3 src/manhattan_matching/split/figures.py
```

Open map.html directly. The standalone page embeds all geometry and displayed data. Map PNG and [flow PNG](flows.png) are captured offline. To repeat the browser checks in the staged environment, run `python3 src/manhattan_matching/split/validate_map.py`. This uses the installed Chrome on macOS or Windows Chrome under PBS WSL. The map defaults to Midtown Center at 18:00. The first 54 checks also open the car–rider matrix and compare highlighted assignment counts. Another 12 exercise inbound/outbound navigation across six periods.

## Verify without the simulator

```sh
S=src/manhattan_matching/split
shasum -a 256 -c reports/split/freeze.sha256
python3 scripts/audit_split_pairs.py
python3 "$S/verification.py"
python3 scripts/split_shortfall.py
python3 "$S/final_checks.py"
node --single-threaded tests/split/route_geometry.cjs
```

The first audit checks all five completed named tables for coverage and pairing. The second independently reconstructs 10,000 day resamples per contrast. The shortfall calculation writes exploratory files. The final checks require the combined tables and rendered images. The Node check compares the embedded viewer with its template.

On PBS, `bash "$S/confirm.sh" audit` acquires the CPU lock and rebuilds derived tables and charts from the joined runs, both subgroup files, six atlas files, spill tables and saved [idle replay](idle-replay.csv). It runs inference, interval verification, summary, figures **before** diagnostics (which reads `atlas-summary.csv`). It does not call the simulator. To restore the saved replay from log files see below. The staging harness exercises this sequence in a temporary directory. Run it under the outer PBS lock with `flock -n ~/lab/cpu.lock python3 tests/split/check_reproduction.py`. It compiles a temporary Linux library and substitutes only the parity simulation and pytest calls. Check results

## Original campaign order, for provenance

**No new campaigns from 2026-12-27 13:15 UTC.** The assertion in campaign.py checks UTC at each call to `simulate`, including parity during `gate`. A completed shard may skip this call. The guard is not a global launcher lock. Keep assertions enabled. Direct engine tests, atlas draws and benchmarks do not all use that guard. Do not use them for post-cutoff verification. Use the table-only path above.

The historical build required a fresh working copy, a separate empty cache, writable `reports/split` and `~/uber-data/split-v1` directories, and the preserved freeze checksums and protocol. Do not mix previously generated rows with a fresh build. NumPy 1.26.4, pandas 2.2.3 and PyArrow 19.0.0 produced the initial Mac arrays. PBS WSL used NumPy 2.4.6, pandas 3.1.2 and PyArrow 27.0.0. Run files from the project root so sibling imports and relative paths resolve.

* Input boundary and data sources are in [SPLIT_SOURCES](../../docs/planning/SPLIT_SOURCES.md). `account.py` explicitly allowlists the two in-window raw pickup files and four staged request extracts. See [the raw comparison and service waterfall](account.json). Build the filtered cache with `.venv/bin/python src/manhattan_matching/split/account.py`. All caches reside outside the checkout in `~/uber-data/split-v1/`.
* Run `roads.py`, `calibrate.py` and `overview.py` in order with SciPy, Shapely, GeoPandas, pyproj and Matplotlib. Inputs include the TLC zone ZIP in `data/raw/geography/f6/`, the street snapshot in `~/uber-data/external/split-cscl/manhattan.json` and the original [curb order](../../src/manhattan_matching/split/curb_order.json). Run `atlas.py` with no arguments for 200 draws per period, then `flow.py` for OD, then `map.py` with GeoPandas for a first build. The PBS `map` stage instead uses `--reuse-geography`, requiring an existing map, six cached example JSON files, network arrays, street lines, fitted speeds and atlas tables. The Chrome validator also regenerates both PNGs. Its Linux paths are specific to this Windows/WSL installation.
* Compile **before development**. On macOS use `sh "$S/build.sh"`. Linux uses `g++ -std=c++17 -O3 -Wall -Wextra -ffp-contract=off -shared -fPIC "$S/engine.cpp" -o "$HOME/uber-data/split-v1/engine.so"`. Do not copy a Mac binary to Linux. The Linux parity stage rebuilds it and runs pytest, including simulations, after the development handoff.
* The original run used `campaign.py dev`, then `campaign.py devpart 0` and `campaign.py devpart 1`. Join each pair with `campaign.py join seeds` and `campaign.py join sensitivity-dev`. The stages record one row per scenario and resume by day, fleet, arm, scenario, seed and shock. A completed join must be checked before dependent stages.
* On PBS use `~/lab/thermal/manhattan-matching-research` under Ubuntu-24.04 and activate `.venv/bin/activate`. Stage development.csv, fleets.json, both pairs of seed and sensitivity-development shards, both joined tables, the freeze files, source, tests, scripts, zone lookup and cached trips, network, speed and route arrays. The launcher acquires `~/lab/cpu.lock`. The corrected fresh order starts with `gate` for the two development audits, three reference simulations and tests. Only then come `headline` and `secondary`. Check `python3 scripts/audit_split_pairs.py headline secondary` after both joins. The original gate was also run retrospectively when these tables already existed. See [parity](parity.json) and test log.
* Continue with `support`, `hours`, `sharing`, `sensitivity`, `sticky`, `policies` and `spill`. The complete layout uses `bash "$S/confirm.sh" STAGE` for each named stage. Do not run independent launchers concurrently. The full five-table audit belongs at the end.
* Before `audit`, restore or generate `idle-replay.csv`. The saved-ledger check is `python3 "$S/check.py" ~/uber-data/split-v1/log-*.npz` with network.npz and cost.npy. The engine-free `python3 "$S/replay.py"` reads six day-36 pooled/split traces at 500, 4,000 and 7,000 initial cars and re-solves 204 dispatches with SciPy. Both use existing logs and remain available after cutoff. Run the table-only audit above after the replay is present.

## Reading the tables

Day zero is January 1. Times are local seconds. Arms 0–4 are pooled, split, half-shared joint, half-shared separate and exact shadow-count random cut. Arm 5 blocks cross-area pickups, 6 opens access after 60 s, 7 assigns nearest each second, 8 uses expected occupied time and 9 applies a fixed deletion threshold. Scenario and campaign columns distinguish repeated arm numbers. Shock −2 means baseline, −1 means all eight additions, 0–7 index the ordered areas in [calibration.json](calibration.json). In spill-area.csv, `origin` names the supply intervention and `destination` is the affected rider's **pickup area**, not the passenger drop-off. In [spill-intervals.csv](spill-intervals.csv), `metric` identifies wait or completion and `statistic` names the estimated effect.

In [runs.csv](runs.csv), `n`, `served`, `completion`, `wait`, `median` and `empty` are scoring-window quantities. Completion is per 100 recorded requests, wait is the capped all-request mean in seconds, median is served-only seconds, and empty is mean driving minutes per completed pickup excluding boarding. `ledger_*`, `physical`, `removed`, `shadow` and `conflicts` include warm-up and tail. The latter four count repeated batch appearances. Position and service timing choices are hashed per run. The compiled engine uses the full batch, then serves matched riders until all trips drain. Ledger closure counts eventual returns, including after the final match. Intervals represent variation across the sampled days, not uncertainty over assumptions or robustness to other months.

## Provenance limits

The frozen digests predate simulation outcomes. Each run recorded its realized input and event hashes at execution. The 09:50 PBS inventory is retrospective for the original five arms. The optional forecast argument and fixed-threshold control were added after the primary runs. No contemporaneous hash of the initial compiled binary was retained. Rechecking event hashes for the three reference cases on both builds narrows this gap without certifying every execution. The original arm code uses no forecast. The coordinator's audit log records independent checks and review timing. The checkout contains uncommitted work and cannot be reconstructed from its base commit alone.

The original retrospective inventory remains byte-identical to the first delivery. The updated inventory includes the corrected stage order, unique spill interval headers, guide and harness. The optional forecast and fixed-cut build reproduced 12 headline input and event hashes at 4,000 on six dates when rerunning pooled and split for policy comparison. This does not establish historical binary identity.

## Offline neighborhood spillovers

The companion reads no external files when opened. To regenerate it from the original map's zone shapes and the two existing spill CSVs, run `python3 src/manhattan_matching/split/spill_view.py` from the project root. On PBS WSL, run `flock -n ~/lab/cpu.lock python3 src/manhattan_matching/split/check_spill_view.py` with the existing Windows Chrome and Pillow setup. Browser checks cover both outcomes, all quarter-hours and all source and pickup-area combinations. [Screenshot](spillovers.png) · Inventory before the companion
