"""The batched greedy model on the card, with the time limits of the plan."""
import fcntl
import subprocess
import threading
from fleet import *

G = ct.CDLL(str(HERE / "greedy.so"))
G.gpu_open.argtypes = [I, I, P, P, P]
G.gpu_evening.argtypes = [I] + [P] * 5 + [I] + [P] * 7
G.gpu_run.argtypes = [I, P, P, I, P, P, P]
G.gpu_drop.argtypes, G.gpu_memory.argtypes = [I], [P]
TICKS = 961
ASK = np.dtype([("head", "f8"), ("speed", "f8"), ("frac", "f8"), ("w", "f8"), ("hf", "f4"), ("u", "i4"), ("home", "i4"), ("edge", "i4"), ("time", "i4"), ("ride", "i4"), ("dest", "i4"), ("id", "i4")])
assert ASK.itemsize == 64
CAPS = {"01": 15, "02": 85, "03": 10}


LEDGER = HOME / "out/gpu_minutes.json"       # one ledger, rehearsals and rechecks included


def spent():
    p = LEDGER
    return json.loads(p.read_text()) if p.exists() else {}


class Card:
    """Holds the shared lock, counts every second it is held, watches temperature and memory, and stops at the job's cap."""

    def __init__(self, job, note=""):
        self.job, self.note, self.hot, self.peak, self.used, self.off = job, note, 0, 0, 0, False

    def __enter__(self):
        self.f = open(Path.home() / "lab/gpu.lock", "a")
        fcntl.flock(self.f, fcntl.LOCK_EX)
        self.t = time.monotonic()
        s = spent()
        self.before, self.total = s.get(self.job, 0), sum(s.values())
        self.watch = threading.Thread(target=self.look, daemon=True)
        self.watch.start()
        return self

    def look(self):
        turn = 0
        while not self.off:
            r = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split(",")
            if len(r) == 2:
                self.hot, self.peak = max(self.hot, int(r[0])), max(self.peak, int(r[1]))
            if self.hot > 83 or self.before + self.minutes() > CAPS[self.job] or self.total + self.minutes() > 110:
                print("GPU STOP", self.hot, "C", round(self.before + self.minutes(), 2), "min", flush=True)
                self.save()
                os._exit(3)
            turn += 1
            if turn % 5 == 0:
                self.save()                  # a power cut loses ten seconds of the count at most
            time.sleep(2)

    def minutes(self):
        return (time.monotonic() - self.t) / 60

    def save(self):
        s = spent()
        s[self.job] = self.before + self.minutes()
        save_text(LEDGER, json.dumps(s))

    def __exit__(self, *a):
        self.off = True
        self.watch.join()
        self.save()
        Report().add("gpu", job=self.job, note=self.note, minutes=round(self.minutes(), 3), hottest_c=self.hot, memory_mib=self.peak, failed=str(a[1]) if a[1] else None)
        G.gpu_drop(1)
        fcntl.flock(self.f, fcntl.LOCK_UN)


_open = False


def start(n):
    """Travel tables: once per process."""
    global _open
    if not _open:
        k = tables(n).keep
        low = k["arrive_low"]
        order = np.argsort(low, axis=1, kind="stable").astype(np.uint8)
        near_first = np.ascontiguousarray(np.take_along_axis(low, order.astype(int), 1), np.float32)
        code = G.gpu_open(low.shape[0], low.shape[1], ptr(k["arrive"]), ptr(near_first), ptr(order))
        need(code == 0, "the card refused the travel tables")
        _open = True


class Batch:
    """One evening on the card."""

    def __init__(self, f):
        start(f.n)
        self.f = f
        e, s, idmap = f.e, f.at, tables(f.n).keep["id"]
        assert np.array_equal(e.r[:, 8:9] % 1, np.zeros((f.nr, 1))) and not (e.away % 1).any() and not (e.r[:, 11] % 1).any()
        where = np.vstack([s["cars"][:, :2], f.bank[0][:, :2], f.bank[1][:, :2], e.r[:, 4:6]])
        edge, frac = where[:, 0].astype(np.int32), np.ascontiguousarray(where[:, 1])
        tail = (1 - frac) * e.road[edge, 2]
        v = idmap[e.road[edge, 1].astype(int)].astype(np.int32)
        self.offset = [f.nc, f.nc + len(f.bank[0])]
        dest0 = self.offset[1] + len(f.bank[1])
        r = e.r
        open_ = s["waiting"][(s["log"][s["waiting"], 0] < 0) & (FORK - r[s["waiting"], 8] < 600)]
        todo = np.concatenate([open_, np.arange(s["next"], f.nr)])
        size, keep = [], []
        for a in (0, 1):
            cars = np.flatnonzero(f.app == a)
            local = np.full(f.nc, -1)
            local[cars] = np.arange(len(cars))
            i = todo[r[todo, 9] == a]
            ask = np.zeros(len(i), ASK)
            pe = r[i, 0].astype(int)
            ask["head"] = r[i, 1] * e.road[pe, 2]
            ask["hf"], ask["speed"], ask["frac"], ask["w"] = ask["head"], r[i, 10], r[i, 1], e.road[pe, 2]
            ask["u"], ask["home"], ask["edge"] = idmap[e.road[pe, 0].astype(int)], idmap[e.road[pe, 1].astype(int)] >> 6, pe
            ask["time"], ask["ride"], ask["id"] = r[i, 8], r[i, 11] + e.away[i], i
            ask["dest"] = np.where(r[i, 6] != 0, dest0 + i, -1)
            seen = np.searchsorted(r[i, 8], FORK + 10 * np.arange(TICKS), side="right").astype(np.int32)
            head, nxt = np.full(TICKS, -1, np.int32), np.full(len(cars), -1, np.int32)
            for w, j in zip(s["when"].tolist(), s["who"].tolist()):
                k = (w - FORK + 9) // 10
                assert k > 0
                if f.app[j] == a and k < TICKS:
                    nxt[local[j]] = head[k]
                    head[k] = local[j]
            assert (np.diff(r[i, 8]) >= 0).all()
            size += [len(cars), len(i), len(f.idle[a])]
            keep.append((ask, seen, head, nxt, cars.astype(np.int32), local[f.idle[a]].astype(np.int32)))
        self.cars = [k[4] for k in keep]
        pair = lambda q: (P * 2)(ptr(keep[0][q]), ptr(keep[1][q]))  # noqa: E731
        coarse, sizes, sides = tail.astype(np.float32), np.array(size, np.int32), [pair(q) for q in range(6)]      # named, so they outlive the call
        code = G.gpu_evening(len(edge), ptr(v), ptr(edge), ptr(tail), ptr(frac), ptr(coarse), f.nr, ptr(sizes), *sides)
        need(code == 0, "the card refused the evening")
        self.keep, self.riders, self.longest = keep, int(e.score.sum()), D(0)

    def run(self, slots, trace=False, slice_=30):
        """slots: per app, layouts x idle cars. Returns loss per rider, riders served, car comparisons, and each rider's (car, tick, eta) if asked."""
        f = self.f
        at = [np.ascontiguousarray(np.where(slots[a] < 0, f.idle[a][None], self.offset[a] + slots[a]), np.int32) for a in (0, 1)]
        n = len(at[0])
        out, tr = np.zeros((n, 4), np.int64), np.empty((n, f.nr, 2), np.int32) if trace else None
        code = G.gpu_run(n, ptr(at[0]), ptr(at[1]), slice_, ptr(out), ptr(tr), ct.byref(self.longest))
        need(code == 0, "the card failed during a run")
        return (out[:, 0] + 600 * (self.riders - out[:, 1])) / self.riders, out[:, 1], out[:, 2], tr

    def log(self, tr):
        """A trace in the form the CPU engines use: car, dispatch, eta. Riders matched before the fork keep their record."""
        f = self.f
        out = f.at["log"][:, :3].copy()
        i = np.flatnonzero(tr[:, 0] >= 0)
        a = f.e.r[i, 9].astype(int)
        out[i, 0] = np.where(a == 0, self.cars[0][np.minimum(tr[i, 0], len(self.cars[0]) - 1)], self.cars[1][np.minimum(tr[i, 0], len(self.cars[1]) - 1)])
        out[i, 1], out[i, 2] = FORK + 10 * (tr[i, 1] >> 10), tr[i, 1] & 1023
        return out
