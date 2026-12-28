"""A referee for the C++ dispatch engine, written separately in Python.

It takes the engine's log for a real evening and rebuilds where every car was. It then checks that
 1. every pickup was allowed: right app, car free, rider still waiting, pickup within the limits, time correct;
 2. at sampled moments, no other assignment could have matched more riders, or the same number with less driving
    (scipy's solver decides, with its own cost matrix).
Run: python -m pytest tests, or python tests/test_dispatch.py"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import replay  # noqa: E402

FAR = 1e6


def drive(n, a, b):
    """Seconds of route cost from points a to points b, every pair. A point is (directed street, fraction along it)."""
    ea, fa, eb, fb = a[:, 0].astype(int)[:, None], a[:, 1][:, None], b[:, 0].astype(int)[None], b[:, 1][None]
    around = (1 - fa) * n.cost[ea] + n.table[n.v[ea], n.u[eb]].astype(float) + fb * n.cost[eb]
    return np.where((ea == eb) & (fa <= fb), (fb - fa) * n.cost[ea], around)


def referee(n, e, cars, log, both, samples, patience=600, reach=480, step=10):
    from scipy.optimize import linear_sum_assignment
    r, away = e.r, e.away
    asked, app, speed, ride = r[:, 8], r[:, 9], r[:, 10], r[:, 11]
    place, free, share, mine = cars[:, :3].copy(), cars[:, 4].copy(), cars[:, 6], cars[:, 5]
    sent = np.where(log[:, 0] >= 0, log[:, 1], np.inf)
    order = np.argsort(sent, kind="stable")
    order = order[np.isfinite(sent[order])]
    ticks = np.unique(sent[order])
    look = set(np.random.default_rng(1).choice(ticks, min(samples, len(ticks)), replace=False))
    at, compared = 0, 0
    for t in ticks:
        assert (t - e.start) % step == 0
        stop = at
        while stop < len(order) and sent[order[stop]] == t:
            stop += 1
        i = order[at:stop]
        j = log[i, 0].astype(int)
        assert len(set(j)) == len(j), "one car sent to two riders"
        assert (free[j] <= t).all(), "a busy car was sent"
        assert (asked[i] <= t).all() and (t - asked[i] < patience).all(), "rider was not waiting"
        assert ((app[i] == mine[j]) | (share[j] < both)).all(), "wrong app"
        assert np.array_equal(log[i, 3:5], place[j, :2]), "car was somewhere else"
        eta = 30 + np.ceil(np.array([drive(n, place[[b]], r[[a], :2])[0, 0] for a, b in zip(i, j)]) / speed[i])
        assert np.array_equal(eta, log[i, 2]), "pickup time is wrong"
        assert (eta <= reach).all() and (t - asked[i] + eta < patience).all(), "pickup too long"
        if t in look:
            waiting = np.flatnonzero((asked <= t) & (t - asked < patience) & (sent >= t))
            idle = np.flatnonzero(free <= t)
            time = 30 + np.ceil(drive(n, place[idle], r[waiting, :2]) / speed[waiting]).T
            can = (time <= reach) & (time + (t - asked[waiting])[:, None] < patience) & ((app[waiting][:, None] == mine[idle]) | (share[idle] < both))
            a, b = linear_sum_assignment(np.where(can, time, FAR))
            good = can[a, b]
            assert good.sum() == len(i), ("riders matched", int(good.sum()), len(i))
            assert time[a, b][good].sum() == eta.sum(), "less driving was possible"
            compared += 1
        stay = r[i, 6] != 0
        place[j] = np.column_stack([r[i, 4:6], np.abs(r[i, 6])])
        free[j] = np.where(stay, t + eta + ride[i] + away[i], np.inf)
        at = stop
    assert at == len(order)
    return len(order), compared


def changed(patience, reach, step, folder):
    """The study engine with other limits, built the way gates/robust.py builds it."""
    import ctypes as ct
    import re
    import subprocess
    text = (replay.SRC / "gates/robust.py").read_text()
    space = dict(subprocess=subprocess, Path=Path, H=folder, MOVES=replay.SRC / "moves/moves.cpp", ENGINE="../thickness/engine.cpp")
    source = text[text.index("def build("):text.index("def library(")].replace('"g++"', repr(replay.compiler())).replace('"-march=native", ', "")
    exec(re.sub(r"^near_table.*$", "", source, flags=re.M), space)
    return ct.CDLL(str(space["build"](patience, reach, step)))


def test_changed_limits_still_give_the_best_match():
    replay.setup()
    import run2
    n, folder = run2.network(), replay.WORK / "limits"
    folder.mkdir(exist_ok=True)
    e = run2.Evening(n, "2024-05-14")
    cars, study = e.inputs(5000), run2.lib
    try:
        for patience, reach, step in ((300, 480, 10), (900, 480, 10), (600, 360, 10), (600, 600, 10), (600, 480, 5), (600, 480, 30)):
            run2.lib = changed(patience, reach, step, folder)
            run2.lib.evening.argtypes, run2.lib.evening.restype = study.evening.argtypes, None
            log = run2.whole(n, e, cars)
            print(patience, reach, step, referee(n, e, cars, log, 0., 12, patience, reach, step), flush=True)
    finally:
        run2.lib = study


def check(date="2024-05-14", fleet=7000, samples=12):
    replay.setup()
    import run2
    n = run2.network()
    e = run2.Evening(n, date)
    cars = e.inputs(fleet)
    for both in (0., .5, 1.1):
        log = run2.whole(n, e, cars, both=both)
        pickups, compared = referee(n, e, cars, log, both, samples)
        print(f"{date}, {fleet:,} cars, share on both apps {both}: {pickups:,} pickups allowed, {compared} moments optimal", flush=True)


def test_every_pickup_is_allowed_and_sampled_moments_are_optimal():
    check()


def test_published_row_comes_back():
    replay.setup()
    saved = replay.published("2024-05-14", 7000)
    for r in replay.replay():
        assert r["served"] == saved[r["both"]].served
        assert abs(r["wait"] - saved[r["both"]].wait) < 1e-9


def bad_logs(n, e, cars, log):
    """Three ways to be wrong: a false pickup time, cars labelled with the other app, and a rider left out."""
    i = np.flatnonzero(log[:, 0] >= 0)[500]
    late = log.copy()
    late[i, 2] += 1
    yield cars, late, 0
    yield np.column_stack([cars[:, :5], 1 - cars[:, 5], cars[:, 6]]), log, 0
    left = log.copy()
    served = log[:, 0] >= 0
    left[np.flatnonzero(log[:, 1] == log[served, 1].min())[0]] = -1
    yield cars, left, 10 ** 6      # every moment


def test_the_referee_notices_a_bad_log():
    replay.setup()
    import run2
    n = run2.network()
    e = run2.Evening(n, "2024-05-14")
    cars = e.inputs(3000)
    for c, log, samples in bad_logs(n, e, cars, run2.whole(n, e, cars)):
        try:
            referee(n, e, c, log, 0., samples)
        except AssertionError:
            continue
        raise RuntimeError("a bad log passed")


if __name__ == "__main__":
    check()
