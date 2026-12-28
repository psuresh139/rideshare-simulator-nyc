# Why a car across town might help a rider it cannot reach

Consider a synthetic example. The rule serves as many people as possible and then minimizes the sum of pickup times.

| Rider | Car A | Car B | Extra car C |
|---|---:|---:|---:|
| 1 | 180 s | — | — |
| 2 | 60 s | 90 s | — |
| 3 | — | 60 s | 120 s |

Initially only A and B are available. They serve riders 2 and 3 in a combined 120 seconds. Rider 1 can see car A but goes unserved. All three riders together have only two neighbors. The shortage proves one miss is unavoidable. A different choice of whom to serve could still help rider 1.

**Now add C.** It cannot reach rider 1. But C takes 3, B moves to 2, and A takes 1. The sum is 390 seconds. One new ride becomes possible at the cost of 270 additional pickup seconds across the system. A map that only highlights where an extra car can reach rider 1 would miss this opportunity.

## How to check a simulated shortage

Start at an unmatched rider. Visit all eligible cars and follow each car's assignment back to its rider. Repeat until nothing new appears. An idle unassigned car at the end would prove a larger matching was available. Otherwise, every reached car is paired to another reached rider. With one unmatched starting rider the reached set has one more rider than car. With all unmatched riders as starting points, the gap is the total number left out.

A new car increases the current match count exactly when it reaches at least one rider in the full search from all unmatched riders. An immediate gain says nothing definite about how many more trips will finish over two hours. Later assignments can move available cars, replace an existing trip or create a different shortage.

## Why the integer score works

Give each match a bonus B greater than all feasible pickup seconds combined and subtract its pickup seconds. Let V be the maximum score and V(−i) the maximum after removing rider i. Either a new car is unused or it takes a single rider i. In the latter case the remaining optimum is exactly V(−i). So the gain is the largest of zero and B minus the new pickup time minus [V − V(−i)] over eligible riders.

Fix B across all comparisons. Keep the change in match count separate from time saved. If total pickup time rises when adding a ride, the number of seconds saved is negative. A change in who rides can also change average pickup times.

## Research context

- [Ghili and Kumar](https://arxiv.org/abs/2108.05954) motivate the [observed NYC flow comparison](NYC.md). Recorded trips and graph-based options address different questions.
- [Guo and colleagues](https://bpb-us-e1.wpmucdn.com/sites.mit.edu/dist/8/1640/files/2024/02/guo_multihoming.pdf) study frictions in switching and working across apps. Giving a simulated car two labels describes a rule. It does not measure adoption.
- [Rosaia](https://onlinelibrary.wiley.com/doi/10.3982/ECTA21773) studies strategic pricing and interoperability in New York. Pooling a fixed set of requests cannot estimate merger welfare or a fare response.
