# Can the quick GPU model choose how many cars to send?

Written 27 December 2026, before any result. This is the "First GPU test" of `../fleet-gpu/STEERING.md` and nothing more. It is not the policy evaluation, and it cannot show that steering helps riders.

## The question

A driver could be sent toward the 19:00 layout now, or left to catch a fare. At each decision the policy tries four actions: send 0, 25, 50 or 100% of a suggested flow. It scores each one on 64 possible evenings with a fast greedy dispatcher on the GPU. **Does that choice cost riders more than one second per request compared with the best action under the exact matcher?**

- 6 dates × 12 decisions × 64 futures × 4 actions = 18,432 rollouts.
- Decisions every ten minutes from 17:00 through 18:50. The target moment is 19:00.
- Exact check: 18:00 only, the first eight futures of each date, all four actions, 192 replays.

**Stop rule.** For each date take the GPU's choice at 18:00 and the action with the lowest mean exact loss over the eight futures. The cost is the exact loss of the first minus the exact loss of the second. Average it within each date, then across the six dates with equal weight. Above 1.0 second per request: stop, and do not build the full policy on this model. At or below 1.0: the fast model may be used for the next stage. This does not mean the policy works.

## Inputs

- **Months.** Step 1 allows ten. This test opens only its six fit months, September 2023 to February 2024. The loader refuses the others. March and April 2024 are refused by name, first, in the builder and in every reader.
- **Trips.** `gates/build.py` filters, unchanged except the weekday (Friday) and the time window (requests from 12:00 to 22:00). They go into a separate folder, `~/uber-data/steering-v1`.
- **Dates.** The calendar rule of `build.study` with only the weekday changed. The six test dates are the first six eligible fit Fridays: 2023-09-01, 09-08, 09-15, 09-22, 09-29 and 10-06. No replacements. There are 23 fit Fridays.
- **Fleet.** 7,000 starting cars, replayed from 16:00. Dispatch, returns, kerbs and draws follow `city2.Evening`.
- **The world outside the policy** uses that evening's app share, that month's Friday speeds and return shares from all fit Fridays. As in step 1, this is a conditional replay.

## What the policy may see at time t

- Idle cars by app and place. Waiting riders by app, place and request time.
- For each busy car: its app, where it picked up and when the rider boards. Not when or where the trip ends.
- For each car already driving empty on our orders: its destination and arrival time.
- Requests and recorded drop-offs up to t.
- The other 22 fit Fridays in full.

It never sees a later request, an arriving car before it arrives, a destination, or a trip end.

## The forecast

1. Count requests and drop-offs in the last 30 minutes, by app and zone. Do the same at that clock time on each other fit Friday.
2. Weight each Friday by exp(−mean squared difference of square-root counts), then normalize.
3. Draw 64 Fridays with those weights. Each supplies its own later requests, arrivals from outside, destinations, durations and speeds.
4. Give every busy car and waiting rider a trip drawn from fit trips with the same pickup zone and hour. A busy car's trip must be longer than it has already lasted.
5. All four actions face the same 64 futures.

## The suggested flow

1. Run the 64 futures with nothing sent. Average the free cars at 19:00 by app and zone. A car in transit appears once, where it will arrive.
2. Scale the target to that total. The target rule is a parameter, fixed before the run: `winner` if step 1 passes, otherwise `greedy`.
3. A zone above target has a surplus, a zone below has a deficit. Only cars idle now in a surplus zone may go, and never more than the surplus.
4. A car may take a deficit place only if it arrives by 19:00 in at least 80% of futures.
5. Fill as many deficit places as possible, then minimize total directed drive time. Other cars stay.
6. An action sends its share of each app's flow, shortest drives first. The rest of the evening runs normal dispatch.

## Loss and choice

Loss is mean seconds from request to pickup over all requests from 17:00 to 21:00, 600 for a miss. Riders settled before t count the same in every action. The GPU chooses the lowest mean loss among actions that beat sending nothing in at least 48 of 64 futures. If none does, it sends nothing.

## Checks before any score is trusted

- GPU and plain scalar rollouts agree for every rider, car, pickup time and 19:00 count, on two dates, three decisions and all four actions.
- The fast exact engine matches the study engine byte for byte on three dates, with and without moves.
- Sending 0% equals the untouched engine for every rider.

## Readings chosen where the design left room

1. **States come from the unsteered evening.** The 12 decisions on a date are separate tests. Choices are recorded and not carried out. This tests the model's ranking without letting early choices change later questions. Carrying them out belongs to the policy evaluation.
2. **The test date is left out of its own forecast**: weights, futures, target, return shares, speeds. Other fit Fridays may be later in the calendar. The first six Fridays have almost no past, so this is a test within the fit months, not a live forecast.
3. **"Changing only the weekday" is taken literally.** The Thanksgiving gap in `build.study` covers Tuesday to Thursday, so Friday 24 November 2023 stays in the pool. It is not a test date.
4. **Destinations of current riders are hidden**, although a real app knows them. This is the strict reading of "hide trip ends".
5. **A future brings its own speeds**: that Friday's fit by area and hour, or the median of the other Fridays where it has under 100 trips. This gives "in 80% of futures" its meaning.
6. **Refitting for 19:00** means recounting demand (19:00 to 21:00) and the quarter-hour shortfall (19:00 to 19:15) on fit Fridays. If `winner` is used, its searched weights carry over from 17:00 and are not searched again. "Cars here now" becomes the projected count at 19:00.
7. **"Minimum total drive time, allowing cars to stay"** means filling the most places first. Otherwise the cheapest plan is to send nobody.
8. **Rounding.** Projected counts are rounded to whole cars by largest remainder, smaller zone first. Fractions of a flow round to the nearest car, halves up, for each app separately.
9. **Free at 19:00** means idle after releases due at 19:00 and before anyone is matched, as at the step 1 fork.
10. **Rollouts end at 21:10**, when the last scored request has been served or missed. Later ticks cannot change the loss.
11. **"Per request" in the stop rule** uses all requests from 17:00 to 21:00, the loss defined in the design. The same cost per request still open at 18:00 is larger and is reported beside it.
12. **The exact best action** is the lowest mean over the eight futures, without the 75% rule. Choosing the best of four on eight futures favors stopping.
13. **50% acceptance, confidence intervals at three times, and executed plans** are in the design but outside this test.

Any later change goes in `AMENDMENTS.md` with the time and what had been seen.
