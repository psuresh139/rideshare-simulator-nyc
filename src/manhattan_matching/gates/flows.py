"""Recorded trips across the edge of Manhattan, by gate and hour. Opens January and February 2024 only."""
import csv
import json
from pathlib import Path

import duckdb

RAW = Path.home() / "uber-data/raw"
OUT = Path("reports/gates/data")
files = {}
for m in (RAW / "tlc").glob("*.json"):
    for f in json.loads(m.read_text())["files"]:
        files[f["month"]] = str(RAW / f["path"][f["path"].index("tlc/"):])
use = [files["2024-01"], files["2024-02"]]
gates = {}
for z in csv.DictReader(open("docs/geography/zones-v1.csv")):
    k = int(z["zone_id"])
    gates[k] = "Manhattan" if z["eligible"] == "True" else {1: "Newark", 132: "JFK", 138: "LaGuardia"}.get(k, "Other" if z["borough"] in ("Manhattan", "Unknown", "N/A", "EWR") else z["borough"])
gates |= {264: "Unknown", 265: "Out of town"}
c = duckdb.connect()
c.execute("set memory_limit='2GB'; set threads=4")
c.execute("create temp table g(z int, g varchar)")
c.executemany("insert into g values (?, ?)", list(gates.items()))
c.execute(f"""create temp table t as select a.g o, b.g d, hour(request_datetime) h, hour(dropoff_datetime) hd, trip_time dur, driver_pay pay, trip_miles mi,
    date_diff('second', request_datetime, pickup_datetime) wait from read_parquet({use}) join g a on PULocationID = a.z join g b on DOLocationID = b.z
    where (a.g = 'Manhattan') <> (b.g = 'Manhattan') and dayofweek(request_datetime) in (2, 3, 4)
    and request_datetime >= '2024-01-09' and request_datetime < '2024-03-01' and trip_time between 60 and 10800""")
rows = c.execute("""select case when o = 'Manhattan' then d else o end gate, h, sum((o = 'Manhattan')::int) / 24.0, sum((d = 'Manhattan')::int) / 24.0,
    median(dur) filter (where o = 'Manhattan') / 60, median(dur) filter (where d = 'Manhattan') / 60,
    avg(pay) filter (where o = 'Manhattan'), avg(pay) filter (where d = 'Manhattan') from t group by 1, 2 order by 1, 2""").fetchall()
OUT.mkdir(parents=True, exist_ok=True)
with (OUT / "flows.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow("gate hour out in out_min in_min out_pay in_pay".split())
    w.writerows([[x if x is None or isinstance(x, (str, int)) else round(x, 3) for x in r] for r in rows])
day = {}
for g, h, o, i, *_ in rows:
    d = day.setdefault(g, dict(out=0, back=0, eve_out=0, eve_in=0))
    d["out"] += o; d["back"] += i
    if h in (17, 18): d["eve_out"] += o; d["eve_in"] += i
for g, d in sorted(day.items(), key=lambda x: -x[1]["out"]):
    print(f"{g:14}", {k: round(v) for k, v in d.items()}, "in per out: day", round(d["back"] / max(d["out"], 1), 2), "evening", round(d["eve_in"] / max(d["eve_out"], .01), 2))
T = {k: sum(d[k] for d in day.values()) for k in ("out", "back", "eve_out", "eve_in")}
print("ALL", T, round(T["back"] / T["out"], 3), round(T["eve_in"] / T["eve_out"], 3))
print("by hour out/in", [(h, round(sum(r[2] for r in rows if r[1] == h)), round(sum(r[3] for r in rows if r[1] == h))) for h in range(24)])
