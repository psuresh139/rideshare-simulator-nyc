"""The gates studies at the fleet that fits recorded pickup times (GATES_PROTOCOL.md, amendments 2 and 3).
Same jobs, engine and frozen analysis as at 10,000 cars. Only the folders differ.
From the gates folder: python matched.py run <study> | verify | best | judge"""
import json
import os
import sys
from pathlib import Path

HOME = Path.home()
FLEET = int(os.environ.get("GATES_FLEET", 7000))
H = HOME / f"uber-data/gates-{FLEET}"
R = Path(f"reports/gates/data{FLEET}")


def engine():
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "experiments/tenx"))
    import run2fast
    run2fast.run2.R = R    # the chosen moves are read from here
    return run2fast, run2fast.run2


def run(study):
    fast, run2 = engine()
    part = H / "part"
    part.mkdir(exist_ok=True)
    run2.H, run2.work = part, fast.work
    run2.campaign(study, [FLEET], run2.evenings(), workers=14)
    lines = open(part / f"{study}.csv").read().splitlines()
    assert len({x.split(",")[0] for x in lines[1:]}) == 118
    assert not (H / f"{study}.csv").exists()
    os.rename(part / f"{study}.csv", H / f"{study}.csv")


def verify():
    """Every twentieth real job on one new evening, original engine against fast engine, every byte."""
    import numpy as np
    fast, run2 = engine()
    n = run2.network()
    date = "2024-05-14"
    e = run2.Evening(n, date)
    jobs = [j for s in ("arrivals", "move") for j in run2.plan(s, date)[::20]]
    slow = run2.replay(n, e, FLEET, jobs)
    fast.table = fast.near.load(n)
    run2.lib = fast.Lib
    quick = run2.replay(n, e, FLEET, jobs)
    assert all(np.asarray(a).tobytes() == np.asarray(b).tobytes() for a, b in zip(slow, quick)), "DIFFERENT"
    print("identical", len(jobs), "jobs", flush=True)


def analysis():
    import analyze2
    analyze2.H, analyze2.R = H, R
    return analyze2


def judge():
    a = analysis()
    out = {k: getattr(a, k)() for k in ("g1", "g3", "g4", "g5")}
    (R / "results.json").write_text(json.dumps(out, default=float))
    for k, v in out.items():
        print(k, json.dumps({x: y for x, y in v.items() if x not in ("areas", "bins", "table")}, default=float), "\n")


if __name__ == "__main__":
    R.mkdir(parents=True, exist_ok=True)
    H.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "run":
        run(sys.argv[2])
    else:
        dict(verify=verify, best=lambda: analysis().best(), judge=judge)[sys.argv[1]]()
