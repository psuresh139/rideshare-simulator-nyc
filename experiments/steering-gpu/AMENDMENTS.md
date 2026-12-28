# Changes to the plan

## 1. 28 December 2026, 00:06 box time: rollouts stopped and restarted
The question, dates, actions, loss, checks and stop rule are unchanged.

- **Why:** the first two pairs of decisions held the card 1.17 minutes. All 36 pairs would have passed the 15-minute cap. Free memory also fell to 1.2 GB, below the 1.5 GB floor. The cause was joining the futures' arrays on the CPU while holding the card, with three copies in memory.
- **Change:** `gpu.py` and `study.py` now join the arrays before taking the card, and move them instead of copying. `rollout.cu`, `rollout.cpp`, the exact engines and the policy are the same.
- **Effect:** the code hash changed, so every stage from `states` on was made again. The four finished files (1 September, 17:00 to 17:30) are kept in `out/first-attempt` and must equal the new ones, integer for integer.
- **Seen at the time:** no rollout loss and no exact result at 18:00. A memory test had printed exact losses for one future of 1 September at 17:00.

## 2. 28 December 2026, 00:11 box time: no cap on card minutes
The question, dates, actions, loss, checks and stop rule are unchanged.

- **Why:** the main thread passed on that the user does not need the 15-minute cap.
- **Change:** `gpu.py` no longer stops at 15 minutes. Every minute is still counted in `gpu_minutes.json`, and the card still stops above 83 °C.
- **Not yet on the box:** a job was running there on the entry 1 code, which still has the cap. `gpu.py` is in the code hash, so using the new file means making `states`, `check` and `trace` again.
- **Seen at the time:** what entry 1 lists, and nothing more. The new `check` had not started. 1.32 card minutes were used.

## 3. 28 December 2026, 00:14 box time — deployment
The earlier job was still waiting to begin its check. I ended that waiting process, copied the uncapped file to the box and queued a fresh run from states. Only the earlier four files and the memory probe described above existed. I chose one decision per batch to reduce peak memory. The four files from the two-decision batches remain a check on that change. Both gates must pass again before scoring.
