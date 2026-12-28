"""Recorded Fridays: trips, speeds, return shares, and the evening that plays outside the policy (city2.Evening with this study's clocks)."""
import datetime as dt
import json
import warnings
from functools import lru_cache

import numpy as np
import pandas as pd

from build_fridays import DATA
from rules import CALENDAR, END, HI, LO, SEED, START, STOP, TARGET, allowed, key
from store import OUT, digest

COLUMNS = ["id", "t", "w", "dur", "mi", "lyft", "go", "gd", "pu", "dest", "special"]


def read_day(date):
    """One Friday's trips in file order. Every read of trip data passes through here."""
    allowed(date)
    f = pd.read_parquet(DATA / f"{date[:7]}.parquet", columns=COLUMNS + ["d"], filters=[("d", "==", dt.date.fromisoformat(date))])
    if not len(f) or not (np.diff(f.t.to_numpy()) >= 0).all():
        raise ValueError(f"{date}: no trips, or trips out of order")
    return f


def notes():
    """What the builder recorded about each fit month."""
    out = [json.loads((DATA / f"{m}.json").read_text()) for m in sorted({d[:7] for d in CALENDAR})]
    if sum((m["days"] for m in out), []) != CALENDAR:
        raise ValueError("the Friday files do not hold the calendar in rules.py")
    return out


class Day:
    """One Friday as plain arrays. go and gd are gates, 0 for Manhattan. pu and dest are zones, 0 outside."""

    def __init__(self, date, f=None):
        f = read_day(date) if f is None else f
        self.date = date
        for k in ("t", "w", "dur", "go", "gd", "pu", "dest"):
            setattr(self, k, f[k].to_numpy().astype(np.int32))
        self.id, self.mi, self.app, self.special = f["id"].to_numpy(), f.mi.to_numpy(), f.lyft.to_numpy().astype(np.int32), f.special.to_numpy().astype(bool)
        self.drop = self.t + self.w + self.dur

    def recent(self, t, city):
        """Requests and recorded drop-offs in the half hour before t, by app and zone."""
        out = np.zeros((2, 2, city.NZ))
        a = (self.go == 0) & (self.t >= t - 1800) & (self.t < t)
        b = (self.dest > 0) & (self.drop >= t - 1800) & (self.drop < t)
        np.add.at(out[0], (self.app[a], city.IX[self.pu[a]]), 1)
        np.add.at(out[1], (self.app[b], city.IX[self.dest[b]]), 1)
        return out

    def target_counts(self, city):
        """D: requests 19:00 to 21:00. R and B: requests and drop-offs 19:00 to 19:15."""
        out = np.zeros((3, 2, city.NZ), np.int64)
        for k, i, z in ((0, (self.go == 0) & (self.t >= TARGET) & (self.t < HI), self.pu), (1, (self.go == 0) & (self.t >= TARGET) & (self.t < TARGET + 900), self.pu),
                        (2, (self.dest > 0) & (self.drop >= TARGET) & (self.drop < TARGET + 900), self.dest)):
            np.add.at(out[k], (self.app[i], city.IX[z[i]]), 1)
        return out


def shares(flows, dates):
    """city2.empties over the given Fridays: the share of cars leaving by each gate that must come back empty."""
    use, n = set(dates), np.zeros((10, 2))
    for d, g, _, out, k, *_ in flows:
        if d in use:
            n[g, out] += k
    return np.where(n[:, 1] > 0, np.maximum(0, 1 - n[:, 0] / np.maximum(1, n[:, 1])), 0)


def returns(day, rows, p, u, r):
    """Where and how long after the trip each car is free again: destination zone (0 if it never returns) and extra seconds. As in city2.Evening."""
    gate, z = day.gd[rows], day.pu[rows]
    dest, away = day.dest[rows].copy(), np.zeros(len(rows), np.int64)
    for g in np.unique(gate[gate > 0]):
        i = np.flatnonzero(gate == g)
        pool = np.flatnonzero((day.go == g) & (day.t >= START) & (day.t < END))
        if len(pool) >= 20:
            q = pool[r.integers(0, len(pool), len(i))]
            to, secs = day.dest[q], day.dur[q]
        else:
            to, secs = z[i], day.dur[rows[i]]
        dest[i], away[i] = np.where(u[i] < p[g], to, 0), secs
    return dest, away


def fit_speeds(day_list, city, least=1):
    """city2.speeds: weighted median of street cost over recorded duration, by pickup area and hour. NaN under `least` trips."""
    t = pd.concat([pd.DataFrame(dict(pu=d.pu, dest=d.dest, h=d.t // 3600, dur=d.dur))[(d.pu > 0) & (d.dest > 0) & (d.mi > 0) & ~d.special] for d in day_list])
    t = t.groupby(["pu", "dest", "h"]).agg(dur=("dur", "median"), n=("dur", "size")).reset_index()
    out = np.full((city.areas, 24), np.nan)
    for (g, h), f in t.groupby([city.group[t.pu], "h"]):
        x = city.zone_cost[f.pu, f.dest] / f.dur.to_numpy()
        j = x.argsort()
        w = f.n.to_numpy()[j].cumsum()
        if w[-1] >= least:
            out[g, h] = x[j[np.searchsorted(w, w[-1] / 2)]]
    return out


class Evening:
    """The evening outside the policy, 16:00 to 21:30. Same draws, in the same order, as city2.Evening."""

    def __init__(self, city, day, speed, p):
        self.date, self.key, self.speed = day.date, key(day.date), speed
        rng = lambda k: np.random.default_rng([SEED, self.key, k])  # noqa: E731
        a = np.flatnonzero((day.t >= START) & (day.t < END) & (day.go == 0))
        inn = np.flatnonzero((day.go > 0) & (day.drop >= START) & (day.drop <= END + 600))
        z = day.pu[a]
        dest, away = returns(day, a, p, rng(3).random(len(a)), rng(9))
        pick, stop = city.points(z, rng(1)), city.points(np.where(dest > 0, dest, z), rng(2))
        stop[:, 2] = dest
        self.away = away.astype(float)
        self.r = np.ascontiguousarray(np.column_stack([pick, stop, day.t[a], day.app[a], speed[city.group[z], day.t[a] // 3600], day.dur[a], day.id[a]]), dtype=float)
        recent = day.dest[(day.drop >= START - 1800) & (day.drop < START) & (day.dest > 0)]
        share = float(day.app[a].mean())

        def cars(zone, t, app, k):
            return np.ascontiguousarray(np.column_stack([city.points(zone, rng(k)), t, app, rng(k + 1).random(len(zone))]), dtype=float)

        most = max(20000, city.fleet)
        self.initial = cars(rng(4).choice(recent, most), np.full(most, START), rng(5).random(most) < share, 6)
        self.inbound = cars(day.dest[inn], day.drop[inn], day.app[inn], 8)
        self.c = np.vstack([self.initial[:city.fleet], self.inbound])
        if not np.isfinite(self.r).all() or (self.r[:, 10] <= 0).any():
            raise ValueError(f"{day.date}: a rider has no speed")


class Records:
    """Everything fitted from the Fridays, held once per process."""

    def __init__(self, city, tag):
        self.city, self.flows = city, sum((m["flow"] for m in notes()), [])
        f = np.load(OUT / "fit.npz", allow_pickle=False)
        if str(f["tag"]) != tag:
            raise ValueError("fit.npz was made from other inputs. Run the fit stage again.")
        self.counts, self.day_speed, self.month_speed, self.months = f["counts"], f["day_speed_gaps"], f["month_speed_gaps"], f["months"].tolist()
        self.tag = tag

    @lru_cache(None)
    def day(self, date):
        return Day(date)

    def evening(self, date, day=None):
        return Evening(self.city, day or self.day(date), self.month_speed[self.months.index(allowed(date))], shares(self.flows, CALENDAR))


class History:
    """What the policy knows from the other fit Fridays when it plans for `date`. The date itself is never in here."""

    def __init__(self, rec, date):
        self.city, self.date = rec.city, date
        self.dates = [d for d in CALENDAR if d != date]
        rows = [CALENDAR.index(d) for d in self.dates]
        self.p = shares(rec.flows, self.dates)
        self.counts = rec.counts[rows].sum(0)
        speed = rec.day_speed[rows]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)          # hours outside the study have no trips at all
            self.speed = np.where(np.isnan(speed), np.nanmedian(speed, axis=0)[None], speed)
        hours = slice(LO // 3600, STOP // 3600 + 1)
        if not (self.speed[:, :, hours] > 0).all():
            raise ValueError(f"no speed for some area and hour without {date}")
        self.days = [rec.day(d) for d in self.dates]
        # Past trips by pickup zone and hour, sorted by how long the car was gone, with one return draw each.
        z, h, gone, dest = [], [], [], []
        for d in self.days:
            a = np.flatnonzero((d.go == 0) & (d.t >= START) & (d.t < END))
            to, away = returns(d, a, self.p, np.random.default_rng([SEED, key(d.date), key(date), 31]).random(len(a)), np.random.default_rng([SEED, key(d.date), key(date), 32]))
            z.append(self.city.IX[d.pu[a]]); h.append(d.t[a] // 3600); dest.append(to); gone.append(np.where(to > 0, d.dur[a] + away, 10**8))
        z, h, gone, dest = map(np.concatenate, (z, h, gone, dest))
        self.pools = []
        for name in (z * 100 + h, z * 100, 0 * z):              # same zone and hour, then same zone, then anywhere
            o = np.lexsort((gone, name))
            self.pools.append((name[o].astype(np.int64) * 10**9 + gone[o], dest[o].astype(np.int16), gone[o].astype(np.int32)))

    def trips(self, zone, begin, least, rng):
        """A past trip for each car or rider: destination (0 if it never returned) and seconds until free. Longer than `least`."""
        z, h, u = self.city.IX[zone].astype(np.int64), np.clip(begin // 3600, START // 3600, (END - 1) // 3600), rng.random(len(zone))
        dest, gone, left = np.zeros(len(zone), np.int64), np.full(len(zone), 10**8), np.ones(len(zone), bool)
        for (order, to, secs), name in zip(self.pools, (z * 100 + h, z * 100, 0 * z)):
            a = np.searchsorted(order, name * 10**9 + least, side="right")
            b = np.searchsorted(order, name * 10**9 + 10**9 - 1, side="right")
            i = np.flatnonzero(left & (b > a))
            q = a[i] + (u[i] * (b[i] - a[i])).astype(np.int64)
            dest[i], gone[i], left[i] = to[q], secs[q], False
        return dest, gone


def fit(city):
    """Counts and speeds of every fit Friday. Returns arrays for fit.npz."""
    days = [Day(d) for d in CALENDAR]
    months = sorted({d[:7] for d in CALENDAR})
    late = {d.date: dict(trips=len(d.t), last_request=int(d.t.max()), arrivals_due_after_2100=int(((d.go > 0) & (d.drop >= HI) & (d.drop < END + 600)).sum()),
                         return_pool={int(g): int(((d.go == g) & (d.t >= START) & (d.t < END)).sum()) for g in range(1, 10)}, requests_2100_2130=int(((d.go == 0) & (d.t >= HI) & (d.t < END)).sum())) for d in days}
    if any(v["requests_2100_2130"] == 0 or v["arrivals_due_after_2100"] == 0 for v in late.values()):
        raise ValueError("a Friday has no late trips: check the time window")
    return dict(counts=np.array([d.target_counts(city) for d in days]), day_speed_gaps=np.array([fit_speeds([d], city, city.least) for d in days]),
                month_speed_gaps=np.array([fit_speeds([d for d in days if d.date[:7] == m], city) for m in months]), months=np.array(months), dates=np.array(CALENDAR)), late


def data_tag(city):
    return digest([m["tag"] for m in notes()], [m["sha"] for m in notes()], city.identity())
