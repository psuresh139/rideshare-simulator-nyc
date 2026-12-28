"""Replay one real evening on this computer and compare it with the published row.
    python replay.py                      14 May 2024, 7,000 starting cars
    python replay.py 2024-10-09 10000     another evening or fleet size
Three evenings are included: 2023-12-06, 2024-05-14, 2024-10-09. Needs a C++ compiler."""
import gzip
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK, INPUTS = ROOT / ".work", ROOT / "inputs"
DATA = WORK / "uber-data"
SRC = ROOT / "src/manhattan_matching"
ROADS = "da1fb40c1068ccebcd4c465abd9f3397e39ce08246f522cb16a5a54cfb747c0b"   # the travel table used in every published run


def compiler():
    found = os.environ.get("CXX") or shutil.which("g++") or shutil.which("clang++")
    if not found:
        sys.exit("No C++ compiler found. Install g++ or clang++, or set CXX.")
    return found


def travel_table():
    """Shortest drive between every pair of 6,387 street corners, from the street network."""
    import numpy as np
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra
    n = np.load(INPUTS / "network.npz")
    u, v, w, k = n["u"], n["v"], n["cost"], len(n["xy"])
    order = np.argsort(w)
    j = order[np.unique((u * k + v)[order], return_index=True)[1]]
    graph = csr_matrix((w[j], (u[j], v[j])), shape=(k, k))
    table = np.empty((k, k), np.float32)
    for i in range(0, k, 200):
        table[i:i + 200] = dijkstra(graph, indices=np.arange(i, min(i + 200, k)))
    return table


def copy(a, b):
    """Copy unless the same bytes are there already, so a file another program is reading is never rewritten."""
    if not b.exists() or a.read_bytes() != b.read_bytes():
        shutil.copy(a, b.with_name(b.name + ".new"))
        os.replace(b.with_name(b.name + ".new"), b)


def setup():
    """Lay the inputs out the way the study code expects them, inside .work."""
    import fcntl
    WORK.mkdir(exist_ok=True)
    with open(WORK / "lock", "w") as lock:      # two programs starting at once must not write the same files
        fcntl.flock(lock, fcntl.LOCK_EX)
        prepare()
    os.environ["HOME"] = str(WORK)
    os.chdir(ROOT)
    sys.path.insert(0, str(SRC / "gates"))


def prepare():
    import numpy as np
    for d in ("split-v1", "moves-v1", "gates-v1", "thickness-v1"):
        (DATA / d).mkdir(parents=True, exist_ok=True)
    copy(INPUTS / "network.npz", DATA / "split-v1/network.npz")
    for f in INPUTS.glob("speeds-*.npy"):
        copy(f, DATA / "gates-v1" / f.name)
    for f in INPUTS.glob("20*.parquet"):
        copy(f, DATA / "gates-v1" / f"{f.stem[:7]}.parquet")
    copy(ROOT / "reports/gates/data/flows.json", DATA / "gates-v1/flows.json")
    arrive = DATA / "moves-v1/arrive.npy"
    if not arrive.exists():
        print("Working out drive times between every pair of street corners (once, about 15 seconds)")
        table = travel_table()
        np.save(DATA / "split-v1/cost.npy", table)
        np.save(WORK / "arrive.npy", np.ascontiguousarray(table.T))
        same = hashlib.sha256((WORK / "arrive.npy").read_bytes()).hexdigest() == ROADS
        print("Travel table is", "byte for byte the published one" if same else "slightly different from the published one, so ride counts may differ")
        os.replace(WORK / "arrive.npy", arrive)
    for source, engine in ((SRC / "moves/moves.cpp", DATA / "gates-v1/moves.so"), (SRC / "thickness/engine.cpp", DATA / "thickness-v1/engine.so")):
        if not engine.exists() or engine.stat().st_mtime < source.stat().st_mtime:
            subprocess.run([compiler(), "-std=c++17", "-O3", "-ffp-contract=off", "-shared", "-fPIC", str(source), "-o", str(engine)], check=True)


def published(date, fleet):
    import pandas as pd
    t = pd.read_csv(gzip.open(ROOT / "reports/gates/data/rules.csv.gz"))
    t = t[(t.date == date) & (t.fleet == fleet) & (t.back == "measured")]
    return {r.both: r for r in t.itertuples()}


def replay(date="2024-05-14", fleet=7000):
    """Rows for two apps, half the drivers on both, and one pool."""
    import run2
    n = run2.network()
    return run2.rules(n, run2.Evening(n, date), fleet, "rules")


if __name__ == "__main__":
    date, fleet = (sys.argv[1:] + ["2024-05-14", "7000"][len(sys.argv) - 1:])[:2]
    if not (INPUTS / f"{date}.parquet").exists():
        sys.exit(f"{date} is not included. Choose 2023-12-06, 2024-05-14 or 2024-10-09, or build all ten months as the README describes.")
    setup()
    rows, saved = replay(date, int(fleet)), published(date, int(fleet))
    print(f"\n{date}, {int(fleet):,} starting cars, {rows[0]['riders']:,} requests from 17:00 to 19:00\n")
    print(f"{'':<28}{'rides':>8}{'published':>11}{'median pickup':>16}")
    for r, name in zip(rows, ("two apps", "half the drivers on both", "one pool")):
        old = saved.get(r["both"])
        print(f"{name:<28}{r['served']:>8,}{(f'{old.served:,}' if old else 'not run'):>11}{r['pickup_median']:>14.0f} s")
    print(f"\nSplitting the drivers lost {rows[2]['served'] - rows[0]['served']:,} rides that evening.")
    if saved:
        same = all(r["served"] == saved[r["both"]].served and abs(r["wait"] - saved[r["both"]].wait) < 1e-9 for r in rows)
        print("Rides and waits match the published row exactly." if same else "These differ from the published row.")
        sys.exit(not same)
