"""One evening built from the record: riders, cars that arrive with a passenger, and measured returns."""
import datetime as dt
import json
import os
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "thickness"))
from city import Network, areas, group, seed, zones, D  # noqa: E402

H = Path.home() / "uber-data/gates-v1"
ZERO = dt.date(2024, 1, 1)


def flows():
    return json.loads((H / "flows.json").read_text())


def evenings():
    return [d for m in flows()["months"] for d in m["days"]]


def month(m):
    t = pd.read_parquet(H / f"{m}.parquet")
    t["d"] = t.d.astype(str).str[:10]
    return t


def one_day(date):
    """Only this evening's trips, in file order. Holding whole months in 14 workers filled the memory."""
    return pd.read_parquet(H / f"{date[:7]}.parquet", filters=[("d", "==", dt.date.fromisoformat(date))])


@lru_cache(1)
def empties():
    """Share of cars leaving by each gate that must come back empty for the fleet to end the day where it began."""
    f = flows()
    n = np.zeros((len(f["names"]), 2))
    for m in f["months"]:
        for _, g, _, out, k, *_ in m["flow"]:
            n[g, out] += k
    return np.where(n[:, 1] > 0, np.maximum(0, 1 - n[:, 0] / np.maximum(1, n[:, 1])), 0)


def zone_cost(n):
    path = H / "zone_cost.npy"
    if not path.exists():
        rng = np.random.default_rng(seed)
        cost = np.zeros((266, 266))
        zs = list(zones)
        for z in zones:
            dest = np.repeat(zs, 512)
            (ea, fa), (eb, fb) = n.sample(np.full(len(dest), z), rng), n.sample(dest, rng)
            x = np.where((ea == eb) & (fa <= fb), (fb - fa) * n.cost[ea], (1 - fa) * n.cost[ea] + n.table[n.v[ea], n.u[eb]] + fb * n.cost[eb])
            cost[z, zs] = np.median(x.reshape(-1, 512), axis=1)
        np.save(path, cost)
    return np.load(path)


@lru_cache(3)
def speeds(m):
    """The study's own speed fit, on that month's evenings: weighted median of route cost over recorded duration."""
    path = H / f"speeds-{m}.npy"
    if path.exists():
        return np.load(path)
    t = month(m)
    t = t[(t.pu > 0) & (t.dest > 0) & (t.mi > 0) & ~t.special].copy()
    t["h"] = t.t // 3600
    t = t.groupby(["pu", "dest", "h"]).agg(dur=("dur", "median"), n=("dur", "size")).reset_index()
    cost = np.load(H / "zone_cost.npy")
    out = np.zeros((len(areas), 24))
    for (g, h), f in t.groupby([group[t.pu], "h"]):
        x = cost[f.pu, f.dest] / f.dur.to_numpy()
        j = x.argsort()
        w = f.n.to_numpy()[j].cumsum()
        out[g, h] = x[j[np.searchsorted(w, w[-1] / 2)]]
    part = H / f"speeds-{m}.{os.getpid()}.npy"
    np.save(part, out)
    part.rename(path)
    return out


class Evening:
    """Riders 16:00 to 19:30, counted 17:00 to 19:00. back: 'measured' or 'old' (half return after an hour, half never)."""

    def __init__(self, n, date, back="measured"):
        self.date = date
        self.day = (dt.date.fromisoformat(date) - ZERO).days
        self.key = self.day + 1000
        self.lo, self.hi = 61200, 68400
        self.start, self.end = 57600, 70200
        f = one_day(date)
        rng = lambda k: np.random.default_rng([seed, self.key, k])  # noqa: E731

        def points(z, k):
            e, x = n.sample(z, rng(k))
            return np.column_stack([e, x, z, group[z]])

        self.road = np.ascontiguousarray(np.column_stack([n.u, n.v, n.cost]), dtype=float)
        drop = f.t + f.w + f.dur
        a = f[(f.t >= self.start) & (f.t < self.end) & (f.go == 0)]
        inn = f[(f.go > 0) & (drop >= self.start) & (drop <= self.end + 600)]
        z, gate = a.pu.to_numpy(), a.gd.to_numpy()
        dest, away = a.dest.to_numpy().copy(), np.zeros(len(a))
        p, u, r = empties(), rng(3).random(len(a)), rng(9)
        for g in np.unique(gate[gate > 0]):
            i = np.flatnonzero(gate == g)
            if back == "old":
                dest[i] = np.where(u[i] < .5, z[i], 0)
                away[i] = 3600
                continue
            pool = f[(f.go == g) & (f.t >= self.start) & (f.t < self.end)]
            if len(pool) >= 20:      # a recorded trip the other way gives the drive time and where it came ashore
                q = r.integers(0, len(pool), len(i))
                to, mins = pool.dest.to_numpy()[q], pool.dur.to_numpy()[q]
            else:                    # nobody may be picked up there: same drive back to where it left
                to, mins = z[i], a.dur.to_numpy()[i]
            dest[i], away[i] = np.where(u[i] < p[g], to, 0), mins
        self.gate, self.away = gate, np.ascontiguousarray(away, float)
        pick = points(z, 1)
        stop = points(np.where(dest > 0, dest, z), 2)
        stop[:, 2] = dest
        self.speed = speeds(date[:7])
        self.r = np.ascontiguousarray(np.column_stack([pick, stop, a.t, a.lyft.astype(int), self.speed[group[z], a.t // 3600], a.dur, a.id]), dtype=float)
        self.wait, self.miles, self.pay = a.w.to_numpy(), a.mi.to_numpy(), a.pay.to_numpy()
        self.score = (self.r[:, 8] >= self.lo) & (self.r[:, 8] < self.hi)
        recent = f.dest[(drop >= self.start - 1800) & (drop < self.start) & (f.dest > 0)].to_numpy()
        share = float(a.lyft.mean())

        def cars(zone, t, app, k):
            return np.ascontiguousarray(np.column_stack([points(zone, k), t, app, rng(k + 1).random(len(zone))]), dtype=float)

        first = rng(4).choice(recent, 20000)
        self.initial = cars(first, np.full(20000, self.start), rng(5).random(20000) < share, 6)
        self.inbound = cars(inn.dest.to_numpy(), drop[inn.index].to_numpy(), inn.lyft.astype(int).to_numpy(), 8)
        self.from_gate = inn.go.to_numpy()

    def inputs(self, fleet):
        return np.vstack([self.initial[:fleet], self.inbound])
