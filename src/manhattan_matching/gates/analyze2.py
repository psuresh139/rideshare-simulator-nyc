"""Judge docs/planning/GATES_PROTOCOL.md. python analyze2.py fleet | best | all"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

H = Path.home() / "uber-data/gates-v1"
R = Path("reports/gates/data")
B, SEED = 10_000, 271224
TARGET, RULE = .53, .58
GATES = {1: "Brooklyn", 2: "Queens", 3: "Bronx", 4: "LaGuardia", 5: "JFK"}
old = lambda d: "2024-01" <= d < "2024-03"  # noqa: E731


def picks(n):
    return np.random.default_rng(SEED).integers(0, n, (B, n))


def ci(v):
    return [round(float(q), 4) for q in np.percentile(v, [2.5, 97.5])]


def mean(v):
    v = np.asarray(v, float)
    return dict(mean=float(v.mean()), interval=ci(v[picks(len(v))].mean(1)), n=len(v))


def load(study):
    x = pd.read_csv(H / f"{study}.csv")
    if "gained" in x:
        x["net"] = x.gained - x.lost
    return x


def shuffled(x):
    s = x[(x.kind == "instant") & (x.origin == x.dest)]
    return s.groupby("date")[["net", "minutes"]].mean()


def adjust(x, ref):
    x = x.copy()
    for c in ("net", "minutes"):
        x["raw_" + c] = x[c]
        x[c] = x[c] - x.date.map(ref[c])
    return x


def share(x, top, bottom, dates):
    d = x[x.date.isin(dates)].groupby("date")[[top, bottom]].sum().loc[dates].to_numpy(float)
    s = d[picks(len(d))].sum(1)
    n = len(x[x.date.isin(dates)])
    return dict(evenings=len(dates), replays=n, ratio=float(d[:, 0].sum() / d[:, 1].sum()), interval=ci(s[:, 0] / s[:, 1]), gain=float(d[:, 0].sum() / n), own=float(d[:, 1].sum() / n))


def fleet():
    x = load("fleet")
    s = x[x.both == 0].groupby("fleet")[["utilization", "wait", "pickup_median", "pickup_p90", "recorded_median", "recorded_p90", "cars", "served", "riders"]].mean()
    p = x[x.both > 1].groupby("fleet").served.mean()
    s["pooled_gain"] = p - s.served
    print(s.round(3).to_string())
    grid = np.arange(s.index.min(), s.index.max() + 1, 500)
    u = np.interp(grid, s.index, s.utilization)
    main, comp = (int(grid[np.abs(u - t).argmin()]) for t in (TARGET, RULE))
    out = dict(main=main, comparison=comp, reached=[float(np.interp(k, s.index, s.utilization)) for k in (main, comp)], table=s.reset_index().round(4).to_dict("records"))
    (R / "fleet.json").write_text(json.dumps(out, indent=1))
    print("MAIN", main, "COMPARISON", comp, out["reached"])


def adds(study):
    x = load(study)
    ref = shuffled(x)
    return adjust(x[x.kind == "add"], ref), x[(x.kind == "instant") & (x.origin == x.dest)], ref


def g1(study="add"):
    a, s, ref = adds(study)
    dates = sorted(a.date.unique())
    new, known = [d for d in dates if not old(d)], [d for d in dates if old(d)]
    out = dict(new=share(a, "net", "own", new), known=share(a, "net", "own", known), every=share(a, "net", "own", dates), minutes=share(a, "minutes", "own_minutes", new))
    out["verdict"] = "held" if out["new"]["interval"][1] < 1 else "reversed" if out["new"]["interval"][0] > 1 else "unresolved"
    m = a.groupby(["date", "dest"]).net.mean().unstack().loc[dates]
    v = m.to_numpy()
    boot = np.stack([v[p].mean(0) for p in picks(len(v))[:4000]])
    lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
    own = a.groupby("dest").own.mean()
    out["areas"] = {int(z): dict(net=round(v[:, i].mean(), 2), lo=round(lo[i], 2), hi=round(hi[i], 2), own=round(own[z], 2), one=[round(float(q), 1) for q in np.percentile(a[a.dest == z].raw_net, [10, 90])]) for i, z in enumerate(m.columns)}
    half = [v[i::2].mean(0) for i in (0, 1)]
    noise = (v - v.mean(1, keepdims=True)).var(0, ddof=1).mean() / len(v)
    out["luck"] = dict(replay_sd=float(a.raw_net.std()), shuffle_sd=float(s.net.std()), shuffle_mean=float(s.net.mean()), area_sd=float(v.mean(0).std(ddof=1)), area_sd_true=float(np.sqrt(max(0, v.mean(0).var(ddof=1) - noise))),
                       halves_agree=float(np.corrcoef(*half)[0, 1]), own_sd=float(own.std()), low=float(v.mean(0).min()), high=float(v.mean(0).max()), fewer=float((a.raw_net < 0).mean()), shuffle_fewer=float((s.net < 0).mean()),
                       shuffle_share=float(s.net.var() / a.raw_net.var()))
    edges = np.arange(-82.5, 88, 5)
    out["bins"] = dict(start=-80, step=5, add=np.histogram(a.raw_net, edges)[0].tolist(), shuffle=np.histogram(s.net, edges)[0].tolist())
    return out


def g2():
    x = load("rules")
    out = {}
    for back in ("measured", "old"):
        for f, y in x[x.back == back].groupby("fleet"):
            p = y.pivot_table(index="date", columns="both", values=["served", "wait", "riders", "minutes"])
            for name, who in (("new", ~p.index.map(old)), ("known", p.index.map(old))):
                q = p[who.astype(bool)]
                out[f"{back}-{f}-{name}"] = dict(rides=mean(q.served[1.1] - q.served[0.]), wait=mean(q.wait[0.] - q.wait[1.1]), half=mean(q.served[.5] - q.served[0.]), minutes=mean(q.minutes[1.1] - q.minutes[0.]),
                                                 served=float(q.served[0.].mean()), riders=float(q.riders[0.].mean()), better=int((q.served[1.1] > q.served[0.]).sum()))
    m = json.loads((R / "fleet.json").read_text())["main"]
    out["verdict"] = "held" if out[f"measured-{m}-new"]["rides"]["interval"][0] > 0 else "not held"
    y = x[(x.back == "measured") & (x.fleet == m) & (x.both == 0)]
    out["gates"] = {g: dict(asked=float(y[f"out{k}"].mean()), served=float(y[f"got{k}"].mean())) for k, g in enumerate("Brooklyn Queens Bronx,LaGuardia,JFK,Newark,Out of town,Staten Island,Other".replace("Brooklyn Queens Bronx", "Brooklyn,Queens,Bronx").split(","), 1)}
    out["empty_home_cars"] = float(y.empty_home.mean())
    out["utilization"] = float(y.utilization.mean())
    return out


def g3():
    ref = shuffled(load("add"))
    x = adjust(load("arrivals"), ref)
    x["loss"] = -x.net
    dates = sorted(x.date.unique())
    new = [d for d in dates if not old(d)]
    out = dict(new=share(x, "loss", "own_before", new), known=share(x, "loss", "own_before", [d for d in dates if old(d)]), gates={n: share(x[x.origin == g], "loss", "own_before", dates) for g, n in GATES.items()})
    out["verdict"] = "held" if out["new"]["interval"][1] < 1 else "reversed" if out["new"]["interval"][0] > 1 else "unresolved"
    return out


def tables():
    a, _, ref = adds("add")
    m = adjust(load("move"), ref)
    zs = sorted(a.dest.unique())
    dates = sorted(a.date.unique())
    G = a.groupby(["date", "dest"]).net.mean().unstack().loc[dates, zs]
    L = -m[m.kind == "remove"].groupby(["date", "origin"]).net.mean().unstack().loc[dates, zs]
    return zs, G, L, m


def g4():
    zs, G, L, m = tables()
    dates = [d for d in G.index if not old(d)]
    g, l, at = G.loc[dates].to_numpy(), L.loc[dates].to_numpy(), {z: i for i, z in enumerate(zs)}
    mv = m[(m.kind == "instant") & (m.origin != m.dest)]
    parts = [(np.array([at[z] for z in d.origin]), np.array([at[z] for z in d.dest]), d.net.to_numpy(float)) for k, d in mv[mv.date.isin(dates)].groupby("date")]

    def slope(w):
        a, b = w @ g / w.sum(), w @ l / w.sum()
        n = sx = sy = sxx = sxy = 0.
        for k, (i, j, y) in zip(w, parts):
            x = a[j] - b[i]
            n, sx, sy, sxx, sxy = n + k * len(y), sx + k * x.sum(), sy + k * y.sum(), sxx + k * x @ x, sxy + k * x @ y
        return (sxy - sx * sy / n) / (sxx - sx * sx / n), (sy - sx) / n
    s, off = slope(np.ones(len(dates)))
    boot = ci([slope(np.bincount(p, minlength=len(dates)).astype(float))[0] for p in picks(len(dates))[:2000]])
    return dict(slope=float(s), interval=boot, offset=float(off), moves=int(sum(len(p[2]) for p in parts)), verdict="held" if boot[0] > .75 and boot[1] < 1.25 else "not held",
                predicted_sd=float(np.std([g.mean(0)[j] - l.mean(0)[i] for i in range(61) for j in range(61) if i != j])))


def drive_cost(G, L, m, dates):
    d = m[(m.kind == "driven") & (m.origin != m.dest) & m.date.isin(dates)]
    left = d.net - (G.loc[dates].mean()[d.dest].to_numpy() - L.loc[dates].mean()[d.origin].to_numpy())
    t = d.drive.to_numpy() / 60
    return -float(left @ t / (t @ t))


def best():
    zs, G, L, m = tables()
    known = [d for d in G.index if old(d)]
    g, l, c = G.loc[known].mean(), L.loc[known].mean(), drive_cost(G, L, m, known)
    t = np.load(H.parent / "moves-v1/minutes.npy")
    s = sorted(((g[b] - l[a] - c * t[i, j], int(a), int(b)) for i, a in enumerate(zs) for j, b in enumerate(zs) if a != b), reverse=True)
    (R / "best.json").write_text(json.dumps([[a, b] for _, a, b in s[:100]]))
    (R / "learned.json").write_text(json.dumps(dict(cost_per_minute=c, promised=float(np.mean([v for v, *_ in s[:100]])), positive=int(sum(v > 0 for v, *_ in s)), pairs=len(s))))
    print((R / "learned.json").read_text())


def g5():
    ref = shuffled(load("add"))
    x = adjust(load("best"), ref)
    v = x.groupby("date")[["net", "minutes", "drive"]].mean()
    new = v[[not old(d) for d in v.index]]
    out = dict(json.loads((R / "learned.json").read_text()), new=mean(new.net), minutes=mean(new.minutes), known=mean(v[[old(d) for d in v.index]].net), drive=float(new.drive.mean() / 60))
    out["verdict"] = "held" if out["new"]["interval"][0] > 0 else "not held"
    zs, G, L, m = tables()
    every = list(G.index)
    t = np.load(H.parent / "moves-v1/minutes.npy")
    noise = float(np.sqrt((G.std() ** 2 / len(G)).mean() + (L.std() ** 2 / len(L)).mean()))
    out["table"] = dict(zones=[int(z) for z in zs], gain=G.mean().round(2).tolist(), loss=L.mean().round(2).tolist(), cost=drive_cost(G, L, m, every), error=1.96 * noise, minutes=t.round().astype(int).tolist())
    return out


if __name__ == "__main__":
    R.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] in ("fleet", "best"):
        dict(fleet=fleet, best=best)[sys.argv[1]]()
    else:
        out = {}
        for name, fn in dict(g1=g1, light=lambda: g1("light"), g2=g2, g3=g3, g4=g4, g5=g5).items():
            try:
                out[name] = fn()
                print(name, json.dumps({k: v for k, v in out[name].items() if k not in ("areas", "bins", "table")}, default=float), "\n")
            except FileNotFoundError as e:
                print(name, "waiting for", e.filename)
        (R / "results.json").write_text(json.dumps(out, default=float))
