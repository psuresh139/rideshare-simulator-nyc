"""An invented town: 18 x 18 street corners, six zones, 45 cars. Offers the same names as box.Box. Also writes invented raw trip files."""
import datetime as dt

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from box import City  # noqa: E402
from rules import CALENDAR, FIT  # noqa: E402

SIDE, IDS = 18, (4, 13, 43, 79, 161, 236)
OUTSIDE = {1: "EWR", 7: "Queens", 33: "Brooklyn", 132: "Queens", 138: "Queens"}


class Town(City):
    fleet, least = 45, 10

    def __init__(self):
        rng, n = np.random.default_rng(7), SIDE * SIDE
        at = np.arange(n).reshape(SIDE, SIDE)
        pairs = np.vstack([np.column_stack([a.ravel(), b.ravel()]) for a, b in ((at[:, :-1], at[:, 1:]), (at[:, 1:], at[:, :-1]), (at[:-1], at[1:]), (at[1:], at[:-1]))])
        cost = rng.uniform(80, 200, len(pairs))
        self.road = np.ascontiguousarray(np.column_stack([pairs, cost]), float)
        from scipy.sparse import csr_matrix
        from scipy.sparse.csgraph import dijkstra
        table = dijkstra(csr_matrix((cost, (pairs[:, 0], pairs[:, 1])), (n, n))).astype(np.float32)      # leave x arrive
        self.arrive = np.ascontiguousarray(table.T)
        xy = np.column_stack(np.divmod(np.arange(n), SIDE)).astype(float)
        self.near = self.neighbourhoods(table, xy)
        self.zones = {z: None for z in IDS}
        self.group, self.areas = np.full(266, -1), 3
        zone_of = np.array(IDS)[(xy[:, 0] // 6).astype(int) * 2 + (xy[:, 1] // 9).astype(int)]
        for k, z in enumerate(IDS):
            self.group[z] = k // 2
        self.streets = {z: np.flatnonzero(zone_of[pairs[:, 0]] == z) for z in IDS}
        self.zone_cost = np.zeros((266, 266))
        for a in IDS:
            for b in IDS:
                self.zone_cost[a, b] = np.median(table[np.ix_(zone_of == a, zone_of == b)]) + 100
        self.finish()

    def neighbourhoods(self, table, xy):
        """As in step 1's near.py, kept in memory."""
        def split(i):
            if len(i) <= 64:
                return [i]
            x = xy[i]
            i = i[np.argsort(x[:, np.ptp(x, axis=0).argmax()], kind="stable")]
            h = (len(i) // 64 + 1) // 2 * 64
            return split(i[:h]) + split(i[h:])
        old = np.concatenate(split(np.arange(len(xy))))
        new = np.empty(len(old), np.int32)
        new[old] = np.arange(len(old))
        leave = np.ascontiguousarray(table[old][:, old])
        cut = np.arange(0, len(old), 64)
        return dict(id=new, leave=leave, arrive=np.ascontiguousarray(leave.T), arrive_low=np.ascontiguousarray(np.minimum.reduceat(leave.T, cut, axis=1)), leave_low=np.ascontiguousarray(np.minimum.reduceat(leave, cut, axis=1)))

    def sample(self, zones, rng):
        zones = np.asarray(zones)
        u = rng.random((3, len(zones)))
        edge = np.zeros(len(zones), np.int32)
        for z in np.unique(zones):
            j = np.flatnonzero(zones == z)
            s = self.streets[int(z)]
            edge[j] = s[(u[0, j] * len(s)).astype(int)]
        return edge, u[2]

    def identity(self):
        return "invented town 1"


def write_zones(path):
    rows = ["zone_id,zone_name,borough,eligible,exclusion_reason,reporting_group"] + [f"{z},z{z},Manhattan,True,,g{k // 2}" for k, z in enumerate(IDS)]
    rows += [f"{z},z{z},{b},False,outside," for z, b in OUTSIDE.items()] + ["264,none,Unknown,False,," , "265,none,N/A,False,,"]
    Path(path).write_text("\n".join(rows) + "\n")


def write_raw(folder, per_day=1700):
    """Six invented monthly files in the public record's column layout, with rows that every filter must drop."""
    import pandas as pd
    Path(folder).mkdir(parents=True, exist_ok=True)
    town = Town()
    for m in FIT:
        y, k = map(int, m.split("-"))
        days = [dt.date(y, k, 1) + dt.timedelta(i) for i in range(31) if (dt.date(y, k, 1) + dt.timedelta(i)).month == k]
        out = []
        for d in days:
            busy = str(d) in CALENDAR
            if not busy and d.day > 6:                         # a few other days, to be left out by the calendar
                continue
            n = per_day if busy else 40
            rng = np.random.default_rng([d.toordinal(), 5])
            t = np.sort(np.where(rng.random(n) < .1, rng.uniform(0, 86000, n), rng.uniform(43000, 80000, n))).astype(int)
            inside = np.array(IDS)
            heavy = np.array([1, 2, 4, 3, 1, 1.]) / 12
            pu, do = rng.choice(inside, n, p=heavy), rng.choice(inside, n, p=heavy[::-1])
            u = rng.random(n)
            out_z = rng.choice(list(OUTSIDE) + [265], n)
            pu, do = np.where(u < .12, out_z, pu), np.where((u > .12) & (u < .26), out_z, do)
            both = u > .995                                    # neither end in town
            pu, do = np.where(both, 33, pu), np.where(both, 7, do)
            wait = rng.integers(60, 500, n)
            far = np.array([town.zone_cost[a, b] if a in IDS and b in IDS else 6000 for a, b in zip(pu, do)])
            dur = (far / rng.uniform(3, 5, n) + 120).astype(int)
            wait[rng.random(n) < .01] = -300                   # booked ahead
            dur[rng.random(n) < .01] = 0
            day0 = pd.Timestamp(d)
            ask = day0 + pd.to_timedelta(t, unit="s")
            yes = lambda p: np.where(rng.random(n) < p, "Y", "N")  # noqa: E731
            out.append(pd.DataFrame(dict(hvfhs_license_num=rng.choice(["HV0003", "HV0005", "HV0004"], n, p=[.7, .28, .02]), request_datetime=ask, pickup_datetime=ask + pd.to_timedelta(wait, unit="s"),
                                         dropoff_datetime=ask + pd.to_timedelta(wait + dur, unit="s"), PULocationID=pu, DOLocationID=do, trip_miles=far / 1600, driver_pay=dur / 60., shared_match_flag=yes(.02), shared_request_flag=yes(.03),
                                         wav_request_flag=yes(.01), access_a_ride_flag=yes(.0), wav_match_flag=yes(.01))))
        pd.concat(out).to_parquet(Path(folder) / f"{m}.parquet", index=False)
