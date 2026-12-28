# Moving drivers: rules written before the runs

Written 27 December 2026, before any run below. Everything uses recorded January and February 2024 requests with synthetic cars. March and April stay unopened. The sealed thickness study is not changed.

**Already known when this was written:** the February result for prediction 3 (city gain ÷ own trips 0.795, interval 0.557 to 1.030, at 4,000 cars), one placement per area and evening. A 12 × 5 gate check printed a handful of single February moves. No January supply change has been run.

## Common design
- The city runs to 17:00 under the split rule and is frozen. Every variant starts from that same instant. Riders asking from 17:00 to 19:00 are counted.
- 24 evenings: the 12 Tuesday to Thursday dates of 9 January to 1 February, and the 12 of 6 to 29 February.
- The evening is the unit. Intervals are 95% percentile intervals from 10,000 resamples of evenings, seed 271224.
- Main fleet 4,000. Results for 6,000 are reported beside it and never averaged in.
- Placements come from the thickness study's own random stream. Its draw 0 has been seen and is left out.

## Prediction 3, tested again
**Claim:** a new driver completes more trips than the city gains. **Measure:** all city gains ÷ all own trips, ten cars added to each of 61 areas, draws 1 to 10, 24 evenings (14,640 replays).
- Held if the interval is entirely below 1. Reversed if entirely above 1. Otherwise still unresolved, and reported as such.
- One look, with no extra draws after seeing it. January and February are also shown separately. The first result stays on the page beside the new one.

## Prediction 5: most of the harm from one extra car is reshuffling
Compare one added car with a **shuffle**: one existing car in the same area placed at another curb in that area, so supply is unchanged. 61 areas × 3 draws × 24 evenings each.
- Held if the shuffle's variance in city trips is at least half the added car's variance.

## Prediction 6: a move is worth the difference between two places
Ten cars are moved with no travel time. Regress the city change for each move on (gain from adding at the destination − loss from removing at the origin), both estimated from separate runs.
- Held if the slope's interval lies within 0.75 to 1.25.
- Each evening uses every origin with 8 destinations plus itself, rotated so all destinations are covered.

## Prediction 7: a good move pays for its drive
Same moves with real driving time at the recorded evening speed, during which the car carries nobody. January alone sets the value of each area and the cost per driving minute. The 100 best-scoring moves from January are then run on the 12 February evenings.
- Held if their mean city change has an interval entirely above 0.
- Who moves: the next ten drivers to come free in the origin area, drawn at random among those free together.

## Scenario, not a test: drivers who refuse long trips
A share of drivers (0, 25, 50, 75, 100%) refuses trips longer than 20 or 30 minutes, with 0 or 50% of drivers on both apps, from 16:00. Reported by trip length. The shares are assumed. Nothing public says what they are.

## Amendment 1, before any campaign output existed
Version one of this file had SHA-256 `ff6d5536…ea6a`. The first campaign was stopped with no finished task so that each replay also records the change in **passenger minutes**. Reason: in the 61 stored 6 February replays, ten added cars lowered the ride count in 12 areas and raised passenger minutes in all 61. Passenger minutes are exploratory here and carry no pass mark. No prediction above changed.

## Amendment 2, while the first campaign was running and before any output was read
At 6,000 cars, prediction 3 uses placement draws 1 to 5 instead of 1 to 10, to save time. The main test at 4,000 cars is unchanged. New York regulators score the apps on utilization, the share of driver time spent with a passenger. That motivates later work and changes nothing here.

## Amendment 3
Predictions 6 and 7, the 6,000-car run and the refusal scenario were stopped before producing any output and moved to GATES_PROTOCOL.md, which uses recorded flows across the edge of Manhattan. Prediction 3 had been read when this was written: held, 0.77 [0.62, 0.91]. Prediction 5 was still running.

## Outcome of prediction 5
Held. Moving one existing car to another kerb in its own area spreads the city's trips 0.79 as much as adding a car does, measured as variance [0.73, 0.87], over 4,392 replays each. One added car meant fewer trips in 30% of replays, one shuffled car in 37%. On average the added car was worth 2.9 trips and the shuffle 0.4. Judged by the frozen analysis on 27 December 2026.
