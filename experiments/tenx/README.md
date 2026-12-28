# Faster replays, same bytes

An experiment, not used by any study yet. `base.cpp` is the current replay engine. `fast.cpp` and `memo.cpp` give the same output faster. **`memo.cpp` is the one to use.**

**Where the time went.** 88 to 95% was scoring riders against idle cars. With 10,000 cars each rider was scored against 3,669 cars and about 134 were usable. Matching took 4%.

**What changed**
1. Idle cars are kept in a packed list and tested eight at a time. The original formula still decides every pair that passes.
2. Corners are grouped into neighbourhoods of 64, each with its shortest possible drive. Neighbourhoods out of reach are skipped.
3. With m riders waiting, a rider needs only their m nearest cars, because the others can hold at most m − 1. Cars tied at the cutoff stay, so ties settle as before.
4. The matcher reuses its working memory.

5. `memo.cpp` only: each evening is replayed 100 to 300 times with ten cars changed. On average 1% of idle cars stand somewhere the unchanged evening had none, so pickup times found once are reused and only the differences are scored.

**Seconds per replay,** one core, versions timed in turn on 15 real jobs (14 May 2024), box busy with 14 workers

| Starting cars | base | fast | memo | gain |
|---|---|---|---|---|
| 10,000 | 4.11 | 0.52 | 0.31 | 13x |
| 7,000 | 2.71 | 0.46 | 0.35 | 8x |

**The RTX 3060 would not help.** Scoring by brute force it does 3.3 billion pairs a second (`gpu.cu`), about 26 replays a second at 10,000 cars before any matching. Fourteen CPU workers running `memo` should do about 40 complete replays a second.

**To use it,** from the gates folder: `python experiments/tenx/run2fast.py OUTDIR 14 add 10000`. Same jobs and columns as `run2.py`, written to a separate folder.

**Tried and dropped:** scanning the nearest neighbourhoods first. No gain beyond noise.

**Checks.** `compare.py <date> <fleet>` runs 5 dispatch rules and 6 kinds of replay through the original and a new engine and compares every byte. Both new engines passed on 10 evenings, 1,000 to 14,000 cars. `plans.py` passed on 5 evenings, 92 jobs each from the real queue, comparing `memo` with `fast`. `bench.py` times versions in turn. The travel tables from `near.py` add 326 MB on disk, shared between workers.

Working copy on the box: `experiments/tenx`. Needs AVX2, so it runs on the Linux box and not on an Apple chip.
