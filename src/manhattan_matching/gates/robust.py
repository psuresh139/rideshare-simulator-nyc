"""How fragile is the headline? docs/planning/ROBUST_PROTOCOL.md. From the gates folder: python robust.py gate | seeds | limits | starts | low | extra | fitted | judge"""
import ctypes as ct
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from time import monotonic

import numpy as np
import pandas as pd

HOME = Path.home()
H, R, V = HOME / "uber-data/robust-v1", Path("reports/robust"), HOME / "uber-data/gates-v1"
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "experiments/tenx"))
import run2fast  # noqa: E402

run2, near = run2fast.run2, run2fast.near
import city2  # noqa: E402

SEED = city2.seed
MOVES, ENGINE = Path("src/manhattan_matching/moves/moves.cpp"), "../thickness/engine.cpp"
BASE = dict(patience=600, reach=480, step=10)
LIMITS = [("patience", 300), ("patience", 900), ("reach", 360), ("reach", 600), ("step", 5), ("step", 30)]
near_table = memo = None


def build(patience, reach, step):
    """The study engine with three constants changed. Every replacement must hit exactly the places expected."""
    out = H / f"engine-{patience}-{reach}-{step}.so"
    if out.exists():
        return out
    # The matcher's price for leaving a rider unmatched must exceed the longest pickup, so it moves with the reach.
    matcher = (MOVES.parent / ENGINE).read_text()
    assert matcher.count("(481+") == 1
    head = H / f"matcher-{reach}.h"
    head.write_text(matcher.replace("(481+", f"({reach + 1}+"))
    s = MOVES.read_text()
    assert s.count(ENGINE) == 1
    s = s.replace(ENGINE, str(head.resolve()))
    for a, b, k in (("t+=10)", f"t+={step})", 1), ("time>=600;", f"time>={patience};", 1), ("eta+age>=600;", f"eta+age>={patience};", 1),
                    ("eta<=480&&age+eta<600)", f"eta<={reach}&&age+eta<{patience})", 1), ("end+610", f"end+{patience + 10}", 5)):
        assert s.count(a) == k, (a, s.count(a))
        s = s.replace(a, b)
    src = out.with_suffix(".cpp")
    src.write_text(s)
    subprocess.run(["g++", "-std=c++17", "-O3", "-march=native", "-ffp-contract=off", "-shared", "-fPIC", str(src), "-o", str(out)], check=True)
    return out


def library(limits):
    """limits None: the fast engine. Otherwise the study engine with those constants."""
    global near_table, memo
    if limits is None:
        if memo is None:
            near_table = near.load(run2.network())
            memo = run2fast.memo
            memo.evening.restype, memo.evening.argtypes = None, STUDY + [ct.c_void_p]

        class Fast:
            fast = True
            evening = staticmethod(lambda *a: memo.evening(*a, ct.byref(near_table)))
        return Fast
    lib = ct.CDLL(str(build(**limits)))
    lib.evening.restype, lib.evening.argtypes = None, STUDY
    return lib


STUDY = list(run2.lib.evening.argtypes)


def places(n, e, date, kind, seed):
    """Another guess about where the first cars wait: where people ask, or the same number in every area."""
    f = city2.one_day(date)
    rng = np.random.default_rng([seed, e.key, 404])
    if kind == "asked":
        zone = rng.choice(f.pu[(f.t >= e.start - 1800) & (f.t < e.start) & (f.pu > 0)].to_numpy(), len(e.initial))
    else:
        zone = rng.choice(np.array(sorted(city2.zones)), len(e.initial))
    edge, x = n.sample(zone, rng)
    e.initial[:, 0:4] = np.column_stack([edge, x, zone, city2.group[zone]])


def work(task):
    fleet, date, k, start, limits, both = task
    n = run2.network()
    city2.seed = SEED + 1000 * k
    e = run2.Evening(n, date)
    if start != "ended":
        places(n, e, date, start, city2.seed)
    run2.lib = library(limits)
    c = e.inputs(fleet)
    return [dict(date=date, fleet=fleet, seed=k, start=start, **(limits or BASE), both=b, **run2.summary(e, c, run2.whole(n, e, c, both=b), fleet)) for b in both]


def campaign(name, tasks, workers=14):
    H.mkdir(parents=True, exist_ok=True)
    for t in {json.dumps(t[4]) for t in tasks if t[4]}:
        build(**json.loads(t))
    near.load(run2.network())
    tic, rows = monotonic(), []
    with ProcessPoolExecutor(workers) as pool:
        for i, f in enumerate(as_completed([pool.submit(work, t) for t in tasks]), 1):
            rows += f.result()
            if i % 100 == 0:
                print(name, i, "of", len(tasks), round(monotonic() - tic), "s", flush=True)
    x = pd.DataFrame(rows).sort_values(["patience", "reach", "step", "start", "seed", "fleet", "date", "both"], kind="stable")
    x.to_csv(H / f"{name}.part", index=False)
    os.rename(H / f"{name}.part", H / f"{name}.csv")
    print(name, len(x), "rows", round(monotonic() - tic), "s", flush=True)


def same(x, what):
    """Every number the main study saved for these evenings must come back exactly."""
    old = pd.read_csv(V / "rules.csv")
    old = old[old.back == "measured"]
    m = x.merge(old, on=["date", "fleet", "both"], suffixes=("", "_old"))
    assert len(m) == len(x), (len(m), len(x))
    cols = [c for c in old if c not in ("date", "fleet", "both", "back")]
    for c in cols:
        assert np.allclose(m[c], m[c + "_old"], rtol=1e-12, atol=1e-9), (what, c)
    print("same as the main study:", what, len(x), "evenings by", len(cols), "columns", flush=True)


def gate():
    """Before anything else: with nothing changed, both engines must reproduce the main study."""
    dates = ["2023-09-14", "2023-12-06", "2024-02-06", "2024-05-14", "2024-06-11", "2024-10-09", "2024-01-24"]
    for what, limits in (("fast engine", None), ("rebuilt engine", BASE)):
        with ProcessPoolExecutor(14) as pool:
            build(**BASE)
            near.load(run2.network())
            rows = sum(pool.map(work, [(f, d, 0, "ended", limits, (0., .5, 1.1)) for f in (7000, 10000) for d in dates]), [])
        same(pd.DataFrame(rows), what)


def gain(x):
    p = x.pivot_table(index="date", columns="both", values="served")
    new = p[[not "2024-01" <= d < "2024-03" for d in p.index]]
    v = (new[1.1] - new[0.]).to_numpy(float)
    b = v[np.random.default_rng(271224).integers(0, len(v), (10_000, len(v)))].mean(1)
    return dict(rides=float(v.mean()), interval=[float(q) for q in np.percentile(b, [2.5, 97.5])], evenings=len(v), worse=int((v <= 0).sum()), served=float(new[0.].mean()))


def fitted():
    """The multiple of 1,000 whose simulated median pickup is nearest the recorded one on the 94 evenings, all five draws."""
    s = pd.concat([pd.read_csv(f) for f in sorted(H.glob("seeds*.csv"))])
    s = s[(s.both == 0) & ~s.date.between("2024-01", "2024-03")]
    q = s.groupby("fleet")[["pickup_median", "recorded_median"]].mean()
    return int((q.pickup_median - q.recorded_median).abs().idxmin())


def judge():
    R.mkdir(parents=True, exist_ok=True)
    s = pd.concat([pd.read_csv(f) for f in sorted(H.glob("seeds*.csv"))])
    l, w = (pd.concat([pd.read_csv(f) for f in sorted(H.glob(f"{k}*.csv"))]) for k in ("limits", "starts"))
    same(s[(s.seed == 0) & s.fleet.isin([7000, 9000, 10000])], "all evenings, first draw")
    out = dict(fleets={}, limits=[], starts=[], fit={})
    fresh = lambda x: x[[not "2024-01" <= d < "2024-03" for d in x.date]]  # noqa: E731
    for f, x in s.groupby("fleet"):
        by = [gain(y) for _, y in x.groupby("seed")]
        avg = x.groupby(["date", "both"], as_index=False).served.mean()
        q = fresh(x[x.both == 0])
        out["fleets"][int(f)] = dict(gain(avg), seeds=[round(b["rides"], 1) for b in by], low=min(b["interval"][0] for b in by))
        out["fit"][int(f)] = {c: float(q[c].mean()) for c in ("pickup_median", "recorded_median", "pickup_p90", "recorded_p90", "utilization")} | dict(served_share=float(q.served.sum() / q.riders.sum()))
    for (p, r, t, f), x in l.groupby(["patience", "reach", "step", "fleet"]):
        out["limits"].append(dict(patience=int(p), reach=int(r), step=int(t), fleet=int(f), **gain(x)))
    for (k, f), x in w.groupby(["start", "fleet"]):
        out["starts"].append(dict(start=k, fleet=int(f), **gain(x)))
    every = [*out["fleets"].values(), *out["limits"], *out["starts"]]
    out["verdict"] = "held" if all(v["interval"][0] > 0 for v in every) else "not held"
    at7 = [v for v in [out["fleets"].get(7000), *[v for v in out["limits"] + out["starts"] if v["fleet"] == 7000]]]
    out["range7000"] = [min(v["rides"] for v in at7), max(v["rides"] for v in at7)]
    out["fitted"] = fitted()
    mine = [v for v in [out["fleets"].get(out["fitted"]), *[v for v in out["limits"] + out["starts"] if v["fleet"] == out["fitted"]]]]
    out["range_fitted"] = [min(v["rides"] for v in mine), max(v["rides"] for v in mine)]
    (R / "results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == "__main__":
    H.mkdir(parents=True, exist_ok=True)
    days, what = run2.evenings(), sys.argv[1]
    if what == "seeds":
        campaign("seeds", [(f, d, k, "ended", None, (0., .5, 1.1)) for f in range(5000, 11000, 1000) for k in range(5) for d in days])
    elif what == "fitted":
        print(fitted())
    elif what == "extra":      # the same changes at the fitted size, when it is neither 7,000 nor 10,000
        f = fitted()
        campaign(f"limits-{f}", [(f, d, 0, "ended", BASE | {k: v}, (0., 1.1)) for k, v in LIMITS for d in days])
        campaign(f"starts-{f}", [(f, d, 0, s, None, (0., 1.1)) for s in ("asked", "even") for d in days])
    elif what == "low":        # the fit landed on the smallest size tried, so look below it
        campaign("seeds-low", [(f, d, k, "ended", None, (0., .5, 1.1)) for f in (2000, 3000, 4000) for k in range(5) for d in days])
    elif what == "starts":
        campaign("starts", [(f, d, 0, s, None, (0., 1.1)) for f in (7000, 10000) for s in ("asked", "even") for d in days])
    elif what == "limits":
        campaign("limits", [(f, d, 0, "ended", BASE | {k: v}, (0., 1.1)) for f in (7000, 10000) for k, v in LIMITS for d in days])
    else:
        dict(gate=gate, judge=judge)[what]()
