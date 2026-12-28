"""What recorded trips paid drivers, by trip length. Opens January and February 2024 only."""
import json
from pathlib import Path

import duckdb

RAW = Path.home() / "uber-data/raw"
OUT = Path("reports/moves/data/pay.json")
files = {}
for m in (RAW / "tlc").glob("*.json"):
    for f in json.loads(m.read_text())["files"]:
        files[f["month"]] = str(RAW / f["path"][f["path"].index("tlc/"):])
use = [files["2024-01"], files["2024-02"]]
c = duckdb.connect()
c.execute("set memory_limit='2GB'; set threads=4")
Z = ",".join(str(r[0]) for r in c.execute("select zone_id from read_csv('docs/geography/zones-v1.csv') where eligible").fetchall())
c.execute(f"""create temp table t as
  select trip_time dur, trip_miles mi, driver_pay pay, tips, date_diff('second', request_datetime, pickup_datetime) wait,
         (DOLocationID in ({Z}))::int inside, request_datetime::date d
  from read_parquet({use})
  where PULocationID in ({Z}) and hour(request_datetime) in (17, 18) and dayofweek(request_datetime) in (2, 3, 4)
    and request_datetime >= '2024-01-09' and request_datetime < '2024-03-01'""")
total = c.execute("select count(*) from t").fetchone()[0]
c.execute("delete from t where not (dur between 60 and 7200 and pay > 0 and wait between 0 and 3600)")
# back = the same trip driven again with nobody aboard, only when the trip leaves Manhattan
cols = "minutes trips pay ride_minute with_pickup with_return stays mph".split()
rows = c.execute("""select least(dur // 600, 5) * 10, count(*), avg(pay), 60 * sum(pay) / sum(dur), 60 * sum(pay) / sum(dur + wait),
    60 * sum(pay) / sum(dur + wait + (1 - inside) * dur), avg(inside), 3600 * sum(mi) / sum(dur) from t group by 1 order by 1""").fetchall()
fit = c.execute("""with s as (select avg(pay) y, avg(mi) a, avg(dur) b, covar_pop(pay, mi) ya, covar_pop(pay, dur) yb, var_pop(mi) aa, var_pop(dur) bb,
    covar_pop(mi, dur) ab, var_pop(pay) yy from t) select (ya * bb - yb * ab) / (aa * bb - ab * ab) p, (yb * aa - ya * ab) / (aa * bb - ab * ab) q, y, a, b, ya, yb, yy from s""").fetchone()
p, q, y, a, b, ya, yb, yy = fit
out = dict(source="TLC high-volume trip records, January and February 2024", window="Tuesday to Thursday, asked 17:00 to 19:00, picked up in the 61 study areas",
           evenings=c.execute("select count(distinct d) from t").fetchone()[0], recorded=total, used=sum(r[1] for r in rows),
           bins=[dict(zip(cols, [int(r[0]), r[1], *[round(v, 4) for v in r[2:]]])) for r in rows],
           fit=dict(per_mile=p, per_second=q, base=y - p * a - q * b, r2=(p * ya + q * yb) / yy))
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
