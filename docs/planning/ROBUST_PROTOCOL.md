# How fragile is the headline?

Written 28 December 2026, before any of these runs. The headline is **rides lost per evening when drivers are split between two apps**: 286 [259, 314] at 7,000 starting cars, 84 [67, 103] at 10,000. It rests on choices of ours that no record settles. This changes them one at a time, on the same 118 evenings.

| Changed | Study value | Tried |
|---|---|---|
| Random draws: kerbs, first cars, app of each first car, returns | one draw | five draws at each of 5,000 to 10,000 cars |
| How long a rider waits before giving up | 10 min | 5, 15 |
| Longest pickup offered | 8 min | 6, 10 |
| How often cars are matched | 10 s | 5, 30 |
| Where the first cars wait | where recent trips ended | where recent requests began; the same number in every area |

- **Measure:** rides under one pool minus rides under two apps, per evening, on the 94 evenings outside January and February 2024. Intervals: 10,000 resamples of evenings, seed 271224.
- **Prediction R1:** the interval is above zero in every row, at both 7,000 and 10,000 cars. Held only if all are.
- **Also reported, whatever it shows:** the lowest and highest value at 7,000 cars, and simulated against recorded pickup times on the 94 evenings. The 7,000 figure was chosen on January alone, so this is its first test on other months.
- **Gate:** with nothing changed, the fast engine and the rebuilt engine must return every number the main study saved, for seven evenings at two fleet sizes. In the final step the first draw must do so for all 118 evenings. Otherwise nothing is reported.
- March and April 2024 stay unopened.

**Known when the runs were queued.** From results already saved: on the 94 evenings the recorded pickup median is 277 seconds and the 90th percentile 559. At 7,000 cars the simulator gives 242 and 442. So 7,000 fits January and is probably too many for the other months. The best-fitting size on the 94 evenings will be the multiple of 1,000 whose simulated median is nearest, and the website will say so.

## Fix, 28 December 2026, 00:25, before any run had produced a number
The gate stopped while building the changed engine. Two corrections to `robust.py`:
- It expected `end+610` in six places. There are five, and all five are changed.
- **It missed a constant.** The matcher charges 481 for leaving a rider unmatched, one second more than the longest pickup of 480. With a reach of 600 that charge would be too small, and the matcher could leave a rider out to save driving. The charge is now the reach plus one. At the study value it is still 481.

An extra check covers this: a separate Python referee (`tests/test_dispatch.py` in the public folder) checks the changed engines for the largest possible match at sampled moments. Nothing else changed.

## Addition, 28 December 2026, 00:35, before the draws were run
`robust.py` can now repeat the limits and starting places at the fitted size (GATES_PROTOCOL.md, amendment 3) and report the range there. The gate had passed: with nothing changed, both engines returned all 31 saved columns for seven evenings, two sizes and three rules. The code that runs and judges the original rows is unchanged.

## What the draws showed, and a change of plan, 28 December 2026, 01:00
Written after the draws at 5,000 to 10,000 cars and before the limits, starting places or any smaller size.

| Starting cars | Rides lost to the split, five draws | Median pickup, simulated (recorded 277) | Riders with no car |
|---|---|---|---|
| 5,000 | 234 | 277 | 19.0% |
| 6,000 | 301 | 264 | 11.7% |
| 7,000 | 290 | 242 | 6.1% |
| 8,000 | 225 | 211 | 2.8% |
| 9,000 | 150 | 177 | 1.2% |
| 10,000 | 84 | 146 | 0.6% |

- **By the rule, 5,000 fits best.** It should not be read as the true size. Everyone in the records got a trip, yet at 5,000 cars the simulator leaves a fifth of them without one. Because no pickup may exceed 8 minutes, the simulated median barely moves below 7,000 cars. Pickup time alone cannot settle the size.
- **The website will therefore lead with the range over all sizes, not with one size.** Amendment 3 of GATES_PROTOCOL.md said it would lead with the fitted size. This is a departure from it, made after seeing the numbers. The fitted value is inside the range and is shown.
- **The loss peaks near 6,000 cars and falls on both sides.** This was not predicted. The fit landed on the smallest size tried, so 2,000, 3,000 and 4,000 cars are added, five draws each, to see both sides of the peak. That part is exploratory.
- The repeat of every study at 5,000 cars goes ahead as written. The page shows 5,000, 7,000 and 10,000 side by side.

## Results, 28 December 2026
**R1 held.** One pool completes more rides than two apps in every row, with the interval above zero: 9 fleet sizes, and 24 rows with one assumption changed. The first draw returned every number of the main study for all 118 evenings at 7,000, 9,000 and 10,000 cars.

| Rides lost to the split | 5,000 cars | 7,000 | 10,000 |
|---|---|---|---|
| Study values, five draws | 234 | 290 | 84 |
| Riders wait 5 minutes / 15 minutes | 502 / 208 | 608 / 238 | 392 / 60 |
| Longest pickup 6 / 10 minutes | 279 / 238 | 347 / 269 | 150 / 58 |
| Match every 5 / 30 seconds | 239 / 240 | 279 / 310 | 82 / 97 |
| First cars where requests began / spread evenly | 239 / 257 | 292 / 288 | 75 / 128 |

By size, 2,000 to 10,000 cars: 118, 132, 171, 234, 301, 290, 225, 150, 84. How long riders wait matters most. The peak near 6,000 cars was not predicted.
