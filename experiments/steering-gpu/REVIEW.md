# Independent review of the re-planning test

28 December 2026. Covers the frozen fit run (freeze `c22a4b6f…`), the one-time test code (approval hash `ccae4fb6…`) and the simple rival. No later-month trip data was opened.

## Verdict

**Fix the report first, then it is safe to run once.** I found no leak, scoring error or double-counted car, and no change to the fit numbers is needed. The one blocker is that the later report leaves out the paired comparison between GPU re-planning and the simple rival. All the changes are listed below, because each one changes the approval hash.

**The finding itself has changed.** On the fit Fridays, moving idle cars often is what helps riders. The simulated futures do not add rider time. They cut empty driving.

## Changes needed before release, in order of effect

1. **Required: add the paired rival comparison.** `code/judge.py:88-94` reports only the rival's averages and its count of wins. The patch adds the rival minus GPU re-planning in seconds per request, rider-hours, empty hours and early service. It uses the same 20,000 week draws as `policy_summary.py:15`, and puts both policies' empty hours side by side.
2. **Required: say in advance how to read it.** Replace the last bullet's text about the rival in `POLICY_JUDGE_PROTOCOL.md` ("Add the full-acceptance A1 rival…") with:
   > Add the full-acceptance A1 rival using all 23 fit speed tables. Report rival minus GPU re-planning, paired by Friday, in seconds per request, rider-hours, empty hours and early service, with the same 20,000 week draws. Futures help riders only if the fifth percentile in seconds is above zero. The rival is better for riders only if the 95th percentile is below zero. Otherwise the comparison is unresolved. Report empty hours for both beside it. This does not affect the pass decision.
3. **Recommended: stop between the two sets.** `code/judge.sh:4` goes straight from May-June to September-October. If May-June exposed a data fault, the judgment set would already be used. The patch makes the script take one set at a time.
4. **Recommended: refuse `STEER_` settings.** The hash covers the compiled libraries in `code/`, but `engines.py:11`, `gpu.py:176`, `store.py:20` and `judge_build.py:13` can be pointed elsewhere by environment variables. The normal scripts set none of them.
5. **Minor: include `env.sh` in the hash** (`judge_guard.py:13`). It chooses the Python environment and the working folder.

The code patch is at the end. I ran it in a separate copy on the box. The judge and summary tests passed (2 of 2), and on the 23 fit Fridays the new block gave the same numbers as my separate calculation. The protocol text still has to be edited by hand, so the final hash must be computed afterwards.

## 1. Information leaks: none found

- The policy reads the evening only through `policy.py:39-62`. For a busy car it gets the app, pickup zone and boarding time. Destination and release time stay inside.
- Recent counts stop before time t (`data.py:45-52`). Waiting riders are passed without destination, trip length or speed (`policy.py:62`).
- Target counts, return shares, speeds, weights and past trips all leave out the evening being played (`data.py:149-176`). The target uses other Fridays' demand (`policy_run.py:105`).
- A car driving on our own order shows its true arrival time (`policy_run.py:70`). The protocol allows this.

**Hindsight the protocol allows**
- The outside world uses the evening's own app mix (`data.py:117`), the month's Friday speeds including that evening (`data.py:146`), and return shares from all fit Fridays. These are the same for every policy.
- On fit dates, the forecast also uses Fridays later in the calendar. This could favor re-planning over the single plan, because it uses the forecast 12 times. It cannot be the main cause of the gain: the simple rival uses no simulated futures and gains more. On the later Fridays this advantage disappears.
- Map 13456 was chosen on Tuesday-Thursday evenings of May-June 2024 and judged on those of September-October 2024 (`../fleet-gpu/PROTOCOL.md:13-19`). The later Fridays are unopened, but the map is not new to those months. All the moving policies share it.

## 2. Fairness: sound

- Stay, the single plan, re-planning and the rival are all scored by the same function on the same evening (`policy_run.py:74-94`).
- An ordered car leaves the idle list, becomes busy and returns only on arrival (`exact.cpp:21-35`). The engine aborts if a car that is not idle is ordered.
- Drive time is the directed street time at the actual speed, rounded up (`exact.cpp:26`). Drives that end after 19:00 are counted in full (`policy_run.py:93`).
- A forecast containing the same car twice raises an error (`policy.py:107-110`).

## 3. The single plan is a weak rival

It is one batch of about 320 cars, against 1,752 moves for re-planning. It is not hurt by lacking the 48-of-64 rule: on the three dates where that rule would have chosen Stay at 17:00, it still gained 0.05 s on average. Sending it later does not rescue it. On the six test Fridays, one full plan sent at 18:20 or 18:40 saved about 3.2 s against Stay, 17:00 saved 2.1 s, and re-planning saved 11.1 s. Those later plans were built from the unsteered evening.

A fair rule without futures must also re-plan every ten minutes, use the same target, distances and 80% arrival rule, and pay for its drives. A1 does this.

**A1 has no leak and pays in the same way.** It uses only current idle cars, other Fridays' counts and their speeds (`rivals.py:22-46`), then the same scoring function. I reran it on two dates. Both matched the saved files, and my own simulator gave the same waits and drive seconds.

A1 is wasteful by design. It ignores cars already on the way (`rivals.py:26-28`), so it can fill the same gap twice. Counting those cars at their destinations cut empty hours from 769 to 639 on 15 December and from 1,006 to 826 on 19 January, and saved riders 0.5 to 0.6 s more. That is two dates only, tried after seeing results. Test it on fit Fridays before relying on it, and do not add it to the one-time test.

## 4. The summary matches the protocol

Signs, units, equal weight per Friday, week draws, percentiles, service guard, width and coverage are all as written (`policy_summary.py:15-56`). Two limits:

- **Coverage passes only as an average.** At 18:40 it is 83.8% overall, but only 6 of 23 dates fall between 70% and 90%. Four are below and 13 above. Do not call the ranges reliable for a single evening.
- **Eight or nine weeks is few** for this kind of interval, which tends to be too narrow at that size.

## 5. Second calculation

**Replays.** I rebuilt the original engine with the order hook and replayed the saved orders. Every wait total matched exactly:

| Date | Stay | Re-planning | Re-planning, half accept |
|---|---|---|---|
| 2024-01-19 | 16,072,451 | 13,943,859 | 13,958,039 |
| 2023-12-15 | 20,373,612 | 20,456,096 | 20,395,509 |
| 2023-10-27 | 20,190,182 | 19,076,994 | 19,075,896 |

I also wrote a separate simulator that shares only the assignment routine. For Stay and full acceptance on the first two dates, every rider's car, dispatch time and pickup time was identical, and so were the drive seconds. It stops with an error if a driving car is matched or moved. None was.

**All 23 Fridays**, with 71,868 requests an evening on average. Brackets are 95% intervals.

| Comparison | Seconds per request | Rider-hours per evening | Extra empty car-hours |
|---|---|---|---|
| Re-planning against Stay | 12.43 (8.58 to 16.44) | 238 | 324 |
| Re-planning against one plan | 8.83 (5.64 to 12.22) | 168 | 233 |
| Rival against Stay | 15.83 (11.02 to 20.59) | 300 | 774 |
| Rival against re-planning | 3.39 (1.78 to 5.10) | 61 | 450 |

Re-planning saves about 0.74 rider-hours per empty car-hour. The rival's extra driving saves about 0.14. The rival beats re-planning for riders on 17 of 23 Fridays.

## 6. Memory, asserts and stale files: clean for this run

- Arrays passed to C are held in named variables until the call returns (`engines.py:35-47`, `gpu.py:122-158`).
- No needed work sits inside an assert, and `store.py:14` refuses to run without them.
- All 51 frozen files match. The compiled libraries are newer than their sources, and my fresh build gave the same results. The fit freeze does not list the libraries, but the later approval hash does.
- The six fit trip files match their recorded hashes. The code trusts those records and does not hash the files again.

## One-time test guard

I tested the guard function without reading trip data.

- March and April 2024 are refused with and without a GO file, including odd spellings (`judge_guard.py:44-46`).
- The other later months are refused without GO.
- With a GO file in a scratch folder, May and June open. September and October are still refused until a complete May-June report with matching per-date files exists (`judge_guard.py:34-54`). Both the extract builder and the reader check this.
- Later Fridays do not reach the forecast, target, weights or the rival's speeds. The history must be exactly the 23 fit Fridays, all earlier than the date played (`judge.py:49-54`).
- No GO file exists on the box, and the approval hash I computed is the one supplied.

## Most likely honest explanation

In Stay, idle drivers never move. They wait wherever the last trip ended. Any sensible rule that keeps moving them toward demand shortens pickups. On 19 January the average pickup drive fell 27 s for riders served both ways, while waiting before dispatch barely changed. The gain began by 17:30, well before 19:00. Across dates it grows with empty driving (correlation 0.84). Two December Fridays (8 and 15) got about 1 s worse.

Earlier one-off moves failed because they paid for one large trip on an old picture of the city. Frequent small moves use fresh positions. Real drivers already reposition themselves, so the gain over real life is probably smaller than the gain over Stay.

## Code patch

```diff
--- code/judge.py
+++ code/judge.py
@@ -2,6 +2,7 @@
 import datetime as dt
 import fcntl
 import json
+import os
 from pathlib import Path
 import statistics
 import sys
@@ -19,7 +20,7 @@
 import study as st
 from policy import Target
 from policy_summary import summarise
-from rules import CALENDAR, END, HI, INVENTED, START
+from rules import CALENDAR, END, HI, INVENTED, SEED, START
 from store import OUT, digest, save_json, sha
 
 
@@ -91,6 +92,16 @@
                  hours=simple(lambda v:v["seconds"]/3600),wins=sum(x["paths"]["simple"]["wait"]<x["paths"]["replan100"]["wait"] for x in rows))
     gaps = [x["paths"]["simple"]["misplaced"] for x in rows if x["paths"]["simple"]["misplaced"] is not None]
     extra.update(misplaced=statistics.mean(gaps) if gaps else None,zero_idle=len(rows)-len(gaps))
+    draw = np.random.default_rng(SEED).integers(len(rows),size=(20000,len(rows)))
+    def paired(metric):          # simple rival minus GPU replanning, one Friday per week, the same draws as summarise
+        x = np.array([metric(r["paths"]["simple"])-metric(r["paths"]["replan100"]) for r in rows],float)
+        low,one,top,high = np.percentile(x[draw].mean(1),[2.5,5,95,97.5])
+        return dict(mean=float(x.mean()),lower=float(one),upper=float(top),interval=[float(low),float(high)],dates=x.tolist())
+    if any(x["paths"]["simple"][k]!=x["paths"]["replan100"][k] for x in rows for k in ("requests","early")):
+        raise ValueError("rider counts differ")
+    extra["minus_replan100"] = dict(seconds=paired(lambda v:v["wait"]/v["requests"]),rider_hours=paired(lambda v:v["wait"]/3600),
+                                    empty_hours=paired(lambda v:v["seconds"]/3600),service_pp=paired(lambda v:100*v["served"]/v["early"]))
+    extra["empty_hours"] = dict(simple=extra["hours"],replan100=summary["means"]["replan100"]["hours"])
     result = dict(part=part,code=code,run=run,files=files,summary=summary,simple=extra)
     out = base/"report.json"
     if out.exists() and json.loads(out.read_text())!=result:
@@ -102,6 +113,8 @@
 def main(part,job):
     if part not in gate.MONTHS or job not in (*gate.MONTHS[part],*gate.dates(part),"report"):
         raise PermissionError("unknown stage")
+    if any(k.startswith("STEER_") for k in os.environ):
+        raise PermissionError("no STEER_ overrides in the real run")
     code = gate.allow(gate.MONTHS[part][0])
     lock = open(Path.home()/"lab/cpu.lock","a")
     fcntl.flock(lock,fcntl.LOCK_EX)
--- code/judge.sh
+++ code/judge.sh
@@ -1,7 +1,7 @@
 #!/usr/bin/env bash
 set -eu
 . ~/lab/steering-gpu/code/env.sh
-for part in first judgment; do
+for part in "${1:?first or judgment}"; do
     stages=$(PYTHONPATH="$S" python -c "import judge_guard as g; print(*g.MONTHS['$part'],*g.dates('$part'),'report')")
     for job in $stages; do
         python "$S/judge.py" "$part" "$job"
--- code/judge_guard.py
+++ code/judge_guard.py
@@ -11,7 +11,7 @@
 ROOT = HOME/"judge"
 MONTHS = {"first":("2024-05","2024-06"),"judgment":("2024-09","2024-10")}
 FILES = sorted(set(SCIENCE)|{"policy_run.py","policy_summary.py","rivals.py","judge.py","judge_guard.py","judge_build.py",
-                            "judge.sh","store.py","states.so","rollout_cpu.so","exactfast.so","rollout.so"})
+                            "judge.sh","env.sh","store.py","states.so","rollout_cpu.so","exactfast.so","rollout.so"})
 
 
 def days(m):
```
