"""The batched rollout on the card. pack() runs in the CPU workers. Batch and Card run in the one process that holds the card.
Every array handed to C is held in a named variable until the call returns."""
import ctypes as ct
import fcntl
import json
import os
import subprocess
import threading
import time
from pathlib import Path

import numpy as np

from engines import I, P, ptr, whole
from policy import World, in_world
from rules import STOP, TARGET
from store import HERE, OUT, note, save_json

ASK = np.dtype([("head", "f8"), ("speed", "f8"), ("frac", "f8"), ("w", "f8"), ("hf", "f4"), ("u", "i4"), ("home", "i4"), ("edge", "i4"), ("time", "i4"), ("ride", "i4"), ("dest", "i4"), ("id", "i4")])
if ASK.itemsize != 64:
    raise RuntimeError("rider layout differs from rollout.cu")
HOT = 83
LL = ct.c_longlong


def places(city, at):
    """Points as the card wants them: arrival corner, street, zone, street left, share of the street."""
    edge = at[:, 0].astype(np.int32)
    tail = (1 - at[:, 1]) * city.road[edge, 2]
    return dict(v=city.near["id"][city.road[edge, 1].astype(int)].astype(np.int32), edge=edge, zone=np.maximum(0, city.IX[at[:, 2].astype(int)]).astype(np.int32), tail=tail,
                frac=np.array(at[:, 1]), tailf=tail.astype(np.float32))


def pack(city, w):
    """One future as compact arrays, numbered from zero. Batch shifts them into the shared pools."""
    r, c, nc = w.r, w.c, len(w.c)
    if (r[:, 8:9] % 1).any() or (w.away % 1).any() or (r[:, 11] % 1).any() or (c[:, 4] % 1).any() or (np.diff(r[:, 8]) < 0).any() or (w.t - r[:, 8] >= 600).any():
        raise ValueError("times must be whole seconds, riders in order and none already expired")
    ticks, size, sides = (STOP - w.t) // 10, [], []
    ident = city.near["id"]
    for a in (0, 1):
        cars, i = np.flatnonzero(c[:, 5] == a), np.flatnonzero(r[:, 9] == a)
        ask, pe = np.zeros(len(i), ASK), r[i, 0].astype(int)
        ask["head"] = r[i, 1] * city.road[pe, 2]
        ask["hf"], ask["speed"], ask["frac"], ask["w"] = ask["head"], r[i, 10], r[i, 1], city.road[pe, 2]
        ask["u"], ask["home"], ask["edge"] = ident[city.road[pe, 0].astype(int)], ident[city.road[pe, 1].astype(int)] >> 6, pe
        ask["time"], ask["ride"], ask["id"] = r[i, 8], r[i, 11] + w.away[i], i
        ask["dest"] = np.where(r[i, 6] != 0, nc + i, -1)
        seen = np.searchsorted(r[i, 8], w.t + 10 * np.arange(ticks), side="right").astype(np.int32)
        when = c[cars, 4].astype(np.int64)
        idle = np.flatnonzero(when <= w.t)
        head, nxt = np.full(ticks, -1, np.int32), np.full(len(cars), -1, np.int32)
        tick = (when - w.t + 9) // 10
        for j in np.flatnonzero((when > w.t) & (tick < ticks)).tolist():
            nxt[j], head[tick[j]] = head[tick[j]], j
        size += [len(cars), len(i), len(idle)]
        sides.append(dict(ask=ask, seen=seen, head=head, next=nxt, spot=cars.astype(np.int32), car=idle.astype(np.int32), cars=cars.astype(np.int32)))
    stop = r[:, 4:8].copy()
    return dict(t=w.t, ticks=ticks, size=size, sides=sides, places=places(city, np.vstack([c[:, :4], stop])), scored=int(w.scored().sum()), riders=len(r), fleet=nc,
                w=World(w.t, c, np.zeros((0, 13)), np.zeros(0), w.speed, w.car, w.source))          # what orders() needs, without the riders


def orders(p, city, move):
    """After p has joined a batch. Per app, for each idle car in turn: its place (>= 0 is a place of this future, -1-k is kerb k of the move) and the tick it is there."""
    w = p["w"]
    car, to = in_world(w, move)
    r, at = city.road, w.c[car, :4]
    x, y = at[:, 0].astype(int), to[:, 0].astype(int)
    same = (x == y) & (at[:, 1] <= to[:, 1])
    far = np.where(same, (to[:, 1] - at[:, 1]) * r[x, 2], (1 - at[:, 1]) * r[x, 2] + np.array([city.arrive[int(r[b, 0]), int(r[a, 1])] for a, b in zip(x, y)], float) + to[:, 1] * r[y, 2])
    drive = np.ceil(far / w.speed[to[:, 3].astype(int)]).astype(np.int64)
    out = []
    for a in (0, 1):
        idle = p["sides"][a]["cars"][p["sides"][a]["idle"]]
        place, tick = idle.astype(np.int32), np.zeros(len(idle), np.int32)
        k = np.flatnonzero(w.c[car, 5] == a)
        i = np.searchsorted(idle, car[k])
        if len(k) and ((i >= len(idle)).any() or (idle[np.minimum(i, len(idle) - 1)] != car[k]).any()):
            raise ValueError("a mover is not an idle car")
        place[i], tick[i] = -1 - k, (drive[k] + 9) // 10
        out.append((place, tick))
    return out, drive


class Batch:
    """Several futures in shared pools. Made on the host without the card, then upload() needs the card. The packs' arrays are moved, not copied:
    a pack belongs to one batch and is used once. run() takes (future, orders, first kerb) for each rollout."""

    def __init__(self, packs, room):
        self.packs = packs
        start = np.cumsum([0] + [p["riders"] + p["fleet"] for p in packs])
        self.start, self.total, self.room = start, int(start[-1]), room
        world, at = np.zeros((len(packs), 17), np.int32), dict(ask=0, tick=0, cars=0, car=0)
        for i, p in enumerate(packs):
            world[i, :3] = p["t"], p["ticks"], (TARGET - p["t"]) // 10
            world[i, 3:9] = p["size"]
            for a, s in enumerate(p["sides"]):
                world[i, 9 + 4 * a:13 + 4 * a] = at["ask"], at["tick"], at["cars"], at["car"]
                s["ask"]["dest"][s["ask"]["dest"] >= 0] += start[i]
                s["spot"] += np.int32(start[i])
                s["id"], s["idle"] = s["ask"]["id"].copy(), s["car"].copy()             # kept: log() and orders() need them
                at["ask"] += len(s["ask"])
                at["tick"] += p["ticks"]
                at["cars"] += len(s["next"])
                at["car"] += len(s["car"])
        if self.total + room >= 2**31 or at["ask"] >= 2**31:
            raise ValueError("too many futures in one batch")

        def move(parts, k):
            """Join one kind of array and let go of each piece as soon as it is copied."""
            out, n = np.empty(sum(len(x[k]) for x in parts), parts[0][k].dtype), 0
            for x in parts:
                piece = x.pop(k)
                out[n:n + len(piece)] = piece
                n += len(piece)
            return out
        sides, spots = [s for p in packs for s in p["sides"]], [p["places"] for p in packs]
        self.world, self.size = world, np.array([len(packs), at["ask"], at["tick"], at["cars"], at["car"], self.total, room], np.int64)
        self.pools = [move(sides, k) for k in ("ask", "seen", "head", "next", "spot", "car")] + [move(spots, k) for k in ("v", "edge", "zone", "tail", "frac", "tailf")]
        self.longest = ct.c_double(0)

    def upload(self, card):
        self.G = card.G
        size, world, pools = self.size, self.world, self.pools
        code = self.G.gpu_worlds(ptr(size), ptr(world), *[ptr(x) for x in pools])
        if code:
            raise RuntimeError(f"gpu_worlds failed with code {code}")
        self.pools = None                               # the card has its own copy now
        return self

    def kerbs(self, city, to):
        """Write the places that moves will use. Kerb k of the batch then has number k."""
        if len(to) > self.room:
            raise ValueError("no room for the kerbs")
        p = places(city, to)
        v, edge, zone, tail, frac, tailf = (p[k] for k in ("v", "edge", "zone", "tail", "frac", "tailf"))
        code = self.G.gpu_places(self.total, len(to), ptr(v), ptr(edge), ptr(zone), ptr(tail), ptr(frac), ptr(tailf))
        if code:
            raise RuntimeError(f"gpu_places failed with code {code}")

    def run(self, jobs, trace=False, slice_=30):
        """Returns summed wait (600 for a miss), riders served, free cars at 19:00 by app and zone, comparisons, and rider records if asked."""
        roll, to, when, at = np.zeros((len(jobs), 3), np.int32), [], [], 0
        for i, (world, order, base) in enumerate(jobs):
            roll[i, 0] = world
            for a, (place, tick) in enumerate(order):
                roll[i, 1 + a] = at
                to.append(np.where(place >= 0, place + self.start[world], self.total + base - 1 - place))
                when.append(tick)
                at += len(place)
        to, when = whole(np.concatenate(to), np.int32), whole(np.concatenate(when), np.int32)
        n, stride = len(jobs), max(p["riders"] for p in self.packs)
        out, free, tr = np.zeros((n, 4), np.int64), np.zeros((n, 2, 64), np.int32), np.zeros((n, stride, 2), np.int32) if trace else None
        code = self.G.gpu_run(n, ptr(roll), len(to), ptr(to), ptr(when), slice_, ptr(out), ptr(free), ptr(tr), stride, ct.byref(self.longest))
        if code:
            raise RuntimeError(f"gpu_run failed with code {code}")
        scored = np.array([self.packs[j[0]]["scored"] for j in jobs])
        return out[:, 0] + 600 * (scored - out[:, 1]), out[:, 1], free, out[:, 2], tr

    def log(self, world, tr):
        """A trace in the scalar rollout's form: car, second, pickup seconds."""
        p = self.packs[world]
        tr = tr[:p["riders"]]
        out = np.full((p["riders"], 3), -1, np.int32)
        for s in p["sides"]:
            i = s["id"]
            i = i[tr[i, 0] >= 0]
            out[i] = np.column_stack([s["cars"][tr[i, 0]], p["t"] + 10 * (tr[i, 1] >> 10), tr[i, 1] & 1023])
        return out


class Card:
    """The shared card. Each `with` block holds the lock, counts every second it is held, and stops above 83 C."""

    def __init__(self, city):
        self.G = G = ct.CDLL(os.environ.get("STEER_GPU_LIB", str(HERE / "rollout.so")))
        G.gpu_open.argtypes, G.gpu_worlds.argtypes, G.gpu_places.argtypes = [I, I, P, P, P], [P] * 14, [LL, LL] + [P] * 6
        G.gpu_run.argtypes, G.gpu_drop.argtypes, G.gpu_memory.argtypes = [I, P, LL, P, P, I, P, P, P, I, P], [I], [P]
        self.city, self.ledger, self.hot, self.peak, self.opened = city, OUT / "gpu_minutes.json", 0, 0, False
        self.lock = Path(os.environ.get("STEER_LOCKS", Path.home() / "lab")) / "gpu.lock"
        self.used = json.loads(self.ledger.read_text())["minutes"] if self.ledger.exists() else 0.

    def __enter__(self):
        self.f = open(self.lock, "a")
        fcntl.flock(self.f, fcntl.LOCK_EX)
        self.t, self.off, self.before = time.monotonic(), threading.Event(), self.used
        self.watch = threading.Thread(target=self.look, daemon=True)
        self.watch.start()
        if not self.opened:
            k = self.city.near
            low = k["arrive_low"]
            order = np.ascontiguousarray(np.argsort(low, axis=1, kind="stable"), np.uint8)
            near_first = np.ascontiguousarray(np.take_along_axis(low, order.astype(int), 1), np.float32)
            table = k["arrive"]
            code = self.G.gpu_open(low.shape[0], low.shape[1], ptr(table), ptr(near_first), ptr(order))
            if code:
                raise RuntimeError(f"gpu_open failed with code {code}")
            self.opened = True
        return self

    def look(self):
        turn = 0
        while not self.off.is_set():
            try:
                x = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split(",")
                self.hot, self.peak = max(self.hot, int(x[0])), max(self.peak, int(x[1]))
            except (OSError, ValueError, IndexError):
                pass
            self.used = self.before + (time.monotonic() - self.t) / 60
            if self.hot > HOT:
                print("GPU STOP", self.hot, "C", round(self.used, 2), "minutes", flush=True)
                save_json(self.ledger, dict(minutes=self.used))
                os._exit(3)
            turn += 1
            if turn % 5 == 0:
                save_json(self.ledger, dict(minutes=self.used))
            self.off.wait(2)

    def __exit__(self, *a):
        self.off.set()
        self.watch.join()
        self.used = self.before + (time.monotonic() - self.t) / 60
        save_json(self.ledger, dict(minutes=self.used))
        self.G.gpu_drop(0)
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()

    def close(self, stage, **k):
        self.G.gpu_drop(1)
        self.opened = False
        note(stage, gpu_minutes_total=round(self.used, 3), hottest_c=self.hot, memory_mib=self.peak, **k)
