"""The CPU engines: the study's exact matcher, its fast copy, and the plain scalar rollout.
Every array handed to C is held in a named variable until the call returns."""
import ctypes as ct
import os

import numpy as np

from rules import HI, LO, START, STOP, TARGET
from store import HERE

LIB = os.environ.get("STEER_LIB", str(HERE))
P, I, D = ct.c_void_p, ct.c_int, ct.c_double


def ptr(x):
    return None if x is None else x.ctypes.data


def whole(x, kind):
    return np.ascontiguousarray(x, kind)


X = ct.CDLL(f"{LIB}/states.so")
S = ct.CDLL(f"{LIB}/rollout_cpu.so")
F = ct.CDLL(f"{LIB}/exactfast.so") if os.path.exists(f"{LIB}/exactfast.so") else None      # needs AVX2, so not on the Mac
HEAD = [I] * 3 + [P] * 5
for L, more in ((X, []), (F, [P])):
    if L is not None:
        L.layouts.argtypes, L.layouts.restype = HEAD + [P] + [I] * 6 + [P] * 3 + [I] + [P] * 4 + more, None
        L.evening.argtypes, L.evening.restype = HEAD + [D] * 2 + [I] * 3 + [P] * 2 + more, None
X.played.argtypes, X.played.restype = HEAD + [I] * 2 + [P] + [I] + [P] * 5 + [I] + [P] * 6, None
S.rollout.argtypes, S.rollout.restype = [I] * 3 + [P] * 6 + [I] * 6 + [P] * 3 + [I] + [P] * 4, I


def played(city, e, t, orders=()):
    """The exact evening frozen at t. orders: (when, cars, places) given earlier. Returns the state and each order's drive times."""
    nr, nc, taste = len(e.r), len(e.c), np.ones(len(e.c))
    when = whole([o[0] for o in orders] or [0], np.int32)
    first = whole(np.cumsum([0] + [len(o[1]) for o in orders]), np.int32)
    car = whole(np.concatenate([o[1] for o in orders] + [np.zeros(1)]), np.int32)
    to = whole(np.vstack([o[2] for o in orders] + [np.zeros((1, 4))]), float)
    speed = whole([e.speed[:, o[0] // 3600] for o in orders] or [np.ones(city.areas)], float)
    drive, count, idle = np.zeros(len(car), np.int32), np.zeros(1, np.int32), np.zeros(nc, np.int32)
    busy, cars, log = np.zeros(nc, np.int8), np.zeros((nc, 7)), np.zeros((nr, 6))
    X.played(nr, nc, len(city.arrive), ptr(city.arrive), ptr(city.road), ptr(e.r), ptr(e.c), ptr(taste), START, t, ptr(e.away), len(orders), ptr(when), ptr(first), ptr(car), ptr(to), ptr(speed),
             city.areas, ptr(drive), ptr(count), ptr(idle), ptr(busy), ptr(cars), ptr(log))
    return dict(idle=idle[:count[0]], busy=busy, cars=cars, log=log), [drive[a:b] for a, b in zip(first[:-1], first[1:])]


def exact(city, w, moves, logs=False, fast=None):
    """One future under each set of moves, exact matcher. Returns summed capped wait, riders served, and every rider's record if asked."""
    fast = F is not None if fast is None else fast
    if fast and F is None:
        raise RuntimeError("exactfast.so is not built")
    nr, nc, taste, n = len(w.r), len(w.c), np.ones(len(w.c)), len(moves)
    first = whole(np.cumsum([0] + [len(m[0]) for m in moves]), np.int32)
    car = whole(np.concatenate([m[0] for m in moves] + [np.zeros(1)]), np.int32)
    to = whole(np.vstack([m[1] for m in moves] + [np.zeros((1, 4))]), float)
    drive, out, log = np.zeros(len(car), np.int32), np.zeros((n, 2)), np.zeros((n, nr, 6)) if logs else None
    near = city.near_struct
    (F if fast else X).layouts(nr, nc, len(city.arrive), ptr(city.arrive), ptr(city.road), ptr(w.r), ptr(w.c), ptr(taste), ptr(w.speed), w.t, w.t, STOP - 610, LO, HI, n, ptr(first), ptr(car), ptr(to),
                               1, ptr(drive), ptr(out), ptr(log), ptr(w.away), *((ct.byref(near),) if fast else ()))
    return out[:, 0], out[:, 1].astype(int), log


def untouched(city, w):
    """The study engine's own whole-evening entry point on this future. It knows nothing about moves."""
    log, taste = np.zeros((len(w.r), 6)), np.ones(len(w.c))
    X.evening(len(w.r), len(w.c), len(city.arrive), ptr(city.arrive), ptr(city.road), ptr(w.r), ptr(w.c), ptr(taste), 0., 0., 0, w.t, STOP - 610, ptr(log), ptr(w.away))
    return log


def scalar(city, w, move, lib=None):
    """One future under one set of moves, plain greedy rule. Returns summed wait, riders served, rider records (car, second, pickup), cars free at 19:00, drives."""
    out, log, free = np.zeros(2), np.zeros((len(w.r), 3), np.int32), np.zeros((2, city.NZ), np.int32)
    car, to = whole(move[0], np.int32), whole(move[1], float)
    drive = np.zeros(max(1, len(car)), np.int32)
    bad = (lib or S).rollout(len(w.r), len(w.c), len(city.arrive), ptr(city.arrive), ptr(city.road), ptr(w.r), ptr(w.c), ptr(w.away), ptr(w.speed), w.t, STOP, LO, HI, TARGET, len(car), ptr(car), ptr(to),
                             ptr(city.IX), city.NZ, ptr(out), ptr(log), ptr(free), ptr(drive))
    if bad:
        raise ValueError("a mover is not an idle car" if bad == 1 else "movers are not in ascending order")
    return out[0], int(out[1]), log, free, drive[:len(car)]
