# Manhattan dispatch explorer

Open the offline page directly in a current browser. It needs JavaScript and native gzip decompression. All four views work without a server. References open companion files when the report directory is available.

From the repository root, after the data and summary exports are complete, run

```sh
nice -n 15 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python src/manhattan_matching/thickness/ui/build.py
nice -n 15 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python tests/thickness/ui/check_histories.py
nice -n 15 node --v8-pool-size=1 tests/thickness/ui/k9.mjs
```

The builder uses pyproj, the existing street geometry at `~/uber-data/split-v1/lines.json` (EPSG 2263) and the TLC polygons at `~/uber-data/external/zones-v1/manhattan.geojson`. No trip cache or simulation is opened. It reads the rider, graph, fork and evening exports from [data](../../../../reports/thickness/data), the observed summary, and completed inference and market-share files alongside the page. Rebuild after changing any of these inputs. Each available dynamic fleet needs matching `atlas-inference.json` and `zone-effects-<fleet>.csv` entries. Refresh `gain-inference.json` when adding an atlas fleet.

K9 uses Node and the local Chrome executable via a debugging pipe, with the browser offline. Set `CHROME` to override the macOS default path. Optional `K9_CAPTURE` is a filename prefix for screenshots. Both scripts accept `--fixture` for development only. A fixture build replaces the output and carries a schematic warning. Rebuild from the real data before delivery.

The build links to `behavior.html` and the offline report reader `read.html` when present. Rebuild after adding those companion files. K9 checks the rendered companion links and requires the full set for a study build. Use `--receipt` with K9 to refresh `tests/thickness/ui/verification.json` after a successful check.

Open `index.html#rider=10291&rule=pooled` to preselect a case. Rule keys are `pooled`, `half`, `cap600`, `batch30` and `plus10`. Missing or unknown values fall back to the opening rider and pooled rule respectively. Playback starts only on request.

## Reading the selections

- The numbered examples are illustrative. Every missed request can be selected by time or by location. Graph IDs can include people still waiting from warm-up. Select a node to see its pickup links. The local map uses straight connectors between synthetic positions, not routes.
- Counts always refer to the full certificate. By default the diagram shows up to six nodes on each side. Expand to inspect up to 40 stored nodes. Dashed links show physically feasible cars the app rule excluded.
- Each fork stores one outcome code per scored request, with dispatch and pickup detail for newly served riders. The slider accumulates final outcomes by request time. Requests already waiting at the fork can contribute to the first frame. Timing-only changes are excluded from the different-car count.
- **Follow the car** pauses the replay. For each newly served rider at their selectable fork, the builder uses NumPy to apply the saved event patch to the baseline ledger. It stores the assigned car’s sequence in both worlds, including warm-up and tail requests. Inspection starts at the new dispatch. Check “Include trips” to see earlier assignments. A car can enter from outside the study or leave permanently. A simulated return takes an extra hour. The two histories do not attribute other riders’ outcomes to the selected request.
- The independent history check rereads `baseline.npz`, `events.npz` and `added.npz` for every selectable rescue. It verifies car identity, complete sequences, opposite-run assignments, pickup and destination zones, dispatch and pickup times, continuity and next availability. Run it only against the real build.
- Zone effects use the coordinator’s day intervals. Street values count the dates with an extra match out of 12. Seconds saved count as zero on dates that add a match. The two displays answer different questions. H3 and H4 were prespecified at 4,000 cars. Their 6,000-car comparisons are exploratory.
