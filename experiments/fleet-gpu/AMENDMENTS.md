# Changes to the plan

## 1. 27 December 2026, 21:05 box time, before any layout was scored
Hypotheses, pass marks, evenings and baselines are unchanged. `plan.sha256` holds the original files.

1. **The GPU has to earn the search.** Job 01 also measures the exact CPU engine: layouts per second on one core, times 14. If the ranking gate passes and the GPU is at least twice that rate, job 02 runs on the GPU as written. If the ranking gate passes but the GPU is slower than that, or if the ranking gate fails, job 02 may run on the CPU with the exact engine, after the live study ends: same candidates, same rounds and same 12 dates, with W set by the same formula from the CPU rate. The H1 result is reported as it fell. The GPU transfer check in job 03 is then dropped, because the shortlist was already scored exactly. The rule that the shortlist must beat the controls stays.
2. **Same greedy answer, less work.** A rider with no eligible car at one tick can only be served later by a car freed since, because pickup times are fixed and the age limit only tightens. So waiting riders are checked against newly released cars only. The traces must still match the plain scalar greedy exactly.
3. **Starting early.** Job 01 need not wait for the live CPU study. Until that study ends, use one CPU thread at nice 19 and at most 1.5 GB of memory. The pilot's exact scores are about ten core-minutes. Job 02 on the GPU may also run alongside it. Do not take cpu.lock until the study releases it.
4. **Exact engine.** Any engine may be the judge if its output is byte-identical to `moves.cpp` with the same hook, checked on at least three evenings used here.

## 2. 27 December 2026, 21:10 box time, by the builder, before any layout was scored
Readings of the plan where it left room. Hypotheses, pass marks, evenings and baselines are unchanged.

1. **GPU shape.** One block of 32 threads per layout and app instead of 128. Riders look through neighbourhoods of 64 corners nearest first and stop when no closer car is possible. Each run is cut into slices of ticks because Windows stops a long kernel. The answer must still match the plain scalar greedy rider for rider.
2. **Return shares.** The fit-only return shares use the 66 fit evenings' counts in flows.json. That file also holds later months' counts. The code reads only their calendars.
3. **Requests and drop-offs in the fitted maps** are the records gates/build.py keeps, special-request trips included, as in city2.Evening. A drop-off counts by request time plus recorded wait plus recorded ride.
4. **Engine for judging.** A private copy of tenx/fast.cpp with the same one-shot hook as the private copy of moves.cpp. It is used only if every byte matches on at least three evenings.
5. **The hook runs only when a layout moves a car.** Stay is the untouched engine.

## 3. 27 December 2026, 21:16 box time, a timing fault, before the exact pilot scores existed
The first timed GPU pilot reported a negative rate for its second half, because the box's wall clock stepped back during the run. All timing now uses a clock that only moves forward. The GPU pilot is run again for its timing. Its scores must equal the first run's, layout for layout. The first two GPU sessions were timed with the faulty clock, so 0.25 minutes are added to the job 01 total to be safe.

## 4. 27 December 2026, 21:25 box time, during the search, before any selection or judgment evening was opened
**Rehearsal.** The code for jobs 03 and 04 is first run end to end in a separate folder (`out-dry`) on a few fit evenings standing in for the later ones. It checks the plumbing only. Nothing it prints is used to choose a map, a threshold or a test.

## 5. 27 December 2026, 23:00 box time, after an interruption and a code review, before any selection result was seen
Hypotheses, pass marks, evenings and baselines are unchanged.

**The interruption.** The box went to sleep at 21:41 and woke at 22:58. The exact selection had just been started. Its log is empty and it left no result file, so no selection result has been seen by anyone. No judgment file has been opened.

**The review** (REVIEW.md) found five faults in the code. All are fixed before selection.

1. **Result files prove what they are.** They are written under a temporary name and then renamed. Each holds its date, fleet, candidate IDs or runs, and one hash covering the code, trip files, speed files, travel tables, fit and shortlist. A selection file that fails the check is set aside and made again. A judgment file that fails stops the run, because judgment is not repeated without a decision.
2. **The freeze is final.** freeze.py checks the map file's hash again, refuses to replace an existing freeze and fails loudly if the transfer check fails. judge.py and verdict.py must be given the frozen file's hash by hand. Workers receive the frozen map from the parent and do not read it again.
3. **A GPU memory fault.** Two small arrays could be freed before the GPU code copied them. One is the coarse copy of each car's position, used to skip cars that are too far away. A damaged entry could hide a car. Both now stay alive through the call, and every other pointer in the project now keeps its array alive too.
4. **No work inside assert statements,** and the code refuses to start if Python has assertions switched off.
5. **Breakdowns by app, zone and quarter hour** average each evening's gain first and then the evenings, as the headline does. This changes no hypothesis.

**What fault 3 means for the finished search.** It passed exact trace checks on two evenings only, so it is not taken on trust. With the fixed code the pilot's GPU scores and the whole search are run again into a separate folder, inside the job caps and counted in the GPU total. Every score is compared with the first run in whole seconds, along with riders served, cars moved, layouts and the shortlist.

- **All equal:** the original search outputs are kept, and the report says so.
- **Any difference:** the report says how many and on which evenings. The corrected outputs are used, the first ones are kept in out/first-run, H1 is judged again from the corrected pilot scores, and any selection file made from the old shortlist is discarded. If H1 then fails, the study stops.
- **First output unreadable:** treated as different.

**GPU count.** One ledger now covers every GPU session, the first rehearsal and this repeat included.

## 6. 27 December 2026, 23:35 box time, outcome of the repeated GPU work, before any selection result was seen
Hypotheses, pass marks, evenings and baselines are unchanged. The rule written in entry 5 was followed.

**Pilot.** 1,027 scores compared, 0 different. H1 therefore stands as first judged and was not judged again: rank correlation 0.979, overlap 79 of 102, benefit 12.95 s.

**Search.** 113,128 of 196,608 scores differ. 38,188 of those are the same layout with another score. The rest follow from them: the later rounds started from other parents, so 6,245 layouts are new. The shortlist changed. The corrected search is adopted and the first one is kept in out/first-run. No selection file from the old shortlist existed.

**The three checks asked for before trusting it** (out/proof.json):

1. **Round 0 only.** 8 of 12 evenings are identical in all 4,096 layouts. Four are not: 2023-10-31 (3,491 layouts), 2023-12-05 (4,096), 2024-01-09 (4,067) and 2024-02-29 (4,096). The largest change is 73,850 s in an evening's total, or 1.90 s per request, on 2024-01-09.
2. **Scalar rule.** On 2023-12-05, six layouts whose scores differ match the fixed GPU run rider for rider (57,232 riders each). The first run's score was the wrong one in all six. A wider check of 19 layouts over all 12 evenings agrees on the evening totals (out/search_audit.csv).
3. **Repeat.** Round 0 was scored a second time with the fixed code: 49,152 scores, 0 different.

**Was the freed array the cause?** Yes. Three more checks, not asked for:

- **The first run's wrong numbers can be rebuilt.** 21 of its 48 uploads show damage. When a block of memory is freed, the allocator writes four addresses into its first 32 bytes. Read as distances, these can hide cars 0 and 2 of the list. Hiding one or both on purpose in the fixed code returns the first run's own score and riders served for all 4,096 layouts in all 21 uploads.
- **Freed memory filled with a huge number.** The old expression then gets every tested score wrong on all 12 evenings. The fixed code gets none wrong.
- **Old expression in an ordinary run.** 32 uploads gave no wrong score, although the same 32 bytes were often overwritten. The likely reason is that the addresses, which change from one process to the next, happened to read as short distances. So a clean run of the old code proved nothing.

The rebuild script failed in its clean-up after its last result was printed. Its rows in proof.json were read back from out/rebuild.log. The clean-up is fixed.

**GPU minutes so far:** job 01 0.86, job 02 29.63, first rehearsal 0.14, total 30.6.

## 7. 27 December 2026, 23:35 box time, before selection
The main queue logged ALL DONE. Use a measured first worker, at most four, allowing for shared tables and the parent within 4.5 GiB and reserving 1.5 GiB for the box. Run parity checks serially. Require the completed corrected search and its matching saved files. A mismatch stops the run instead of triggering another search. Count the first rehearsal against job 03. Resume only from deployed matching code, under the CPU lock, and stop before judgment. Bind the frozen shortlist and maps again at judgment. Include requests in the final nine seconds before 17:00 in the separate pre-fork queue figures even though they enter dispatch at the fork. No change to any scored cohort, policy, dates or gate.
