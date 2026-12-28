"""Judge the predictions in docs/planning/MOVES_PROTOCOL.md. Reads only the replay tables."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

H = Path.home() / "uber-data/moves-v1"
R = Path("reports/moves/data")
B, SEED = 10_000, 271224
JAN = [8, 9, 10, 15, 16, 17, 22, 23, 24, 29, 30, 31]
FEB = [d + 28 for d in JAN]


def load(study, fleet=4000):
    x = pd.read_csv(H / f"{study}-{fleet}.csv")
    x["net"] = x.gained - x.lost
    return x


def picks(days):
    return np.random.default_rng(SEED).integers(0, len(days), (B, len(days)))


def spread(v):
    return [round(float(q), 4) for q in np.percentile(v, [2.5, 97.5])]


def ratio(x, days):
    d = x[x.day.isin(days)].groupby("day")[["net", "own", "minutes", "own_minutes"]].sum().loc[days].to_numpy()
    s = d[picks(days)].sum(1)
    n = len(x[x.day.isin(days)])
    m = d.sum(0)
    by = d / (n / len(days))
    return dict(evenings=len(days), replays=n, ratio=m[0] / m[1], interval=spread(s[:, 0] / s[:, 1]), own=m[1] / n, net=m[0] / n,
                own_interval=spread(by[:, 1][picks(days)].mean(1)), net_interval=spread(by[:, 0][picks(days)].mean(1)),
                minutes_ratio=m[2] / m[3], minutes_interval=spread(s[:, 2] / s[:, 3]), minutes=m[2] / n, own_minutes=m[3] / n,
                daily=[round(float(a / b), 4) for a, b in d[:, :2]])


def verdict(lo, hi, low, high):
    return "held" if low < lo and hi < high else "not held"


def third(fleet):
    x = load("add", fleet)
    out = dict(all=ratio(x, JAN + FEB), jan=ratio(x, JAN), feb=ratio(x, FEB))
    lo, hi = out["all"]["interval"]
    out["verdict"] = "held" if hi < 1 else "reversed" if lo > 1 else "unresolved"
    # By area: the average, how far one replay strays, and whether January agrees with February
    days = JAN + FEB
    m = x.pivot_table(index="day", columns="dest", values="net").loc[days]
    boot = m.to_numpy()[picks(days)].mean(1)
    own = x.groupby("dest").own.mean()
    half = x.groupby([x.day < 32, "dest"]).net.mean().unstack(0)
    one = x.net.std()
    means = m.mean()
    noise = (m.sub(m.mean(1), axis=0).std() ** 2 / len(days)).mean()
    out["areas"] = {int(z): dict(net=round(means[z], 2), lo=round(np.percentile(boot[:, i], 2.5), 2), hi=round(np.percentile(boot[:, i], 97.5), 2),
                                 own=round(own[z], 2), one=[round(float(v), 1) for v in np.percentile(x[x.dest == z].net, [10, 90])])
                    for i, z in enumerate(m.columns)}
    out["luck"] = dict(one_replay_sd=one, area_sd=means.std(), area_sd_without_noise=float(np.sqrt(max(0, means.var() - noise))), own_area_sd=own.std(),
                       jan_feb=half.corr().iloc[0, 1], fewer=float((x.net < 0).mean()), fewer_minutes=float((x.minutes < 0).mean()),
                       fewer_but_more_minutes=float((x[x.net < 0].minutes > 0).mean()), low=means.min(), high=means.max())
    return out


def fifth():
    x = load("one")
    days = JAN + FEB
    add, mix = (x[x.kind == k] for k in ("add", "instant"))
    s = lambda y, c: y.groupby("day")[c].agg(["sum", lambda v: (v**2).sum(), "count"]).loc[days].to_numpy()  # noqa: E731
    out = {}
    for c in ("net", "minutes"):
        var = lambda q: q[..., 1] / q[..., 2] - (q[..., 0] / q[..., 2]) ** 2  # noqa: E731
        a, b = s(add, c), s(mix, c)
        p = picks(days)
        out[c] = dict(share=var(b.sum(0)) / var(a.sum(0)), interval=spread(var(b[p].sum(1)) / var(a[p].sum(1))),
                      add_mean=add[c].mean(), add_sd=add[c].std(), shuffle_mean=mix[c].mean(), shuffle_sd=mix[c].std())
    out["replays"] = [len(add), len(mix)]
    out["fewer"] = [float((add.net < 0).mean()), float((mix.net < 0).mean())]
    out["fewer_minutes"] = [float((add.minutes < 0).mean()), float((mix.minutes < 0).mean())]
    out["bins"] = {k: {int(v): int(n) for v, n in y.net.clip(-30, 30).value_counts().sort_index().items()} for k, y in (("add", add), ("shuffle", mix))}
    out["verdict"] = "held" if out["net"]["interval"][0] >= .5 else "not held"
    return out


def values(days):
    add, off = load("add"), load("remove")
    g = add[add.day.isin(days)].groupby("dest").net.mean()
    l = -off[off.day.isin(days)].groupby("origin").net.mean()
    return g, l


def sixth():
    days = JAN + FEB
    add, off, mv = load("add"), load("remove"), load("instant")
    zs = sorted(add.dest.unique())
    G = add.pivot_table(index="day", columns="dest", values="net").loc[days, zs].to_numpy()
    L = -off.pivot_table(index="day", columns="origin", values="net").loc[days, zs].to_numpy()
    at = {z: i for i, z in enumerate(zs)}
    mv = mv[mv.origin != mv.dest]
    parts = [(np.array([at[z] for z in d.origin]), np.array([at[z] for z in d.dest]), d.net.to_numpy(float)) for _, d in mv.groupby("day")]

    def slope(w):
        g, l = w @ G / w.sum(), w @ L / w.sum()
        n = sx = sy = sxx = sxy = 0
        for k, (a, b, y) in zip(w, parts):
            if k:
                x = g[b] - l[a]
                n, sx, sy, sxx, sxy = n + k * len(y), sx + k * x.sum(), sy + k * y.sum(), sxx + k * x @ x, sxy + k * x @ y
        return (sxy - sx * sy / n) / (sxx - sx * sx / n), sy / n - sx / n
    m, gap = slope(np.ones(24))
    boot = np.array([slope(np.bincount(p, minlength=24).astype(float))[0] for p in picks(days)[:2000]])
    lo, hi = spread(boot)
    return dict(slope=m, interval=[lo, hi], resamples=2000, offset=gap, moves=len(mv), verdict=verdict(lo, hi, .75, 1.25))


def best():
    """January only: value of each area, cost of a minute's drive, and the 100 moves it likes most."""
    g, l = values(JAN)
    d = load("driven")
    d = d[d.day.isin(JAN) & (d.origin != d.dest)]
    left = d.net - (g.loc[d.dest].to_numpy() - l.loc[d.origin].to_numpy())
    m = d.drive.to_numpy() / 60
    cost = -float(left @ m / (m @ m))
    t = np.load(H / "minutes.npy")
    zs = sorted(g.index)
    s = [(g[b] - l[a] - cost * t[i, j], int(a), int(b)) for i, a in enumerate(zs) for j, b in enumerate(zs) if a != b]
    s.sort(reverse=True)
    (R / "best.json").write_text(json.dumps([[a, b] for _, a, b in s[:100]]))
    (R / "january.json").write_text(json.dumps(dict(cost_per_minute=cost, predicted=float(np.mean([v for v, *_ in s[:100]])), worth_it=int(sum(v > 0 for v, *_ in s)))))
    print((R / "january.json").read_text())


def seventh():
    x = load("best")
    v = x.groupby("day")[["net", "minutes", "drive", "own", "own_before"]].mean().loc[FEB]
    b = v.net.to_numpy()[picks(FEB)].mean(1)
    lo, hi = spread(b)
    return dict(json.loads((R / "january.json").read_text()), net=v.net.mean(), interval=[lo, hi], minutes=v.minutes.mean(),
                minutes_interval=spread(v.minutes.to_numpy()[picks(FEB)].mean(1)), drive=v.drive.mean() / 60, replays=len(x), daily=v.net.round(2).tolist(),
                verdict="held" if lo > 0 else "not held")


if __name__ == "__main__":
    if sys.argv[1] == "best":
        best()
    else:
        out = {}
        for name, fn in dict(p3=lambda: third(4000), p3_6000=lambda: third(6000), p5=fifth, p6=sixth, p7=seventh).items():
            try:
                out[name] = fn()
                print(name, {k: v for k, v in out[name].items() if k not in ("areas", "bins")}, "\n")
            except FileNotFoundError as e:
                print(name, "waiting for", e.filename)
        (R / "results.json").write_text(json.dumps(out, indent=1, default=float))
