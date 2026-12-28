# Additional experiment · synthetic market shares

Planned 18:23 UTC, independent of the four primary tests. Does balanced app market share produce the largest instantaneous matching loss? Does access to both apps offset asymmetric adoption? Use the same pooled state in each comparison. Randomize app membership using stable independent 0–99 ranks per date, entity and replicate. Use a separate rank for shared access, so increases in access keep every earlier link.

For each of the 576 states, compare 19 common rider and driver shares (5% through 95%), 11 shared-driver probabilities (0% to 100%) and 20 replicate label assignments. This gives 2,407,680 graph evaluations, including repeated pooled controls. Count maximum matches, isolated riders and the remaining shortage. If time permits, add driver share offsets of ±10 and ±20 points wherever interior, holding the rider mix fixed. This grid measures sensitivity to participation assumptions, not an equilibrium response.

Verify nested sharing never hurts cardinality, every all-shared cell matches the pooled baseline, and randomly chosen graph solutions match SciPy. These are synthetic recuts of pooled states. Waiting riders can occur in several snapshots. Count appearances, not unique people. Identical simulation days and repeated label draws do not provide millions of independent days. No new outcomes enter H1–H4.

## Replaying the RTX grid

Use the provisioned Ubuntu WSL host. The input under `~/lab/thermal/manhattan-matching-research/reports/thickness/data/` must contain the same compressed states and fragmentation metadata. Stage the three program files in a fresh folder under `~/lab/`. The wrapper takes both GPU locks in order and compiles for the RTX 3060. Keep these exact chunk boundaries because each chunk seeds its validation sample separately.

```bash
set -eu
timeout -k 3 285 bash launch.sh --stop 24
timeout -k 3 285 bash launch.sh --start 24
for offset in -20 -10 10 20
do
    timeout -k 3 285 bash launch.sh --offset "$offset"
done
```

Exit 75 means a lock was busy. Preserve the existing lock holder. Use a working copy of the study for analysis. From its root, place the twelve output files in `reports/thickness/sweep/`, then run `python3 scripts/thickness_sweep/results.py`. That command checks the saved hashes, grids, monotonicity, pooled controls and 576-state coverage before emitting the daily and aggregate tables. Use the packaged states for byte-for-byte input checks. Independently regenerated gzip files can have different headers.

The CUDA kernel solves cardinality only. The state graph already fixes the physical links. One block of comparisons uses the same rider, driver and sharing ranks for all policy cells within a replicate. Each case counts isolated riders and total matches. The difference in contested misses can be negative when riders previously competing for a car become isolated. Timings in the six JSON records exclude machine setup and job scheduling. Their summed GPU times include transfers. The claim is a scale and feasibility measurement on this machine.
