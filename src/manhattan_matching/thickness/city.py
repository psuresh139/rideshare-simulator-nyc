"""Paired input builder adapted from split, with a private engine and cache."""

from pathlib import Path
import csv, json
import ctypes as ct
import hashlib
import numpy as np

D = Path.home() / "uber-data/split-v1"
H = Path.home() / "uber-data/thickness-v1"
R = Path("reports/thickness/data")
seed = 271224
zones = {
    int(x["zone_id"]): x
    for x in csv.DictReader(open("docs/geography/zones-v1.csv"))
    if x["eligible"] == "True"
}
areas = sorted(set(x["reporting_group"] for x in zones.values()))
group = np.full(266, -1, int)
for z in zones:
    group[z] = areas.index(zones[z]["reporting_group"])
dev = [i for i in range(8, 32) if i % 7 in (1, 2, 3)]
confirm = [i for i in range(36, 60) if i % 7 in (1, 2, 3)]
assert len(dev) == len(confirm) == 12


def trips(days, columns=None):
    assert days and 0 <= min(days) <= max(days) <= 59
    import pyarrow.parquet as pq

    return (
        pq.read_table(
            D / "trips.parquet", filters=[("dayid", "in", days)], columns=columns, use_threads=False
        )
        .to_pandas()
        .sort_values(["dayid", "t", "id"], ignore_index=True)
    )


class Network:
    def __init__(self):
        self.__dict__.update(dict(np.load(D / "network.npz")))
        self.table = np.load(D / "cost.npy", mmap_mode="r")
        self.parts = {}
        # Freeze the original ARM NumPy 1.26 tie order of two-way curbs.
        ix = np.arange(len(self.s))
        flips = np.array(json.loads(Path(__file__).with_name("curb_order.json").read_text()))
        assert np.all(self.s[flips] == self.s[flips + 1]) and np.all(np.diff(self.s) >= 0)
        ix[flips], ix[flips + 1] = ix[flips + 1], ix[flips]
        for z in zones:
            p = self.pieces[self.pieces[:, 0] == z]
            sid = p[:, 1].astype(int)
            first = ix[np.searchsorted(self.s[ix], sid)]
            last = ix[np.searchsorted(self.s[ix], sid, side="right") - 1]
            self.parts[z] = (p[:, 4].cumsum(), first, last, p[:, 2], p[:, 3])

    def sample(self, zs, rng, cluster=False):
        zs = np.asarray(zs)
        n = len(zs)
        rand = rng.random((3, n))
        edge = np.zeros(n, np.int32)
        frac = np.zeros(n)
        for z in np.unique(zs):
            if z == 0:
                continue
            j = np.flatnonzero(zs == z)
            c, f, l, a, b = self.parts[z]
            x = rand[0, j]
            if cluster:
                x = (np.floor(x * 4) + 0.5) / 4
            k = np.searchsorted(c, x * c[-1])
            edge[j] = np.where(rand[1, j] < 0.5, f[k], l[k])
            y = a[k] + rand[2, j] * (b[k] - a[k])
            frac[j] = np.where(self.d[edge[j]] == 1, y, 1 - y)
        return edge, frac

    def point(self, A):
        import shapely as sh

        if not hasattr(self, "lines"):
            self.lines = np.array(
                [sh.LineString(x) for x in json.loads((D / "lines.json").read_text())]
            )
        i, x = A
        return sh.get_coordinates(
            sh.line_interpolate_point(
                self.lines[self.s[i]], np.where(self.d[i] == 1, x, 1 - x), normalized=True
            )
        )


lib = ct.CDLL(str(H / "engine.so"))
ptr = ct.c_void_p
lib.run.argtypes = (
    [ct.c_int] * 3 + [ptr] * 5 + [ct.c_int] * 3 + [ct.c_double] + [ct.c_int] * 3 + [ptr, ptr]
)
lib.run.restype = None


def digest(*args):
    h = hashlib.sha256()
    for a in args:
        h.update(a.tobytes())
    return h.hexdigest()


class Day:
    def __init__(
        self, n, f, day, h=17, hours=2, warm=1, sd=seed, cluster=False, share=0.25279697268838436
    ):
        self.day = day
        self.h = h
        self.sd = sd
        self.lo = h * 3600
        self.hi = self.lo + hours * 3600
        self.start = self.lo - warm * 3600
        self.end = self.hi + 1800
        self.road = np.ascontiguousarray(np.column_stack([n.u, n.v, n.cost]), dtype=float)
        self.table = n.table
        rng = lambda key: np.random.default_rng([sd, day, key])

        def points(z, key):
            e, x = n.sample(z, rng(key), cluster)
            return np.column_stack([e, x, z, group[z]])

        drop = f.t + f.w + f.dur
        a = f[(f.t >= self.start) & (f.t < self.end) & (f.pu > 0)]
        z = a.pu.to_numpy()
        dest = a.dest.to_numpy()
        pickup = points(z, 1)
        stop = points(np.where(dest > 0, dest, z), 2)
        stop[:, 2] = np.where(dest > 0, dest, np.where(rng(3).random(len(z)) < 0.5, -z, 0))
        speed = np.load(D / "speed.npy")[group[z], a.t // 3600]
        self.r = np.ascontiguousarray(
            np.column_stack([pickup, stop, a.t, a.lyft.astype(int), speed, a.dur, a.id]),
            dtype=float,
        )
        assert len(np.unique(self.r[:, 12])) == len(a)
        self.score = (self.r[:, 8] >= self.lo) & (self.r[:, 8] < self.hi)
        self.dest = dest
        self.miles = a.mi.to_numpy()
        recent = f.dest[(drop >= self.start - 1800) & (drop < self.start) & (f.dest > 0)].to_numpy()
        initial = rng(4).choice(recent, 20000)

        def cars(zone, t, app, k):
            return np.ascontiguousarray(
                np.column_stack([points(zone, k), t, app, rng(k + 1).random(len(zone))]),
                dtype=float,
            )

        self.initial = cars(
            initial, np.full(len(initial), self.start), rng(5).random(len(initial)) < share, 6
        )
        j = (f.pu == 0) & (drop >= self.start) & (drop <= self.end + 600)
        self.inbound = cars(f.dest[j].to_numpy(), drop[j], f.lyft[j].astype(int), 8)

    def inputs(self, fleet):
        return np.vstack([self.initial[:fleet], self.inbound])

    def run(self, cars, arm=0, multi=None, batch=10, access=30, speed=1, delay=60):
        c = cars.copy()
        r = self.r.copy()
        r[:, 10] *= speed
        if multi is None:
            multi = 0.5 if arm in (2, 3) else 0.0
        log = np.full((len(r), 6), -1.0)
        stats = np.zeros(4, np.int64)
        lib.run(
            len(r),
            len(c),
            len(self.table),
            self.table.ctypes.data,
            self.road.ctypes.data,
            r.ctypes.data,
            c.ctypes.data,
            log.ctypes.data,
            arm,
            batch,
            access,
            multi,
            delay * 60,
            self.start,
            self.end,
            stats.ctypes.data,
            None,
        )
        return log, stats
