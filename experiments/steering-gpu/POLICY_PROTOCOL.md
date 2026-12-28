# Does acting on the forecast help riders?

28 December 2026, 00:58 box time. Written after the separate six-date calculation (0.304 seconds per request), before scoring any executed policy. Require the official pass, independent recomputation and repeat before any real policy run.

## Population and information

Use every eligible Friday in the six fit months, September 2023 through February 2024, once and with equal weight. Keep the first test's inputs, dates rule, seed, leave-one-Friday-out forecast, map 13456 refitted to Friday demand, 7,000 cars, streets, conditional replay, hidden trip ends, 64 common futures, four actions, feasibility, ordering, rounding, 600-second loss and 48-win decision rule. Reuse its exact matcher outside the policy. Replay from 16:00 through 21:30. No other month is enabled. This is development evidence, including six dates used in the model check.

## Executed orders

Compare Stay, the full feasible plan once at 17:00, and replanning at 17:00 through 18:50 every ten minutes. Use the exact state immediately before matching at each tick. Carry out accepted orders immediately, then recompute the state with all earlier orders and dispatch. An idle car may move again after arrival. A drive in progress contributes once at its known release, never to current idle supply. Rejected drivers remain available. A future's hidden passenger trip ends are still imputed, including those on the replanned path.

Primary acceptance is 100%. In the sensitivity run drivers accept each instruction independently with probability 0.5. Pair draws across policies by date, decision and original driver ID using default_rng([271224, date key, tick, 502]). Forecasts still assume compliance. Rejections affect the next observed state. This tests the same policy under lower compliance. Sum actual directed empty travel times for accepted orders, including time beyond 19:00. Report repositioning hours per evening, excluding routine pickup travel.

## Three checks

1. Forecast free cars at 19:00 on the unsteered path at 17:00, 18:00 and 18:40. Use linear 10th and 90th percentiles across 64 Stay futures per app and zone. Count exact idle cars after releases and before matching at 19:00. Include endpoints for coverage. Weight cells within each date by other-fit 19:00–21:00 request counts, then average dates. Require mean width at 18:40 at most 75% of 17:00 width and coverage between 70% and 90% inclusive at both endpoints. The comparison tests information accumulated by later forecasts. It cannot isolate the effect of learning trip ends alone.
2. For each path at 19:00, apply the same target rule to actual app totals with actual zone counts as the current layout term. Misplacement is half the summed absolute app-zone deviations divided by total idle. Require at least a 20% reduction in mean share against Stay. An app with no idle cars contributes zero. Count all-zero dates separately and omit pairs with an undefined share from this contrast. An empty comparison or zero baseline cannot pass.
3. For each baseline minus replanning, require at least 2 seconds saved per request over 17:00–21:00 and a strictly positive fifth percentile for savings. For each contrast require replanning service minus baseline over 17:00–19:00 at least −0.10 percentage points on average. Report the service lower bound too. Use 20,000 paired resamples of Monday-start calendar weeks with default_rng(271224), dates sorted and identical draws for all comparisons. One Friday per week. Report 2.5th and 97.5th percentiles too.

Require all three checks under full acceptance. Report the same outcomes under half acceptance as sensitivity only. No tuning or substitutions after seeing fit scores. Freeze code, rules, inputs and fit outputs regardless of outcome. Stop for review before any later-month Friday. March and April 2024 remain sealed.
