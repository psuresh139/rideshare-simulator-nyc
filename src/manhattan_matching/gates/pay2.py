"""Recorded driver pay by trip length and by gate, 17:00 to 19:00, over the 118 study evenings."""
import json
from pathlib import Path

import duckdb

H = Path.home() / "uber-data/gates-v1"
f = json.loads((H / "flows.json").read_text())
N, days = f["names"], sum(len(m["days"]) for m in f["months"])
c = duckdb.connect()
c.execute("set memory_limit='1500MB'; set threads=2")
c.execute(f"create view t as select *, coalesce(go, 0) a, coalesce(gd, 0) b from read_parquet({[str(H / (m['month'] + '.parquet')) for m in f['months']]}) where t >= 61200 and t < 68400 and dur between 60 and 10800 and pay > 0 and w <= 3600")
flow = c.execute("select greatest(a, b) g, sum((a = 0)::int), sum((b = 0)::int), avg(pay) filter (where a = 0), avg(pay) filter (where b = 0), avg(dur) filter (where a = 0) / 60, avg(dur) filter (where b = 0) / 60, avg(w) filter (where a = 0) / 60, avg(w) filter (where b = 0) / 60 from t where a <> b group by 1 order by 1").fetchall()
c.execute("create temp table back(g int, p double)")
c.executemany("insert into back values (?, ?)", [(g, min(1, i / o)) for g, o, i, *_ in flow] + [(0, 1.0)])
bins = c.execute("""select least(dur // 600, 5) * 10, count(*), avg(pay), 60 * sum(pay) / sum(dur), 60 * sum(pay) / sum(dur + w), 60 * sum(pay) / sum(dur + w + (1 - p) * dur),
    60 * sum(pay) / sum(dur + w + (b > 0)::int * dur), avg((b = 0)::int) from t join back on back.g = t.b where a = 0 group by 1 order by 1""").fetchall()
gates = []
for g, o, i, po, pi, do, di, wo, wi in flow:
    p = min(1, i / o)
    if p < .01:              # a few stray records are not a way back: assume the same drive, empty
        p, di, wi, pi = 0, do, 0, 0
    # there and back: paid both ways when a rider is waiting, otherwise the same drive empty
    gates.append(dict(name=N[g], out=o / days, back=i / days, chance=i / o, pay_out=po, pay_back=pi, min_out=do, min_back=di, round_trip=(po + p * pi) / (do + wo + di + p * wi)))
stay = c.execute("select count(*), sum(pay) / sum(dur + w) * 60, avg(dur) / 60 from t where a = 0 and b = 0").fetchone()
keys = "minutes trips pay ride_minute with_pickup with_return worst stays".split()
out = dict(evenings=days, bins=[dict(zip(keys, [int(r[0]), r[1], *[round(v, 4) for v in r[2:]]])) for r in bins], gates=[{k: v if isinstance(v, str) else round(v, 3) for k, v in g.items()} for g in gates], manhattan=dict(trips=stay[0] / days, per_minute=stay[1], minutes=stay[2]))
Path("reports/gates/data").mkdir(parents=True, exist_ok=True)
Path("reports/gates/data/pay.json").write_text(json.dumps(out))
print("JSON" + json.dumps(out))
