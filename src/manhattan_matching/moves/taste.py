"""Scenario: some drivers refuse long trips, some answer both apps. The shares are assumed."""
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
from run import H, R, Day, Network, confirm, dev, digest, lib, seed, table, trips

BANDS = [0, 600, 1200, 1800, 10**6]


def evening(n, day, c, taste, both, picky, limit):
    log = np.full((len(day.r), 6), -1.0)
    lib.evening(len(day.r), len(c), len(day.table), table(n).ctypes.data, day.road.ctypes.data, day.r.ctypes.data, c.ctypes.data,
                taste.ctypes.data, both, picky, limit, day.start, day.end, log.ctypes.data, None)
    return log


def work(task):
    fleet, date = task
    n = Network()
    day = Day(n, trips([date]), date)
    c = day.inputs(fleet)
    taste = np.random.default_rng([seed, date, 77]).random(len(c))
    if date == 36:
        assert digest(evening(n, day, c, taste, 0, 0, 0)) == digest(np.load(H.parent / f"thickness-v1/36-{fleet}-split.npy"))
    fit = json.loads((R / "pay.json").read_text())["fit"]
    dur, score = day.r[:, 11], day.score
    pay = fit["base"] + fit["per_mile"] * day.miles + fit["per_second"] * dur
    rows = []
    for both in (0, .5):
        for picky, limit in [(0, 1200)] + [(q, m) for m in (1200, 1800) for q in (.25, .5, .75, 1)]:
            log = evening(n, day, c, taste, both, picky, limit)
            got = log[:, 0] >= 0
            if picky == 1:
                assert not (got & (dur > limit)).any()
            wait = np.where(got, log[:, 1] + log[:, 2] - day.r[:, 8], 600)
            row = dict(day=date, fleet=fleet, both=both, picky=picky, limit=limit)
            for k in range(4):
                j = score & (dur > BANDS[k]) & (dur <= BANDS[k + 1])
                row |= {f"riders{k}": int(j.sum()), f"served{k}": int((j & got).sum()), f"wait{k}": round(float(wait[j].sum())),
                        f"minutes{k}": round(float(dur[j & got].sum() / 60))}
            # Drivers in the starting fleet, by habit, over trips asked for between 17:00 and 19:00
            i = np.flatnonzero(score & got & (log[:, 0] < fleet))
            j = log[i, 0].astype(int)
            for name, who in (("picky", taste[:fleet] < picky), ("rest", taste[:fleet] >= picky)):
                m = who[j]
                row |= {f"{name}_cars": int(who.sum()), f"{name}_trips": int(m.sum()), f"{name}_ride_s": int(dur[i][m].sum()),
                        f"{name}_pickup_s": int(log[i, 2][m].sum()), f"{name}_pay": round(float(pay[i][m].sum()), 2)}
            rows.append(row)
    print("taste", fleet, date, flush=True)
    return rows


if __name__ == "__main__":
    fleet = int(sys.argv[1])
    with ProcessPoolExecutor(12) as pool:
        rows = sum((f.result() for f in as_completed([pool.submit(work, (fleet, d)) for d in dev + confirm])), [])
    rows.sort(key=lambda r: (r["day"], r["both"], r["limit"], r["picky"]))
    with (H / f"taste-{fleet}.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
