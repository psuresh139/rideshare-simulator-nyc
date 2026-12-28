# Decision rules · 27 December 2026
Sun Dec 27 18:12:23 UTC 2026
## 5. Hypotheses, frozen before the runs

| # | Prediction | Would count against it |
|---|---|---|
| H1 | On identical states with **exactly equal** numbers of links removed, cutting by app loses more matches than cutting at random | Paired difference ≤0, or a 95% interval that includes 0 |
| H2 | The added Hall shortage per 100 riders is larger in the lowest third of zones by idle cars per waiting rider than in the highest third | Interval includes 0 or reverses |
| H3 | A new driver completes more trips than the city gains, because some trips would have been served anyway: city gain ÷ own trips < 1 | Interval includes 1 |
| H4 | Snapshot gain ranks zones like the two-hour simulated gain: Spearman ≥0.5 | Below 0.5. Then say plainly that the snapshot atlas does not forecast |

H1 is strict because the earlier random cut did not match link counts. The day is the unit: 12 Tue–Thu days from 6 to 29 February, 10,000 paired day resamples, all daily values published. H1–H4 are the main tests; everything else is descriptive. Use 9 January–1 February for debugging and choices.

## Operational definitions set before outcomes

For each fleet separately, compare the recorded app labels to pooling on the pooled states sampled at 5-minute intervals from 17:00 inclusive to 19:00 exclusive. Common score dates and development split as in the protocol. Use equal-date means, NumPy default_rng(271224) 10,000 draws with replacement and 2.5/97.5 percentiles. Report missing cells and deviations. These dates have been seen before. The intervals address day variation only and are unadjusted for multiple tests.

- H1. Mean random-cut cardinality over 20 draws minus app cardinality, summed over states each day. Each draw must match the app deletion count exactly.
- H2. Within fleet rank 61 zones by total idle cars physically in the zone divided by total waiting rider appearances in the pooled states over dates. Exclude zero denominators. Break ties by zone ID. Take floor(n/3) on each end. The outcome is 100 times the increase in unmatched riders (including isolated riders) by origin divided by waiting appearances within each band and day. Subtract high from low. The chosen matching allocates misses across zones. Zone losses are not intrinsic Hall deficiencies. Report connected versus isolated separately.
- H3. At 4,000, sum net additional scored city trips over all 61 ten-car interventions and divide by summed trips served by those cars. Resample whole days jointly across all interventions and recompute the ratio. No claim for an individual driver.
- H4. At 4,000 compare zone mean instantaneous probability of adding a match across street midpoints and 12 dates at 17:00, both-app car on a pooled graph, versus mean two-hour net gain per car from ten added to a zone under split dispatch. Use average ranks for ties, retain zeroes. Report undefined for constant series. This is deliberately a cross-policy diagnostic. Other labels or times are exploratory.

Recorded provider labels do not impose an exact 75/25 split. Treat equal-market synthetic cuts separately. The 19:00 extra snapshot is excluded from the primary 24-state daily comparisons. All secondary scenarios require explicit rule labels. Keep earlier engine and campaign untouched.

## PBS input SHA-256
719b74045677ce58ee6ee11dca2b59baa7a5544a799b15a837442b3b2f450302  trips.parquet
4a1cf63fb4f4cc864a877e6e83e61ebc5a462dc788f6fad787851eee06cb00ba  network.npz
bf2cd8e9ddc7a4e3aaef44ac5d0a2802019f2c4323e15268d7183822d9a85a86  cost.npy
3e947fd5e4679ab0b634bde12d8a643c0a15ec9091597a69457064967162ee45  speed.npy
7ff2b2dc88728d228cc667c2ffbbb4153c075cc95e4a9fdc9a30a25bf8ebf475  lines.json
