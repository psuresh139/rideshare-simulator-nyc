# What the recorded trips tell us about market thickness

The busiest 20 Manhattan zones received many more completed trips than they sent in the morning. That pattern reversed by late afternoon. An app can have plenty of trips in a neighborhood while the available cars and waiting riders are on different streets or active at different times.

## A comparison with the NYC literature

[Ghili and Kumar, Spatial Distribution of Supply and the Role of Market Thickness](https://arxiv.org/pdf/2108.05954) define relative outflow on pp. 21–22 as rides exiting a region divided by rides entering it. Their July 2017 and 2018 maps compare Uber, Lyft and Via across NYC. They find stronger concentration in busy places for smaller platforms. They also consider a common population-based density measure across platforms. We borrow the flow diagnostic. Different years, providers, geography, density measures and trip filters prevent a direct replication.

We used [NYC TLC high-volume trip records and taxi zones](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). The first six Tuesday–Thursday dates from January 9–18, 2024 rank zones by pooled completed arrivals per square kilometer per day, including same-zone trips. We froze that ranking for January 23–25, January 30–31 and February 1. Low and high each contain 20 zones, with 21 in the middle. Area uses geodesic polygon area, excluding holes. These are descriptive development samples already available to the project.

Each count below aggregates exits and entries at individual zone boundaries, including rides between zones in the same band. We exclude within-zone trips from both sides of the ratio. A ride counts in the window of its request, even if it arrives later. A value above one means more outbound than inbound completed trips. It cannot identify how many idle drivers were there.

| Provider and window | Low density, exits / entries | High density, exits / entries |
|---|---:|---:|
| Uber 07–10 | 36,598 / 30,663 = 1.194 | 48,938 / 79,261 = 0.617 |
| Lyft 07–10 | 14,855 / 11,898 = 1.249 | 13,053 / 23,619 = 0.553 |
| Uber 16–19 | 31,245 / 30,463 = 1.026 | 79,678 / 68,467 = 1.164 |
| Lyft 16–19 | 11,320 / 11,206 = 1.010 | 21,758 / 18,467 = 1.178 |

**Boundary check.** Over full days with external endpoints included, the high versus low ratios were 1.065 versus 1.040 for Uber and 1.030 versus 1.045 for Lyft. Restricting both endpoints to eligible zones reverses the Uber ordering (0.975 versus 1.017). The Lyft comparison is 0.935 versus 1.007. The full-day results do not establish a general smaller-platform disadvantage. Commute direction, geography and trip selection all matter.

## Three measurements to keep separate

1. Recorded traffic density measures completed trips on public records. The analysis carries forward the study's service filters. An endpoint outside the 61 eligible zones can include missing geography.
2. Graph thickness measures the eligible options a simulated rider has under the chosen dispatch rule. Overlapping sets of options can leave a rider unmatched even if everyone has a neighbor.
3. Driver value measures the change in simulated outcomes when initial supply changes. True participation, wages, app choices and counterfactual requests are not observed.

[Observed zone counts](observed-zones.csv) · [Band totals with daily breakdown](observed-summary.csv). Rebuild from the project root using Python 3.11+, DuckDB, pyproj and Shapely with the existing split-v1 trip cache and zones-v1 polygons. Run `python scripts/observed_thickness.py` then `python scripts/summarize_thickness.py`. Summary checks require 5,856 distinct cells, period totals equal to full days and balanced internal flows.
