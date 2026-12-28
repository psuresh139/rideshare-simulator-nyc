# Three riders, one change in the dispatch rule

Open the replay and choose pooled access. These are simulated dispatch decisions on February 6, 2024 with 4,000 synthetic starting cars. The trip requests are drawn from completed TLC rides. A miss means the simulation failed to pick someone up within ten minutes. The numbers below identify records in this simulation only.

## 10291 · Financial District South to East Chelsea

The request arrives at 17:00:58. Two seconds later only car 4055 qualifies for this rider. The same car is also the only option for 9957, a rider who was waiting before scoring began. It can reach 9957 in 108 seconds or 10291 in 362 seconds. With the same match count, the shorter pickup wins. Rider 10291 eventually times out.

Now let both apps share cars from 17:00. The replay assigns 10291 a different car, 4689, at 17:01:30. Add the 113-second pickup to the 32 seconds waiting for dispatch. The rider gets picked up after **145 seconds**. The rule changed 58 seconds before this request, so the available cars could already differ.

## 10703 · Financial District North

Two physically reachable cars are 259 and 329 seconds away. Both fall on the other side of the app boundary. Pooling from 17:00 still leaves this rider unserved. Removing a restriction does not reserve either car for this rider.

## 10781 · Battery Park City to Lincoln Square West

The first batch offers only one physically reachable car, 4244, at 385 seconds. The app rule excludes it. After pooling, the rider gets car 5023 instead, 71 seconds after the request, with another 73 seconds to pickup.

## What happened elsewhere?

With a single change at 17:00 and split dispatch during warm-up, the following outcomes use all 28,102 scored requests on this date. The request time plus 600 seconds remains the strict pickup deadline in every row. Positive wait changes mean slower service. Unserved requests count as 600 seconds.

| Rule from 17:00 | Newly served | Newly missed | Net rides | Mean wait change |
|---|---:|---:|---:|---:|
| Pool both apps | 1,385 | 1,167 | +218 | −20.72 s |
| Share half the drivers under joint dispatch | 1,118 | 942 | +176 | −13.29 s |
| Dispatch every 30 seconds | 787 | 807 | −20 | +0.64 s |
| Raise the pickup limit from 480 to 600 seconds | 782 | 643 | +139 | +13.79 s |

The last row is a useful tradeoff. Relaxing the pickup limit increased completion while lengthening average capped wait on this date. A single evening cannot establish whether the effect holds on other dates. [Zone totals](common-fork.csv)

## A different question for the clickable replay

For each missed rider, change the rule at the last ten-minute mark at or before their request. Pooling helped 293 of 564 riders initially blocked by app membership, 668 of 2,158 initially in a shared shortage, and 138 of 439 initially without a reachable car. The first obstacle is informative but insufficient to predict the result.

These groups combine twelve different intervention times. Their counts **cannot be summed to estimate the benefit of a single citywide policy**. Use the common start above for that comparison. [All four rule changes by first obstacle](rescues.csv)
