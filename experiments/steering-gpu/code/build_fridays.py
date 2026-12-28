"""Friday extracts from the raw monthly files. The filters are those of gates/build.py. Only the weekday and the time window differ.
Reads ~/uber-data/gates-v1/raw, writes ~/uber-data/steering-v1. python build_fridays.py [month ...]"""
import csv
import json
import os
import sys
import time
from pathlib import Path

from rules import FIT, WINDOW, allowed, fridays
from store import digest, publish, save_json, sha, strays, temporary

RAW = Path(os.environ.get("STEER_RAW", Path.home() / "uber-data/gates-v1/raw"))
DATA = Path(os.environ.get("STEER_DATA", Path.home() / "uber-data/steering-v1"))
ZONES = Path(os.environ.get("STEER_ZONES", "docs/geography/zones-v1.csv"))
AIR = {1: "Newark", 132: "JFK", 138: "LaGuardia", 265: "Out of town"}
NAMES = ["Manhattan", "Brooklyn", "Queens", "Bronx", "LaGuardia", "JFK", "Newark", "Out of town", "Staten Island", "Other"]


def gates():
    out = {}
    for z in csv.DictReader(open(ZONES)):
        k = int(z["zone_id"])
        out[k] = "Manhattan" if z["eligible"] == "True" else AIR.get(k) or (z["borough"] if z["borough"] in ("Brooklyn", "Queens", "Bronx", "Staten Island") else "Other")
    out[265] = AIR[265]
    out.pop(264, None)
    return out


def month(m):
    allowed(m)
    import duckdb
    days, src, to = fridays(m), RAW / f"{m}.parquet", DATA / f"{m}.parquet"
    tag = digest(m, days, WINDOW, sha(src), sha(__file__), sha(ZONES))
    note = DATA / f"{m}.json"
    if note.exists() and to.exists():
        old = json.loads(note.read_text())
        if old["tag"] == tag and old["sha"] == sha(to):
            print(m, "already built", flush=True)
            return old
    tic = time.monotonic()
    c = duckdb.connect()
    scratch = DATA / "tmp"
    c.execute(f"set memory_limit='1500MB'; set threads=2; set temp_directory='{scratch}'")
    c.execute("create temp table g(z int, k int)")
    c.executemany("insert into g values (?, ?)", [(z, NAMES.index(n)) for z, n in gates().items()])
    c.execute(f"""create temp table r as select file_row_number id, request_datetime::date d, epoch(request_datetime - date_trunc('day', request_datetime))::int t,
        epoch(pickup_datetime - request_datetime)::int w, epoch(dropoff_datetime - pickup_datetime)::int dur, trip_miles::float mi, driver_pay::float pay,
        hvfhs_license_num = 'HV0005' lyft, a.k go, b.k gd, case when a.k = 0 then PULocationID else 0 end::smallint pu, case when b.k = 0 then DOLocationID else 0 end::smallint dest,
        coalesce(shared_match_flag, 'N') = 'Y' pooled, coalesce(shared_request_flag, 'N') = 'Y' or coalesce(wav_request_flag, 'N') = 'Y' or coalesce(access_a_ride_flag, 'N') = 'Y' or coalesce(wav_match_flag, 'N') = 'Y' special
        from read_parquet('{src}', file_row_number=true) left join g a on PULocationID = a.z left join g b on DOLocationID = b.z
        where request_datetime::date in ({','.join(f"date '{d}'" for d in days)}) and hvfhs_license_num in ('HV0003', 'HV0005') and (a.k = 0 or b.k = 0 or a.k is null or b.k is null)""")
    why = dict(c.execute("""select case when go is null or gd is null then 'unknown place' when w < 0 then 'booked ahead' when dur <= 0 or mi < 0 then 'bad duration' when pooled then 'shared with a stranger' else 'kept' end, count(*) from r
        where go = 0 or gd = 0 or go is null or gd is null group by 1""").fetchall())
    keep = "go is not null and gd is not null and (go = 0 or gd = 0) and w >= 0 and dur > 0 and mi >= 0 and not pooled"
    tmp = temporary(to)
    c.execute(f"copy (select * exclude(pooled) from r where {keep} and t >= {WINDOW[0]} and t < {WINDOW[1]} order by d, t, id) to '{tmp}' (format parquet, compression zstd)")
    flow = c.execute(f"select d::varchar, go + gd gate, t // 3600 h, (go = 0)::int leaving, count(*), sum(dur), sum(pay) from r where {keep} and go <> gd group by all order by all").fetchall()
    publish(tmp, to)
    out = dict(month=m, days=days, kept=why, names=NAMES, flow=flow, tag=tag, sha=sha(to))
    save_json(note, out)                 # written last: a month counts as built only when this file names the extract's hash
    print(m, len(days), why, round(time.monotonic() - tic, 1), "s", flush=True)
    return out


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    strays(DATA)
    for x in sys.argv[1:] or FIT:
        month(x)
