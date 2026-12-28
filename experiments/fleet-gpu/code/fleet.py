"""Evenings, fitted demand, layouts and the exact engine for the fleet study. Run from the gates folder on the box.
The gates code is imported read-only. Its return shares are replaced by ones that use the 66 fit evenings alone."""
import ctypes as ct
import json
import sys
import time
from functools import lru_cache
from pathlib import Path

sys.dont_write_bytecode = True
from store import *  # noqa: E402,F403
TENX = Path.home() / "lab/tenx"
sys.path[:0] = ["src/manhattan_matching/gates", str(TENX)]
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import city2  # noqa: E402
import near  # noqa: E402
import run2  # noqa: E402

FORK = 61200
Z = np.array(sorted(city2.zones))
IX = np.full(266, -1)
IX[Z] = np.arange(len(Z))
NZ = len(Z)
FIT = ("2023-09", "2023-10", "2023-11", "2023-12", "2024-01", "2024-02")
SELECT, JUDGE = ("2024-05", "2024-06"), ("2024-09", "2024-10")
STAGES = dict(fit=FIT, select=FIT + SELECT, judge=FIT + SELECT + JUDGE)
stage = "fit"                       # job 03 and job 04 raise this
PILOT = "2024-02-06"
P, I, D = ct.c_void_p, ct.c_int, ct.c_double


def ptr(x):
    """A pointer that holds on to its array, so a temporary cannot be freed before the call has read it."""
    return None if x is None else x.ctypes.data_as(P)


def calendar():
    """Study evenings by month, straight from the record's own calendar and checked against build.study."""
    import datetime as dt
    days = {m["month"]: m["days"] for m in json.loads((city2.H / "flows.json").read_text())["months"]}
    text = (Path("src/manhattan_matching/gates/build.py")).read_text()
    space = dict(dt=dt)              # only the date rule: importing build.py would need the raw files' reader
    exec(text[text.index("def study"):text.index("def month")], space)
    for m, d in days.items():
        y, k = map(int, m.split("-"))
        assert d == [str(x) for i in range(31) if (x := dt.date(y, k, 1) + dt.timedelta(i)).month == k and space["study"](x)], m
    out = dict(fit=sum((days[m] for m in FIT), []), select=sum((days[m] for m in SELECT), []), judge=sum((days[m] for m in JUDGE), []))
    assert [len(out[k]) for k in ("fit", "select", "judge")] == [66, 25, 27]
    return out


def allowed(date):
    assert date[:7] in STAGES[stage] and date[:7] not in ("2024-03", "2024-04"), f"{date} is closed at stage {stage}"


@lru_cache(1)
def empties():
    """city2.empties, summed over the fit evenings only."""
    f = json.loads((city2.H / "flows.json").read_text())
    n, seen = np.zeros((len(f["names"]), 2)), 0
    for m in f["months"]:
        if m["month"] in FIT:
            seen += len(m["days"])
            for _, g, _, out, k, *_ in m["flow"]:
                n[g, out] += k
    assert seen == 66
    return np.where(n[:, 1] > 0, np.maximum(0, 1 - n[:, 0] / np.maximum(1, n[:, 1])), 0)


city2.empties = run2.empties = empties
network = run2.network
_day, _speeds = city2.one_day, city2.speeds


def one_day(date):
    allowed(date)
    return _day(date)


def speeds(month):
    allowed(month + "-01")
    assert (city2.H / f"speeds-{month}.npy").exists()   # never fit or write a table in the shared folder
    return _speeds(month)


city2.one_day, city2.speeds = one_day, speeds


@lru_cache(1)
def zone_cost():
    assert (city2.H / "zone_cost.npy").exists()
    return np.ascontiguousarray(np.load(city2.H / "zone_cost.npy")[np.ix_(Z, Z)], float)


# ---------------------------------------------------------------- what the policies may know
def learn(dates):
    """Requests and recorded drop-offs by app and zone, pooled over the fit evenings."""
    d, r, b = (np.zeros((2, NZ), np.int64) for _ in range(3))
    for x in dates:
        assert x[:7] in FIT
        f = one_day(x)
        app, drop = f.lyft.to_numpy().astype(int), (f.t + f.w + f.dur).to_numpy()
        a = (f.go == 0).to_numpy()
        for out, i, z in ((d, a & (f.t >= FORK).to_numpy() & (f.t < FORK + 7200).to_numpy(), f.pu), (r, a & (f.t >= FORK).to_numpy() & (f.t < FORK + 900).to_numpy(), f.pu),
                          (b, (f.dest > 0).to_numpy() & (drop >= FORK) & (drop < FORK + 900), f.dest)):
            np.add.at(out, (app[i], IX[z.to_numpy()[i]]), 1)
    return d, r, b


class Policies:
    def __init__(self, f=None):
        """f: the fitted counts, handed over by the caller. Read from fit.npz only if absent."""
        f = np.load(OUT / "fit.npz") if f is None else f
        self.d, self.net = f["D"], f["R"] - f["B"]      # net is 66 times the quarter hour's shortfall
        self.share = (self.d + 1) / (self.d + 1).sum(1, keepdims=True)

    @lru_cache(64)
    def greedy(self, app, n):
        """One car at a time to the zone with the largest remaining shortfall. Whole numbers, so ties are exact."""
        left, g = self.net[app].copy(), np.zeros(NZ, np.int64)
        for _ in range(n):
            z = int(left.argmax())
            g[z] += 1
            left[z] -= 66
        return g

    def demand(self, app, n):
        w = self.d[app] + 1
        q, rem = np.divmod(n * w, w.sum())
        return top_up(q, rem, n)

    def candidate(self, app, here, alpha, r, weight):
        """Target counts for many candidates at once. here is this evening's idle cars by zone."""
        n = int(here.sum())
        alpha, r, weight = np.atleast_1d(alpha)[:, None], np.atleast_1d(r)[:, None], np.atleast_2d(weight)
        if n == 0:
            return np.zeros((len(alpha), NZ), np.int64)
        s = ((1 - alpha) * self.share[app] + alpha * self.greedy(app, n) / n) * np.exp(weight)
        x = (1 - r) * n * (s / s.sum(1, keepdims=True)) + r * here
        q = np.floor(x).astype(np.int64)
        return top_up(q, x - q, n)


def top_up(q, rem, n):
    """Give the cars lost to rounding down to the largest remainders, smaller zone first."""
    one = q.ndim == 1
    q, rem = np.atleast_2d(q).copy(), np.atleast_2d(rem)
    lack = n - q.sum(1)
    assert (lack >= 0).all() and (lack <= NZ).all()
    rank = np.empty_like(q)
    np.put_along_axis(rank, np.argsort(-rem, axis=1, kind="stable"), np.arange(NZ)[None], 1)
    q += rank < lack[:, None]
    assert (q.sum(1) == n).all() and (q >= 0).all()
    return q[0] if one else q


def draw(g):
    """One fresh candidate: how far to lean on the quarter-hour shortfall, how much to leave in place, a nudge for each app and zone."""
    alpha, r = g.random(), 0.9 * g.random()
    sigma = (0.15, 0.35, 0.65)[g.integers(3)]
    return alpha, r, np.clip(g.normal(0, sigma, (2, NZ)), -2, 2)


# ---------------------------------------------------------------- engines
A = ct.CDLL(str(HERE / "assign.so"))
A.assign_all.argtypes, A.assign_all.restype = [I] * 3 + [P] * 4, None
X = ct.CDLL(str(HERE / "exact.so"))
F = ct.CDLL(str(HERE / "exactfast.so"))
HEAD = [I] * 3 + [P] * 5
for L, more in ((X, []), (F, [P])):
    L.layouts.argtypes, L.layouts.restype = HEAD + [P] + [I] * 6 + [P] * 3 + [I] + [P] * 4 + more, None
X.state.argtypes, X.state.restype = HEAD + [I] * 2 + [P] + [I] * 2 + [P] * 12, None
X.greedy.argtypes, X.greedy.restype = HEAD + [I] * 3 + [P] + [I] + [P] * 3, None
_near = None


def tables(n):
    global _near
    if _near is None:
        assert (near.H / "near_arrive.npy").exists()
        _near = near.load(n)
    return _near


class Fork:
    """One evening frozen at 17:00, after cars due by then have come free and before anyone is matched."""

    def __init__(self, n, date, fleet=7000):
        allowed(date)
        self.n, self.date, self.fleet = n, date, fleet
        e = self.e = city2.Evening(n, date)
        self.c, self.nr = e.inputs(fleet), len(e.r)
        self.nc = len(self.c)
        self.taste, self.speed = np.ones(self.nc), np.ascontiguousarray(e.speed[:, 17], float)
        s = self.at = self.state()
        self.app = self.c[:, 5].astype(int)
        self.idle = [np.sort(s["idle"][self.app[s["idle"]] == a]).astype(np.int32) for a in (0, 1)]
        self.zone = [IX[s["cars"][j, 2].astype(int)].astype(np.int32) for j in self.idle]
        self.here = [np.bincount(z, minlength=NZ) for z in self.zone]
        self.bank = [self.kerbs(a) for a in (0, 1)]

    def head(self):
        n, e = self.n, self.e
        return self.nr, self.nc, len(n.table), ptr(n.arrive), ptr(e.road), ptr(e.r), ptr(self.c), ptr(self.taste)

    def state(self, car=None, to=None, mode=0):
        k = 0 if car is None else len(car)
        count, idle, wait = np.zeros(5, np.int32), np.zeros(self.nc, np.int32), np.zeros(self.nr, np.int32)
        when, who, cars = np.zeros(2 * self.nc, np.int32), np.zeros(2 * self.nc, np.int32), np.zeros((self.nc, 7))
        busy, log, drive = np.zeros(self.nc, np.int8), np.zeros((self.nr, 6)), np.zeros(max(1, k), np.int32)
        X.state(*self.head(), self.e.start, FORK, ptr(self.e.away), k, mode, ptr(car), ptr(to), ptr(self.speed), ptr(drive),
                *map(ptr, (count, idle, wait, when, who, cars, busy, log)))
        a, old, w, nxt, ev = count
        return dict(idle=idle[:a], old=int(old), waiting=wait[:w], next=int(nxt), when=when[:ev], who=who[:ev], cars=cars, busy=busy, log=log, drive=drive[:k])

    def kerbs(self, app):
        """A fixed list of N kerbs in every zone. Any layout sending k cars to a zone uses its first k."""
        n = len(self.idle[app])
        out = np.zeros((NZ, n, 4))
        for i, z in enumerate(Z):
            e, x = self.n.sample(np.full(n, z), np.random.default_rng([SEED, self.e.key, app, int(z), 801]))
            out[i] = np.column_stack([e, x, np.full(n, z), np.full(n, city2.group[z])])
        return np.ascontiguousarray(out.reshape(-1, 4))

    def assign(self, app, target):
        target = np.ascontiguousarray(np.atleast_2d(target), np.int32)
        n = len(self.idle[app])
        slot = np.empty((len(target), n), np.int32)
        A.assign_all(len(target), NZ, n, ptr(self.zone[app]), ptr(target), ptr(zone_cost()), ptr(slot))
        return slot

    def movers(self, slots):
        """slots: one array per app for one layout. Movers in ascending ID with their new places."""
        car = np.concatenate([self.idle[a][slots[a] >= 0] for a in (0, 1)])
        to = np.concatenate([self.bank[a][slots[a][slots[a] >= 0]] for a in (0, 1)])
        j = car.argsort()
        return car[j].astype(np.int32), to[j]

    def exact(self, layouts, mode=0, logs=False, slow=False, drive=None):
        """layouts: (car, to) pairs. Returns loss per rider, riders served, each mover's drive, and every rider's record if asked."""
        first = np.cumsum([0] + [len(c) for c, _ in layouts]).astype(np.int32)
        car = np.concatenate([c for c, _ in layouts] + [np.zeros(1, np.int32)]).astype(np.int32)
        to = np.ascontiguousarray(np.vstack([t for _, t in layouts] + [np.zeros((1, 4))]), float)
        drive = np.zeros(len(car), np.int32) if drive is None else np.append(drive, 0).astype(np.int32)
        out, log, e = np.zeros((len(layouts), 2)), np.zeros((len(layouts), self.nr, 6)) if logs else None, self.e
        more = () if slow else (ct.byref(tables(self.n)),)
        (X if slow else F).layouts(*self.head(), ptr(self.speed), e.start, FORK, e.end, e.lo, e.hi, len(layouts), ptr(first), ptr(car), ptr(to), mode, ptr(drive), ptr(out), ptr(log), ptr(e.away), *more)
        return out[:, 0] / e.score.sum(), out[:, 1].astype(int), [drive[a:b] for a, b in zip(first[:-1], first[1:])], log

    def scalar(self, layout):
        """The plain greedy rule from the fork, one pair at a time."""
        car, to = layout
        to, log = np.ascontiguousarray(to, float), np.zeros((self.nr, 6))
        X.greedy(*self.head(), self.e.start, FORK, self.e.end, ptr(self.e.away), len(car), ptr(car), ptr(to), ptr(log))
        return log


def wait(e, log):
    return np.where(log[:, 0] >= 0, log[:, 1] + log[:, 2] - e.r[:, 8], 600.0)


def baseline_targets(pol, fork):
    return dict(demand=[pol.demand(a, len(fork.idle[a])) for a in (0, 1)], greedy=[pol.greedy(a, len(fork.idle[a])) for a in (0, 1)])


def study_running():
    """The live study owns the CPU while any of its workers are up."""
    import subprocess
    return subprocess.run(["pgrep", "-f", "gates/run2.py|run2fast.py|switch.sh"], capture_output=True).returncode == 0


NONE = (np.zeros(0, np.int32), np.zeros((0, 4)))


def fitted():
    with np.load(OUT / "fit.npz", allow_pickle=False) as x:
        need(np.array_equal(x["zones"], Z) and np.array_equal(x["empties"], empties()), "fit.npz does not belong to this code")
        return {k: x[k] for k in ("D", "R", "B")}


def shared_tables():
    return [Path.home() / "uber-data/moves-v1/arrive.npy", near.H / "near_arrive.npy", near.H / "near_leave.npy"]


def identity(days, scripts, **more):
    """Everything a replay of these evenings depends on, as hashes. Any change gives another digest."""
    src = Path("src/manhattan_matching")
    code = [HERE / k for k in ("store.py", "fleet.py", "crew.py", "check.py", "exact.cpp", "exactfast.cpp", "engine.cpp", "assign.cpp", "exact.so", "exactfast.so", "assign.so", *scripts)]
    study = [src / "gates/city2.py", src / "gates/run2.py", src / "thickness/city.py", src / "thickness/curb_order.json", Path("docs/geography/zones-v1.csv"), city2.H / "moves.so", near.H / "near.py"]
    data = [city2.D / "network.npz", city2.D / "cost.npy", city2.H / "zone_cost.npy", near.H / "near.npz", *shared_tables()]
    data += [p for m in sorted({d[:7] for d in days}) for p in (city2.H / f"{m}.parquet", city2.H / f"speeds-{m}.npy")]
    for d in days:
        allowed(d)
    return dict(days=list(days), code={p.name: sha(p) for p in code}, study={str(p): sha(p) for p in study}, data={p.name: sha(p) for p in data},
                fit=sha(OUT / "fit.npz"), returns=hashlib.sha256(empties().tobytes()).hexdigest(), numpy=np.__version__, pandas=pd.__version__, **more)
