# Where did the missing matches go?

Exploratory analysis of the existing atlas, added after the main comparison. No new demand draws or policy choices. Reproduce with `python3 scripts/split_shortfall.py` from the project root. [Cell counts](shortfall.csv) cover 61 zones, six periods, two batch lengths, three idle stocks and two alternatives to pooling.

For each local market, let R count requests, Z count requests with no eligible driver, M count the maximum number served when the zone has exclusive access to its reachable drivers, and E count those served in the citywide match. Then

**R − E = Z + (R − Z − M) + (M − E).**

The middle term counts the shortage among riders who have at least one option. For example, if two riders each have access only to the same driver, neither is isolated, but one must wait. The last term measures how many local matches disappear when other zones compete. Summing local maxima can count one car in several zones. Only the embedded matches form a feasible citywide allocation.

Subtract the pooled terms from the alternative terms on the same draw. Positive values mean more unmet requests. A signed term can fall when riders move from one kind of shortage to another. The accounting cannot identify individual transitions or causal mechanisms.

## Worked example

At 18:00–19:00 Tuesday through Thursday with 1,000 idle cars and 60-second batches, the 200 sampled windows contained 50,195 rider appearances across all zones. Splitting access left 38 fewer embedded matches. Of that difference, 30 came from additional isolation, five from the local shortage among connected riders and three from the change in competition across zones. With half the drivers accessible to both apps under joint dispatch, the corresponding terms were +7, −1 and 0, for six fewer matches.

These totals count appearances in windows sampled with replacement. A rider can appear more than once. The local shortage change is negative in seven of 4,392 comparisons. The atlas uses fresh synthetic idle stocks, so this calculation cannot explain the full evening simulation where longer pickups affect later availability. Arm 1 means split and arm 2 means half shared with joint dispatch. Divide by riders within a cell only when the count is positive.
