## First test on six Fridays

The following decisions were scored separately from unsteered states. They did not carry over into the next decision.

![Cost of the chosen action by Friday and the six-date mean](../cost.svg)

### What the model chose

Each cell lists percentages of the suggested flow in date order, September 1, 8, 15, 22, 29 and October 6, 2023. The second column minimizes predicted mean wait. The last column requires a move to beat Stay on at least 48 of 64 futures and chooses the lowest mean among qualifying moves.

| Time | GPU minimum | With the 75% rule |
|---|---|---|
|17:00|100 25 100 100 100 100|100 0 100 100 100 100|
|17:10|100 0 100 100 100 100|100 0 100 100 100 100|
|17:20|100 100 100 100 100 100|100 0 100 100 100 100|
|17:30|100 50 100 100 100 100|100 0 0 100 50 100|
|17:40|100 50 100 100 100 100|100 0 0 100 100 100|
|17:50|100 50 100 100 100 100|100 0 0 0 0 0|
|18:00|100 50 0 25 100 100|100 0 0 0 0 0|
|18:10|100 100 0 25 100 100|100 50 0 0 100 0|
|18:20|100 100 0 0 100 100|100 50 0 0 100 0|
|18:30|100 100 0 0 100 0|100 50 0 0 100 0|
|18:40|100 100 0 0 100 25|100 100 0 0 100 0|
|18:50|100 100 0 0 100 0|100 100 0 0 100 0|

At 18:00, sending 25%, 50% or 100% beat Stay on **30, 30 and 27 of 48** exact futures respectively. On the eight-future mean, those actions beat Stay on **3, 4 and 3 of six** dates. Across all 72 decisions the GPU predicted lower mean wait than Stay 55, 53 and 54 times. Only 25, 37 and 36 cleared the confidence threshold.

## Evidence and limits

The exact matcher replayed all four actions on the first eight common futures per date. Each date carries equal weight. The loss includes all requests from 17:00 to 21:00, with misses charged 600 seconds. Forecasts use the other 22 fit Fridays, including later dates. Supply is simulated. The 7,000 cars are the January fit. On 94 other evenings median recorded pickup time was 277 seconds against 242 simulated.

All 24 GPU traces matched scalar dispatch. The four original files matched after batch preparation moved outside the GPU lock. The independent calculation uses integer wait totals and rational arithmetic. The official and independent mean costs agree within 0.000000000001 seconds. The rule chose Stay 32 times, half the plan four times and the full plan 36 times. At 18:00 it selected the exact best action on two dates. Staying every time would have cost 1.337 seconds per request against the exact best. All arrays in all 12 September 15 files matched upon rerunning 3,072 rollouts. Total GPU time through this check was 6.285 minutes, including the stopped attempt. See the [independent calculation](first/audit.json) and [exact results](first/exact.csv).


