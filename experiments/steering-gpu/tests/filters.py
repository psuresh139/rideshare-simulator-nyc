"""The Friday filters again in pandas, written from the rules and not from the SQL."""
import csv

import numpy as np
import pandas as pd


def extract(raw, zones, days):
    place = {}
    for z in csv.DictReader(open(zones)):
        k = int(z["zone_id"])
        place[k] = 0 if z["eligible"] == "True" else {1: 6, 132: 5, 138: 4}.get(k) or {"Brooklyn": 1, "Queens": 2, "Bronx": 3, "Staten Island": 8}.get(z["borough"], 9)
    place[265] = 7
    place.pop(264, None)
    x = pd.read_parquet(raw)
    ask = x.request_datetime
    secs = lambda s: (s.dt.total_seconds()).astype(int)  # noqa: E731
    f = pd.DataFrame(dict(id=np.arange(len(x)), d=ask.dt.strftime("%Y-%m-%d"), t=secs(ask - ask.dt.normalize()), w=secs(x.pickup_datetime - ask), dur=secs(x.dropoff_datetime - x.pickup_datetime), mi=x.trip_miles.astype("float32"),
                          lyft=x.hvfhs_license_num == "HV0005", go=x.PULocationID.map(place), gd=x.DOLocationID.map(place), pu0=x.PULocationID, do0=x.DOLocationID,
                          special=(x[["shared_request_flag", "wav_request_flag", "access_a_ride_flag", "wav_match_flag"]] == "Y").any(axis=1)))
    ok = f.d.isin(days) & x.hvfhs_license_num.isin(["HV0003", "HV0005"]) & f.go.notna() & f.gd.notna() & ((f.go == 0) | (f.gd == 0)) & (f.w >= 0) & (f.dur > 0) & (f.mi >= 0) & (x.shared_match_flag != "Y")
    f = f[ok]
    flow = f[f.go != f.gd].assign(gate=lambda q: (q.go + q.gd).astype(int), leaving=lambda q: (q.go == 0).astype(int)).groupby(["d", "gate", "leaving"]).size()
    f = f[(f.t >= 12 * 3600) & (f.t < 22 * 3600)].sort_values(["d", "t", "id"])
    f = f.assign(pu=np.where(f.go == 0, f.pu0, 0), dest=np.where(f.gd == 0, f.do0, 0), go=f.go.astype(int), gd=f.gd.astype(int)).drop(columns=["pu0", "do0"])
    return f.reset_index(drop=True), flow
