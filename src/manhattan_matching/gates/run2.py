"""Runs on the measured-gates system. python run2.py check | fleet | rules | add | arrivals | move"""
import csv
import ctypes as ct
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from time import monotonic

import numpy as np
import pandas as pd
from city2 import D, Evening, Network, areas, empties, evenings, group, month, seed, speeds, zone_cost, zones

H = Path.home() / "uber-data/gates-v1"
R = Path("reports/gates/data")
lib = ct.CDLL(str(H / "moves.so"))
I, F, P = ct.c_int, ct.c_double, ct.c_void_p
lib.evening.argtypes = [I] * 3 + [P] * 5 + [F] * 2 + [I] * 3 + [P] * 2
lib.replay.argtypes = [I] * 3 + [P] * 6 + [I] * 6 + [P] * 8
lib.evening.restype = lib.replay.restype = None
Z = sorted(zones)
kinds = dict(instant=0, driven=1, remove=2, add=3, arrivals=4)
names = "gained lost own own_before moved delay drive wait early own_early minutes own_minutes".split()
net = None


def network():
    global net
    if net is None:
        net = Network()
        net.arrive = np.load(Path.home() / "uber-data/moves-v1/arrive.npy", mmap_mode="r")
    return net


def ptr(x):
    return None if x is None else x.ctypes.data


def whole(n, e, c, both=0., picky=0., limit=1200, taste=None, away="own"):
    log = np.full((len(e.r), 6), -1.0)
    taste = np.ones(len(c)) if taste is None else taste
    lib.evening(len(e.r), len(c), len(n.table), ptr(n.arrive), ptr(e.road), ptr(e.r), ptr(c), ptr(taste), both, picky, limit, e.start, e.end, ptr(log),
                ptr(e.away) if isinstance(away, str) else away)
    return log


def replay(n, e, fleet, jobs):
    """jobs: (kind, from, to, k, draw). For arrivals, from is a gate number."""
    c = e.inputs(fleet)
    code, spots, extra, absent = [], [], [], []
    at = here = 0
    for kind, a, b, k, draw in jobs:
        if kind == "arrivals":
            t = e.inbound[:, 4]
            pool = np.flatnonzero((e.from_gate == a) & (t >= e.lo) & (t < e.lo + 3600))
            who = np.random.default_rng([seed, e.key, a, draw, 5]).choice(pool, min(k, len(pool)), replace=False) + fleet
            code.append([4, 0, len(who), here, 0])
            absent.append(who)
            here += len(who)
            continue
        rng = np.random.default_rng([seed, e.key, b or a, k, draw, 91])
        zone = np.full(k, b or a)
        edge, x = n.sample(zone, rng)
        where = np.column_stack([edge, x, zone, group[zone]]).astype(float)
        app = rng.random(k) < e.r[:, 9].mean()
        code.append([kinds[kind], a or 0, k, at, 1000 * draw + (a or 0)])
        spots.append(where)
        extra.append(np.column_stack([where, np.full(k, e.lo), app, rng.random(k)]))
        at += k
    code = np.array(code, np.int64)
    spots, extra = (np.ascontiguousarray(np.vstack(x), float) if x else np.zeros((1, 7)) for x in (spots, extra))
    absent = np.concatenate(absent).astype(np.int32) if absent else np.zeros(1, np.int32)
    speed = np.ascontiguousarray(e.speed[:, 17], float)
    taste = np.ones(len(c))
    out, base = np.zeros((len(jobs), len(names))), np.full((len(e.r), 6), -1.0)
    lib.replay(len(e.r), len(c), len(n.table), ptr(n.arrive), ptr(e.road), ptr(e.r), ptr(c), ptr(taste), ptr(speed), e.start, e.lo, e.end, e.lo, e.hi,
               len(jobs), ptr(code), ptr(spots), ptr(extra), ptr(out), ptr(base), None, ptr(e.away), ptr(absent))
    return out, base


def summary(e, c, log, fleet):
    """Service, waits, and utilization as New York defines it: time with a rider over time available, 17:00 to 19:00."""
    s, got = e.score, log[:, 0] >= 0
    wait = np.where(got, log[:, 1] + log[:, 2] - e.r[:, 8], 600)
    i = np.flatnonzero(got)
    on = log[i, 1] + log[i, 2]
    off = on + e.r[i, 11]
    clip = lambda a, b: np.maximum(0, np.minimum(b, e.hi) - np.maximum(a, e.lo))  # noqa: E731
    leaves = np.full(len(c), np.inf)
    gone = e.r[i, 6] == 0
    leaves[log[i[gone], 0].astype(int)] = off[gone]
    rider, there = clip(on, off).sum(), clip(c[:, 4], leaves).sum()
    empty_home = clip(off, off + np.where(gone, 0, e.away[i])).sum()
    w = wait[s & got]
    row = dict(riders=int(s.sum()), served=int((s & got).sum()), wait=wait[s].mean(), pickup_median=float(np.median(w)), pickup_p90=float(np.percentile(w, 90)),
               recorded_median=float(np.median(e.wait[s])), recorded_p90=float(np.percentile(e.wait[s], 90)), utilization=rider / there, minutes=float((e.r[s & got, 11]).sum() / 60),
               cars=there / 7200, empty_home=empty_home / 7200, out=int((s & got & (e.gate > 0)).sum()), pay=float(e.pay[s & got].sum()))
    for g in range(1, 10):
        row[f"out{g}"] = int((s & (e.gate == g)).sum())
        row[f"got{g}"] = int((s & got & (e.gate == g)).sum())
    return row


def rules(n, e, fleet, study):
    c = e.inputs(fleet)
    return [dict(date=e.date, fleet=fleet, both=b, **summary(e, c, whole(n, e, c, both=b), fleet)) for b in ((0., 1.1) if study == "fleet" else (0., .5, 1.1))]


def refuse(n, e, fleet):
    c = e.inputs(fleet)
    taste = np.random.default_rng([seed, e.key, 77]).random(len(c))
    rows = []
    for both in (0., .5):
        for picky in (0, .25, .5, .75, 1):
            log = whole(n, e, c, both, picky, 1200, taste)
            got, dur = log[:, 0] >= 0, e.r[:, 11]
            row = dict(date=e.date, fleet=fleet, both=both, picky=picky, limit=1200)
            for k, (a, b) in enumerate(((0, 600), (600, 1200), (1200, 1800), (1800, 1e9))):
                j = e.score & (dur > a) & (dur <= b)
                row |= {f"riders{k}": int(j.sum()), f"served{k}": int((j & got).sum()), f"minutes{k}": round(float(dur[j & got].sum() / 60))}
            i = np.flatnonzero(e.score & got & (log[:, 0] < fleet))
            who = log[i, 0].astype(int)
            for name, m in (("picky", taste[:fleet] < picky), ("rest", taste[:fleet] >= picky)):
                q = m[who]
                row |= {f"{name}_cars": int(m.sum()), f"{name}_trips": int(q.sum()), f"{name}_ride_s": int(dur[i][q].sum()), f"{name}_pay": round(float(e.pay[i][q].sum()), 2)}
            rows.append(row)
    return rows


def plan(study, date):
    i = evenings().index(date)
    if study in ("add", "match"):   # match: the fleet whose pickup times fit the records
        return [("add", None, z, 10, d) for z in Z for d in (1, 2)] + [("instant", z, z, 10, 1) for z in Z]
    if study == "light":         # the comparison fleet: one placement and one shuffle
        return [("add", None, z, 10, 1) for z in Z] + [("instant", z, z, 10, 1) for z in Z]
    if study == "arrivals":
        return [("arrivals", g, None, 10, d) for g in (1, 2, 3, 4, 5) for d in range(1, 13)]
    if study == "move":          # every origin: itself taken away, then two destinations both instant and driven
        order = np.random.default_rng(seed).permutation(Z).tolist()
        shift = [(2 * i + j) % 60 + 1 for j in range(2)]
        return [("remove", z, None, 10, 1) for z in Z] + [(k, a, order[(q + s) % 61], 10, 1) for q, a in enumerate(order) for s in shift for k in ("instant", "driven")]
    if study == "best":
        return [("driven", a, b, 10, 2) for a, b in json.loads((R / "best.json").read_text())]


def work(task):
    study, fleet, date, back = task
    tic = monotonic()
    n = network()
    e = Evening(n, date, back)
    if study in ("fleet", "rules"):
        rows = [dict(back=back, **r) for r in rules(n, e, fleet, study)]
    elif study == "refuse":
        rows = refuse(n, e, fleet)
    else:
        jobs = plan(study, date)
        out, _ = replay(n, e, fleet, jobs)
        rows = [dict(date=date, fleet=fleet, kind=k, origin=a or 0, dest=b or 0, k=m, draw=d, **{x: round(float(v), 2) for x, v in zip(names, r)}) for (k, a, b, m, d), r in zip(jobs, out)]
    print(study, fleet, date, back, round(monotonic() - tic, 1), flush=True)
    return rows


def campaign(study, fleets, dates, backs=("measured",), workers=14):
    tasks = [(study, f, d, b) for f in fleets for b in backs for d in dates]
    with ProcessPoolExecutor(workers) as pool:
        rows = sum((f.result() for f in as_completed([pool.submit(work, t) for t in tasks])), [])
    x = pd.DataFrame(rows).sort_values(["date", "fleet"], kind="stable")
    x.to_csv(H / f"{study}.csv", index=False)


def check():
    """Before any result: same engine when nothing changes, same records as the old study, same speeds."""
    n = network()
    zone_cost(n)
    sys.path.insert(0, "src/manhattan_matching/moves")
    from city import Day, trips
    day = Day(n, trips([36]), 36)
    c = day.inputs(4000)
    log = np.full((len(day.r), 6), -1.0)
    lib.evening(len(day.r), len(c), len(n.table), ptr(n.arrive), ptr(day.road), ptr(day.r), ptr(c), ptr(np.ones(len(c))), 0., 0., 0, day.start, day.end, ptr(log), None)
    assert np.array_equal(log, np.load(Path.home() / "uber-data/thickness-v1/36-4000-split.npy"))
    print("engine unchanged when returns are unchanged")
    old = trips([36])
    old = old[old.t >= 43200]
    new = month("2024-02")
    new = new[(new.d == "2024-02-06") & ~new.special & (new.go != 7) & (new.gd != 7)]
    a, b = (set(zip(x.id, x.t, x.dur, x.w, x.pu, x.dest)) for x in (old, new))
    print("6 February records: old", len(a), "new", len(b), "missing", len(a - b), "extra", len(b - a))
    assert not a - b and len(b - a) <= 1    # one record failed the old daylight-saving test
    s, t = speeds("2024-01"), np.load(D / "speed.npy")
    r = s[:, 16:20] / t[:, 16:20]
    print("speeds, new over old", r.min().round(3), r.max().round(3), areas)
    print("empties by gate", dict(zip(json.loads((H / "flows.json").read_text())["names"], empties().round(3))))
    e = Evening(n, "2024-02-06")
    print("riders", int(e.score.sum()), "leaving", int((e.score & (e.gate > 0)).sum()), "arrivals", len(e.inbound))
    out, base = replay(n, e, 4000, [("arrivals", 1, None, 0, 1), ("arrivals", 1, None, 10, 1), ("add", None, 163, 10, 1), ("remove", 163, None, 10, 1), ("driven", 88, 163, 10, 1)])
    assert not out[0, [0, 1, 7]].any() and out[1, 2] == 0 and np.array_equal(base, whole(n, e, e.inputs(4000)))
    print(np.array2string(out, precision=1, suppress_small=True, max_line_width=200))


if __name__ == "__main__":
    s, fleets = sys.argv[1], [int(x) for x in sys.argv[2:]]
    D24 = [d for d in evenings() if "2024-01" <= d < "2024-03"]
    if s == "check":
        check()
    elif s == "fleet":
        campaign("fleet", fleets, [d for d in D24 if d < "2024-02-02"])
    elif s == "rules":
        campaign("rules", fleets, evenings(), ("measured", "old"))
    else:
        campaign(s, fleets, evenings())
