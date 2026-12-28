"""Independent calculation from raw integer totals. No imports from the study."""
import json
from fractions import Fraction
from pathlib import Path
import sys
import numpy as np

shares = [0, 25, 50, 100]
dates = ["2023-09-01", "2023-09-08", "2023-09-15", "2023-09-22", "2023-09-29", "2023-10-06"]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def compare(root, other, names, omit_tag):
    for name in names:
        with np.load(root / "rollouts" / name) as x, np.load(other / name) as y:
            require(set(x.files) == set(y.files), name)
            for k in x.files:
                if omit_tag and k == "tag":
                    continue
                a, b = x[k], y[k]
                require(a.shape == b.shape and a.dtype == b.dtype and a.tobytes() == b.tobytes(), (name, k))
    return len(names)


def recompute(root):
    times = [f"{h}{m}0" for h in (17, 18) for m in range(6)]
    costs, raw, choices = [], {}, {}
    wins, evenings, gpu, qualified = ([0]*3 for _ in range(4))
    for t in times:
        raw[t], choices[t] = [], []
        for d in dates:
            with np.load(root / f"rollouts/{d}-{t}.npz") as x:
                require(str(x["date"]) == d and int(x["time"]) == int(t[:2])*3600 + int(t[2:])*60, (d,t))
                n, past = map(int, x["past"])
                def losses(w, counts):
                    return [[Fraction(past + int(v), n + int(c)) for v,c in zip(row, counts)] for row in w]
                w = x["wait"]
                require(w.shape == (4,64), (d,t))
                pred = list(map(sum, losses(w, x["scored"])))
                eligible = []
                for i in range(1,4):
                    gpu[i-1] += pred[i] < pred[0]
                    if sum(int(v) < int(s) for v,s in zip(w[i],w[0])) >= 48:
                        eligible.append(i)
                        qualified[i-1] += 1
                c = min(eligible, key=pred.__getitem__, default=0)
                require(c == int(x["choice"]), (d,t,c))
                raw[t].append(shares[pred.index(min(pred))])
                choices[t].append(shares[c])
                if t != "1800":
                    continue
                exact = []
                for f in range(8):
                    with np.load(root / f"exact/{d}-{f}.npz") as y:
                        require(str(y["date"]) == d and int(y["future"]) == f and y["scored"] == x["scored"][f], (d,f))
                        exact.append(y["wait"])
                means = [sum(row)/8 for row in losses(zip(*exact), x["scored"][:8])]
                costs.append(means[c]-min(means))
                for i in range(1,4):
                    wins[i-1] += sum(int(row[i]) < int(row[0]) for row in exact)
                    evenings[i-1] += means[i] < means[0]
    cost = sum(costs)/6
    return dict(cost=float(cost), by_date=list(map(float,costs)), stop=cost>1,
                wins_of_48=wins, wins_of_6=evenings, gpu_mean_wins_of_72=gpu, qualified_of_72=qualified,
                raw=raw, choices=choices)


def calculate(root, repeat):
    times = [f"{h}{m}0" for h in (17, 18) for m in range(6)]
    old = compare(root, root / "first-attempt", [f"{dates[0]}-{t}.npz" for t in times[:4]], True)
    redo = compare(root, repeat / "rollouts", [f"{dates[2]}-{t}.npz" for t in times], False)
    result = recompute(root)
    v = json.loads((root / "verdict.json").read_text())
    require(abs(result["cost"]-v["cost_seconds_per_request"]) < 1e-10 and result["stop"] == v["stop"], "verdict")
    minutes = sum(json.loads((p / "gpu_minutes.json").read_text())["minutes"] for p in (root,repeat))
    return dict(**result, first_files=old, repeated=redo, gpu_minutes=minutes)


if __name__ == "__main__":
    print(json.dumps(calculate(*map(Path, sys.argv[1:])), indent=1))
