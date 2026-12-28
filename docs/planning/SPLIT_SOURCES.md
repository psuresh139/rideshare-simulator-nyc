# Manhattan street and matching evidence · 27 December 2026

## Street snapshot

[NYC Street Centerline](https://data.cityofnewyork.us/City-Government/NYC-Street-Centerline-CSCL-/inkn-q76z) is a road-bed representation. The local snapshot at `~/uber-data/external/split-cscl/manhattan.json` is outside Git. Reproduce in a separate directory with the following request.

```sh
curl -fsSG 'https://data.cityofnewyork.us/resource/inkn-q76z.json' \
  --data-urlencode "\$where=boroughcode='1'" \
  --data-urlencode '$limit=50000' --data-urlencode '$order=physicalid' \
  --data-urlencode '$select=the_geom,physicalid,trafdir,rw_type,status,from_level_code,to_level_code,posted_speed,segmentlength,full_street_name,boroughcode' \
  -o manhattan.json
shasum -a 256 manhattan.json
```

SHA-256 `7b11c61f432fe3072ce7cbdeda70e0932595b5af9179167a013b71b0098a0bf7`. A separate server aggregate returned 14,116 rows and 14,113 distinct physical IDs. Repeats 180347, 186403 and 207001 all have NV direction. Of 11,437 rows with FT, TF or TW direction, 11,434 have status 2. Check road types, level codes at endpoints, connected components and legal directions before routing. A geometric crossing alone does not connect roads. Posted speeds cannot measure rush traffic. Today's street inventory is a proxy for 2024. Recheck counts and fingerprint on refresh because the source changes.

## What to borrow and what to test

- [Uber matching](https://www.uber.com/us/en/marketplace/matching/) describes evaluating nearby requests together. Include a contested driver who has two feasible riders while a second driver can reach only one. A nearest-first rule can strand a rider here.
- [Uber H3](https://www.uber.com/us/en/blog/h3/) explains grouping spatial events and clustering cells. Use cells for ownership and indexing. Let directed travel time determine reachability across their boundaries. Test whether moving the partition changes the optimum with identical physical inputs.
- [Lyft pairing](https://help.lyft.com/hc/en-us/all/articles/115012926847-How-drivers-and-passengers-) includes preferences and eligibility. [Lyft ETA reliability](https://eng.lyft.com/eta-estimated-time-of-arrival-reliability-at-lyft-d4ca2720bda8) motivates checking errors across local conditions. Record how many requests lose their last edge as pickup limits change. Public trips do not identify preferences or available drivers.
- [Lyft matching research](https://arxiv.org/abs/2310.13810) incorporates the future value of drivers. Even a myopic benchmark should move each served driver to the trip destination after a delay. Distinguish snapshot edge losses from later changes in local supply.
- [Rosaia, Competing Platforms and Transport Equilibrium](https://doi.org/10.3982/ECTA21773) studies NYC network consolidation with strategic prices. A fixed-demand experiment isolates a physical matching mechanism. Its completion gap cannot be read as welfare or used to reproduce equilibrium traffic estimates.
- [TLC trip records and dictionaries](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) define the source geography and fields. Report observed zone OD separately from synthetic placements within zones. Keep the original trip identifiers fixed across app-access arms.

## Independent boundary fixture

DuckDB query reads the raw January 2024 file with two provider codes and the project's eligible zones. Counts use local request hour, before service exclusions. Unknown endpoints are grouped with out-of-domain ones. These are selected examples, with no claim of typicality.

| January day | Hour | Starts inside | Same zone | Different inside | Leaving or unknown | Entering or unknown |
|---|---:|---:|---:|---:|---:|---:|
| Tue 9 | 08 | 12,834 | 470 | 10,072 | 2,292 | 3,556 |
| Tue 9 | 17 | 19,898 | 918 | 15,274 | 3,706 | 2,134 |
| Sun 14 | 08 | 6,724 | 127 | 4,729 | 1,868 | 1,867 |
| Sun 14 | 17 | 16,492 | 455 | 12,462 | 3,575 | 2,977 |

The first three destination categories partition starts exactly. Incoming trips are a separate cohort. Occupied drivers return at dropoff time, so these request counts alone cannot determine the idle stock. Avoid rebuilding inbound trips from a table filtered on eligible origins.
