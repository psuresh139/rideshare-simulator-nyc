"""Clean ten public months into study evenings, keeping every trip that crosses the edge of Manhattan.
March and April 2024 are refused by name. Run on the Linux box."""
import csv
import datetime as dt
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb

H = Path.home() / "uber-data/gates-v1"
MONTHS = "2023-09 2023-10 2023-11 2023-12 2024-01 2024-02 2024-05 2024-06 2024-09 2024-10".split()
assert not {"2024-03", "2024-04"} & set(MONTHS)
AIR = {1: "Newark", 132: "JFK", 138: "LaGuardia", 265: "Out of town"}
gates = {}
for z in csv.DictReader(open("docs/geography/zones-v1.csv")):
    k = int(z["zone_id"])
    gates[k] = "Manhattan" if z["eligible"] == "True" else AIR.get(k) or (z["borough"] if z["borough"] in ("Brooklyn", "Queens", "Bronx", "Staten Island") else "Other")
gates[265] = AIR[265]
gates.pop(264, None)
NAMES = ["Manhattan", "Brooklyn", "Queens", "Bronx", "LaGuardia", "JFK", "Newark", "Out of town", "Staten Island", "Other"]


def study(d):
    """Tuesday to Thursday, leaving out Thanksgiving week, 19 December to 8 January and Juneteenth."""
    return (d.weekday() in (1, 2, 3) and not dt.date(2023, 11, 21) <= d <= dt.date(2023, 11, 23)
            and not dt.date(2023, 12, 19) <= d <= dt.date(2024, 1, 8) and d != dt.date(2024, 6, 19))


def month(m):
    c = duckdb.connect()
    c.execute("set memory_limit='1500MB'; set threads=2; set temp_directory='/tmp/gates'")
    c.execute("create temp table g(z int, k int)")
    c.executemany("insert into g values (?, ?)", [(z, NAMES.index(n)) for z, n in gates.items()])
    src = H / f"raw/{m}.parquet"
    y, mo = map(int, m.split("-"))
    days = [d for i in range(31) if (d := dt.date(y, mo, 1) + dt.timedelta(i)).month == mo and study(d)]
    c.execute(f"""create temp table r as select file_row_number id, request_datetime::date d, epoch(request_datetime - date_trunc('day', request_datetime))::int t,
        epoch(pickup_datetime - request_datetime)::int w, epoch(dropoff_datetime - pickup_datetime)::int dur, trip_miles::float mi, driver_pay::float pay,
        hvfhs_license_num = 'HV0005' lyft, a.k go, b.k gd, case when a.k = 0 then PULocationID else 0 end::smallint pu, case when b.k = 0 then DOLocationID else 0 end::smallint dest,
        coalesce(shared_match_flag, 'N') = 'Y' pooled, coalesce(shared_request_flag, 'N') = 'Y' or coalesce(wav_request_flag, 'N') = 'Y' or coalesce(access_a_ride_flag, 'N') = 'Y' or coalesce(wav_match_flag, 'N') = 'Y' special
        from read_parquet('{src}', file_row_number=true) left join g a on PULocationID = a.z left join g b on DOLocationID = b.z
        where request_datetime::date in ({','.join(f"date '{d}'" for d in days)}) and hvfhs_license_num in ('HV0003', 'HV0005') and (a.k = 0 or b.k = 0 or a.k is null or b.k is null)""")
    why = dict(c.execute("""select case when go is null or gd is null then 'unknown place' when w < 0 then 'booked ahead' when dur <= 0 or mi < 0 then 'bad duration' when pooled then 'shared with a stranger' else 'kept' end, count(*) from r
        where go = 0 or gd = 0 or go is null or gd is null group by 1""").fetchall())
    keep = "go is not null and gd is not null and (go = 0 or gd = 0) and w >= 0 and dur > 0 and mi >= 0 and not pooled"
    c.execute(f"copy (select * exclude(pooled) from r where {keep} and t >= 43200 order by d, t, id) to '{H}/{m}.parquet' (format parquet, compression zstd)")
    flow = c.execute(f"select d::varchar, go + gd gate, t // 3600 h, (go = 0)::int leaving, count(*), sum(dur), sum(pay) from r where {keep} and go <> gd group by all order by all").fetchall()
    return dict(month=m, days=[str(d) for d in days], kept=why, flow=flow)


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        out = list(pool.map(month, sys.argv[1:] or MONTHS))
    for o in out:
        print(o["month"], len(o["days"]), o["kept"])
    if not sys.argv[1:]:
        (H / "flows.json").write_text(json.dumps(dict(names=NAMES, months=out)))
        print("evenings", sum(len(o["days"]) for o in out))
