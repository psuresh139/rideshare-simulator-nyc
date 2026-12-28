# Reproduce the Manhattan thickness study

Open index.html in a current browser with JavaScript and native gzip decompression. It works offline. Keep the adjacent files together for the companion pages. The schematic fixture under data is for development only. The displayed data come from the simulated study.

## One command for the saved analyses

From the release root run `nice -n 15 bash scripts/thickness_verify.sh` with Python 3.11+, NumPy, SciPy, pandas and Python-Markdown installed. This reads the manifest if present, copies only study files to a fresh temporary directory, runs the saved-output checks and regenerates the statistical tables and companion views there. It leaves the verification copy at the printed path for inspection. The comparison is byte-exact, so library versions that format numbers or Markdown differently may show differences. It does not run the simulator, rebuild the street map or launch a browser.

## Check a copy of the release

Run commands from the unpacked root. Keep the original release intact. Use a separate working copy for commands that generate files. Python checks rely on assertions. Leave optimization off.

```sh
shasum -a 256 -c SHA256SUMS
shasum -a 256 -c docs/planning/THICKNESS_FREEZE.sha256
shasum -a 256 -c docs/planning/THICKNESS_RESULTS.sha256
shasum -a 256 -c reports/thickness/data/compute.sha256
shasum -a 256 -c reports/thickness/data/data.sha256
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python3 scripts/thickness_oracle.py
python3 scripts/check_thickness_graphs.py
python3 scripts/check_thickness_replay.py
python3 scripts/check_thickness_shocks.py
python3 scripts/check_thickness_embedded.py
python3 scripts/verify_bridge_pairs.py
python3 tests/thickness/ui/check_histories.py
```

The first three Python checks use the standard library. The other numerical checks use NumPy and SciPy. The browser test requires Node and a local Chrome installation. Use [the UI guide](../../src/manhattan_matching/thickness/ui/README.md) for the exact command. No raw TLC archive or CUDA installation is needed to inspect the delivered results.

## Rebuild the analyses from saved outputs

Use Python 3.11+ with NumPy, SciPy and pandas. Versions on the computation host are recorded in [environment.json](data/environment.json). Small floating point, formatting and compression differences across environments can change file hashes. Compare event digests, case counts, integer quantities and numerical values.

```sh
python3 scripts/thickness_results.py
python3 scripts/thickness_bands.py
python3 scripts/thickness_evenings.py
python3 scripts/thickness_ranks.py
python3 scripts/thickness_sensitivity.py
python3 scripts/thickness_boundary/check.py
python3 scripts/thickness_backlog.py
python3 scripts/thickness_single.py
python3 scripts/thickness_single_page.py
python3 scripts/thickness_rescues.py
python3 scripts/thickness_bridge.py
python3 scripts/bridge_example.py
python3 scripts/verify_bridge_pairs.py
python3 scripts/thickness_ties.py
python3 scripts/thickness_priority.py
python3 scripts/thickness_sweep/results.py
python3 scripts/thickness_degrees/results.py
python3 scripts/summarize_thickness.py
```

The bridge page illustrates a particular enumerated example. Its numbers are checked against bridge-example.json. The exports use day zero for January 1, 2024 and seconds after local midnight. Street piece and car identifiers refer to rows in a particular simulated world. They are not public person identifiers. A positive wait delta means longer waiting. Use k=10 for the main atlas. The separate k=1 draws come from six selected zones at 4,000 only.

## Full generation on the provisioned host

The package omits the original trip and street caches. The [freeze](../../docs/planning/THICKNESS_FREEZE.md) specifies SHA-256 for five required files under `~/uber-data/split-v1/`. The UI and observed map additionally require `~/uber-data/external/zones-v1/manhattan.geojson`. Keep these caches read-only. The [original data notes](../../docs/planning/SPLIT_SOURCES.md) describe the public sources. This package starts from those processed inputs. It does not fetch raw trip archives.

1. Follow [the computation guide](../../src/manhattan_matching/thickness/REPRODUCE.md) on the provisioned Ubuntu WSL host. Use a fresh output working copy. The included split engine source and parity JSON are read-only reference material for the admission check. Never run the earlier campaign. The copied engine, compiled libraries, derived state caches and simulation logs are separate.
2. With the route cache available, run `python3 scripts/check_thickness_baseline.py` to reconstruct the physical links for first-batch witnesses. The saved-output audit in `tests/thickness/test_exports.py` also uses the road cache.
3. Run `python3 scripts/observed_thickness.py`, `python3 scripts/summarize_thickness.py` and `python3 scripts/build_observed.py` for the descriptive flow comparison. This requires DuckDB, Shapely and pyproj.
4. Follow [the market share sweep](../../scripts/thickness_sweep/README.md) for the six RTX chunks. To regenerate the secondary one-sided degree controls, use `timeout -k 3 285 bash scripts/thickness_degrees/launch.sh` in a clean working copy with the same saved states. It uses both GPU locks. Exit 75 means a reservation is busy. Run the two results scripts above on the accompanying input and output files.
5. Rebuild the summaries and offline explorer last. [The methods](MECHANISM.md) and [audit log](../../docs/planning/THICKNESS_AUDITS.md) explain how to distinguish primary tests, sensitivity checks and selected examples.

## Secondary scenarios

Run these from the release root to rebuild both tabs without calling the simulation engine.

```sh
python3 scripts/thickness_scenarios/feedback.py
python3 scripts/thickness_scenarios/check.py
python3 scripts/thickness_scenarios/omit_date.py
python3 scripts/thickness_scenarios/build.py
python3 scripts/check_thickness_pages.py /tmp/thickness-page-check
```

The last step writes temporary pages with embedded interaction checks. Open those test pages in a browser. Check the console for 1,290 scenario cases, 1,440 one-car cases, four permission settings, six research sections, 1,008 recorded counts and 61 zone clicks. The files under reports contain no embedded test actions.

The [response equations](../../scripts/thickness_scenarios/README.md) use the 12 saved daily CSVs. The original PBS launcher and trace audit launcher have a historical 19:20 UTC stop. They intentionally refuse late production jobs. For a separate authorized reproduction on the provisioned host, use a clean working copy, the compiled engine and caches from the main generation, a fresh CPU reservation and these commands. Set REPLAY_END to the Unix time of the new reservation's end. Only one worker pool should run at once. The two scripts write to the thickness cache. Copy the resulting behavior/day*.csv into reports/thickness/behavior and traces.csv into reports/thickness in the working copy.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 ARROW_NUM_THREADS=1
export PYTHONPATH=src/manhattan_matching/thickness:tests/thickness
export BEHAVIOR_END="${REPLAY_END:?set a fresh cutoff}" STOP="$REPLAY_END"
exec 9>>"$HOME/lab/cpu.lock"
flock -n 9 || exit 75
for script in scripts/thickness_scenarios/markets.py scripts/thickness_trace.py
do
    left=$((REPLAY_END-$(date +%s)))
    ((left>30)) || exit 1
    timeout -k 3 "$((left-5))" nice -n 15 ".venv/bin/python" -B "$script"
done
```

## Offline reading and first-dispatch checks

Run `python3 scripts/check_thickness_trace.py` for the 364 first-dispatch traces. Its inputs are the intervention summary and the saved trace audit. It checks cohort coverage, the paired event digests, outcome counts, pre-window requests and the exact displayed Midtown North example. The one-car page numbers draws from 1 to 20, while the CSV numbers them from 0 to 19.

The formatted notes are generated by `python3 scripts/thickness_reader.py` using Python-Markdown with the built-in tables and fenced-code extensions. Print the selected section from a browser. The release also includes the Markdown files. Historical split protocol documents may refer to the parent project. They are included as background only.

Run `python3 scripts/package_thickness.py --check` in the project root to check references in the new study, the decision and compute hashes, the 12 MB limit and the browser verification receipt. Without the check flag the script writes a new hashed directory and verified zip in `~/uber-data/releases/`. It refuses to overwrite a prior release.
