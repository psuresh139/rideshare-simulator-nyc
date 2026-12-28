"""Add, remove, move and shuffle cars from the frozen 17:00 state. January and February 2024 only."""

import csv
import json
import os
import ctypes as ct
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from time import monotonic

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "thickness"))
from city import Day, Network, confirm, dev, digest, group, seed, trips, zones, D  # noqa: E402

H = Path.home() / "uber-data/moves-v1"
R = Path("reports/moves/data")
lib = ct.CDLL(str(H / "moves.so"))
I, F, P = ct.c_int, ct.c_double, ct.c_void_p
lib.evening.argtypes = [I] * 3 + [P] * 5 + [F] * 2 + [I] * 3 + [P] * 2
lib.replay.argtypes = [I] * 3 + [P] * 6 + [I] * 6 + [P] * 8
lib.evening.restype = lib.replay.restype = None
Z = sorted(zones)
kinds = dict(instant=0, driven=1, remove=2, add=3)
names = (
    "gained lost own own_before moved delay drive wait early own_early minutes own_minutes"
).split()
SHARE = 0.25279697268838436


def points(n, day, z, k, draw):
    """The same stream as the thickness study, so its draw 0 is reproduced exactly."""
    rng = np.random.default_rng([seed, day.day, z, k, draw, 91])
    zone = np.full(k, z)
    edge, x = n.sample(zone, rng)
    where = np.column_stack([edge, x, zone, group[zone]]).astype(float)
    return where, rng.random(k) < SHARE, rng.random(k)


def table(n):
    # Held on n: the C++ side reads this memory after the call returns.
    if not hasattr(n, "arrive"):
        path = H / "arrive.npy"
        if not path.exists():
            np.save(path, np.ascontiguousarray(n.table.T))
        n.arrive = np.load(path, mmap_mode="r")
    return n.arrive


def replay(n, day, fleet, jobs, last=False):
    """jobs: (kind, from zone, to zone, k, draw)."""
    c = day.inputs(fleet)
    code, spots, extra = [], [], []
    for kind, a, b, k, draw in jobs:
        where, lyft, share = points(n, day, b or a, k, draw)
        code.append([kinds[kind], a or 0, k, 0, 1000 * draw + (a or 0)])
        spots.append(where)
        extra.append(np.column_stack([where, np.full(k, day.lo), lyft, share]))
    code = np.array(code, np.int64)
    code[:, 3] = np.r_[0, np.cumsum([len(x) for x in spots])[:-1]]
    spots, extra = (np.ascontiguousarray(np.vstack(x), float) for x in (spots, extra))
    speed = np.ascontiguousarray(np.load(D / "speed.npy")[:, day.h], float)
    taste = np.ones(len(c))
    out = np.zeros((len(jobs), len(names)))
    base = np.full((len(day.r), 6), -1.0)
    tail = np.full((len(day.r), 6), -1.0) if last else None
    ptr = lambda x: x.ctypes.data if x is not None else None  # noqa: E731
    lib.replay(len(day.r), len(c), len(day.table), ptr(table(n)), ptr(day.road), ptr(day.r), ptr(c), ptr(taste),
               ptr(speed), day.start, day.lo, day.end, day.lo, day.hi, len(jobs), ptr(code), ptr(spots), ptr(extra),
               ptr(out), ptr(base), ptr(tail), None, None)
    return out, base, tail


def plan(study, date=None):
    if study == "add":        # prediction 3 and the value of a place
        return [("add", None, z, 10, d) for z in Z for d in range(1, 1 + int(os.environ.get("MOVES_DRAWS", 10)))]
    if study == "remove":
        return [("remove", z, None, 10, d) for z in Z for d in range(1, 6)]
    if study == "one":        # one new car against one car shuffled inside its own area
        return [(kind, None if kind == "add" else z, z, 1, d) for kind in ("add", "instant") for z in Z for d in (1, 2, 3)]
    if study in ("driven", "instant"):   # every origin, 8 rotating destinations, and itself
        order = np.random.default_rng(seed).permutation(Z).tolist()
        i = (dev + confirm).index(date)
        shifts = [0] + [(8 * i + j) % 60 + 1 for j in range(8)]
        return [(study, a, order[(k + s) % 61], 10, 1) for k, a in enumerate(order) for s in shifts]
    if study == "best":       # the 100 moves January liked most, February only
        pairs = json.loads((R / "best.json").read_text())
        return [("driven", a, b, 10, d) for a, b in pairs for d in (2, 3)] if date in confirm else []
    raise SystemExit(study)


def work(task):
    study, fleet, date, part, parts = task
    tic = monotonic()
    n = work.n = getattr(work, "n", None) or Network()
    day = Day(n, trips([date]), date)
    jobs = plan(study, date)[part::parts]
    if not jobs:
        return []
    out, base, _ = replay(n, day, fleet, jobs)
    print(study, fleet, date, part, len(jobs), round(monotonic() - tic, 1), flush=True)
    return [[date, fleet, kind, a or 0, b or 0, k, d, *map(lambda v: round(float(v), 2), row)]
            for (kind, a, b, k, d), row in zip(jobs, out)]


def campaign(study, fleet, workers=14, parts=2):
    tasks = [(study, fleet, date, p, parts) for date in dev + confirm for p in range(parts)]
    # An executor, not a Pool: a crashed worker raises instead of hanging.
    with ProcessPoolExecutor(workers) as pool:
        rows = sum((f.result() for f in as_completed([pool.submit(work, t) for t in tasks])), [])
    with (H / f"{study}-{fleet}.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow("day fleet kind origin dest k draw".split() + names)
        w.writerows(sorted(rows))


def gate(date, fleet):
    """Must pass before any campaign: the new engine reproduces the sealed study."""
    T = Path.home() / "uber-data/thickness-v1"
    n = Network()
    day = Day(n, trips([date]), date)
    jobs = [("add", None, z, 10, 0) for z in Z[::6]]
    tic = monotonic()
    out, base, _ = replay(n, day, fleet, jobs)
    took = monotonic() - tic
    assert np.array_equal(base, np.load(T / f"{date}-{fleet}-split.npy")), "baseline differs"
    old = {(int(r["zone"])): r for r in csv.DictReader(open(T / f"atlas-{date}-{fleet}-10.csv"))}
    for (_, _, z, _, _), row in zip(jobs, out):
        want = [int(old[z][k]) for k in ("gained", "lost", "own_trips")] + [int(old[z]["wait_in"]) + int(old[z]["wait_out"])]
        assert list(row[[0, 1, 2, 7]]) == want, (z, row, want)
    print("same as sealed study", date, fleet, digest(base)[:12], f"{took / (len(jobs) + 1):.3f}s a run", flush=True)
    # Moving nobody, and a car that returns to its own spot after no time, leave the evening unchanged.
    out, *_ = replay(n, day, fleet, [("remove", Z[0], None, 0, 1)])
    assert not out[0, [0, 1, 7]].any()
    out, *_ = replay(n, day, fleet, [("driven", 161, 88, 10, 1), ("instant", 161, 88, 10, 1), ("remove", 161, None, 10, 1), ("instant", 161, 161, 1, 1)])
    print(np.array2string(out, precision=1, suppress_small=True))
    counts = []
    for z in Z[::4]:
        counts.append(("remove", z, None, 10, 1))
    out, *_ = replay(n, day, fleet, counts)
    print("moved of ten", out[:, 4].min(), "mean delay s", out[:, 5].mean().round(), "slowest zone", out[:, 5].max())


if __name__ == "__main__":
    H.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "gate":
        with ProcessPoolExecutor(8) as pool:
            for f in [pool.submit(gate, d, f) for d in (36, 37, 43, 58) for f in (4000, 6000)]:
                f.result()
    else:
        campaign(sys.argv[1], int(sys.argv[2]))
