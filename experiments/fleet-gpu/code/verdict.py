"""Job 04: tables, week-resampled intervals and the three verdicts. python verdict.py FROZEN_HASH
Needs only the judged files, frozen.json, judge_manifest.json and calendar.json, so it also runs away from the box."""
import datetime as dt
from store import *
if __name__ == "__main__":
    pin, raw = sys.argv[1], (OUT / "frozen.json").read_bytes()
    need(hashlib.sha256(raw).hexdigest() == pin, "frozen.json is not the file whose hash was given")
    z, manifest = json.loads(raw), json.loads((OUT / "judge_manifest.json").read_text())
    days = json.loads((OUT / "calendar.json").read_text())["judge"]
    need(manifest["frozen"] == pin and manifest["days"] == days and sha(OUT / "calendar.json") == z["calendar"], "the judged evenings do not belong to this freeze")
    need(z["rehearsal"] == REHEARSAL and all(sha(HERE / k) == z["code"][k] for k in ("store.py", "verdict.py")), "the verdict code changed after the freeze")
    need(z["baseline_order"] == ["stay", "demand", "greedy"] and z["h3_baseline"] in z["baseline_order"], "the three baselines are not as planned")
    RUNS = ["stay/none", "demand/instant", "greedy/instant", "winner/instant", "demand/driven", "greedy/driven", "winner/driven"]
    got = {k: [] for k in ("rows", "sums", "flows", "counts", "swap")}
    for s in (7000, 10000):
        for d in days:
            x = contents(OUT / f"judge-{d}-{s}.npz", digest(manifest), dict(date=d, fleet=s, runs=RUNS), {k: () for k in got})
            for k in got:
                got[k] += json.loads(str(x[k]))
    e = pd.DataFrame(got["rows"])
    need(len(e) == 14 * len(days) and (len(days) == 27 or REHEARSAL) and not e.duplicated(["date", "fleet", "map", "mode"]).any() and np.isfinite(e[["loss", "service", "loss_h1", "loss_h2"]]).all().all(), "the 378 replays are not all there")
    need(e.groupby(["date", "fleet"]).requests.nunique().eq(1).all() and e.groupby(["date", "fleet"]).idle_uber.nunique().eq(1).all(), "arms of one evening saw different riders or cars")
    save_csv(OUT / "evenings.csv", e.round(6))
    b = pd.DataFrame(got["sums"], columns=["date", "fleet", "map", "mode", "kind", "key", "requests", "wait_sum", "served"])
    tot = b.groupby(["date", "fleet", "map", "mode", "kind"])[["requests", "wait_sum", "served"]].sum().reset_index().merge(e, on=["date", "fleet", "map", "mode"], suffixes=("", "_e"))
    need((tot.requests == tot.requests_e).all() and (tot.served == tot.served_e).all() and np.allclose(tot.wait_sum, tot.loss * tot.requests_e), "the breakdowns do not add up to the totals")
    # Each evening's gain first, then the average of evenings, as in the headline. evenings: how many had a request in that cell.
    b["wait"] = b.wait_sum / b.requests.where(b.requests > 0)
    for v in ("stay", "demand", "greedy"):
        other = b[b["map"] == v].copy()
        if v == "stay":            # nobody moves, so instant and driven share it
            other = pd.concat([other.assign(mode=m) for m in ("none", "instant", "driven")])
        ix = ["date", "fleet", "mode", "kind", "key"]
        pair = b[ix].merge(other[ix + ["wait", "served"]], on=ix, how="left", validate="many_to_one")
        b[f"gain_vs_{v}"], b[f"served_vs_{v}"] = pair.wait.to_numpy() - b.wait, b.served - pair.served.to_numpy()
    cell = b[b.requests > 0].groupby(["fleet", "mode", "map", "kind", "key"], as_index=False)
    g = cell.agg(evenings=("date", "nunique"), requests=("requests", "sum"), served=("served", "sum"), wait=("wait", "mean"), **{f"gain_vs_{v}": (f"gain_vs_{v}", "mean") for v in ("stay", "demand", "greedy")},
                 **{f"served_vs_{v}": (f"served_vs_{v}", lambda x: x.sum(min_count=1)) for v in ("stay", "demand", "greedy")})
    save_csv(OUT / "breakdowns.csv", g.round(4))
    save_csv(OUT / "layouts.csv", pd.DataFrame(got["counts"], columns=["date", "fleet", "map", "app", "zone", "before", "after"]))
    save_csv(OUT / "moves.csv", pd.DataFrame(got["flows"], columns=["date", "fleet", "map", "app", "origin", "destination", "cars"]))
    swap = pd.DataFrame(got["swap"], columns=["date", "fleet", "mode", "against", "riders_gained", "riders_lost"])
    save_csv(OUT / "riders.csv", swap)

    week = [dt.date.fromisoformat(d) - dt.timedelta(dt.date.fromisoformat(d).weekday()) for d in days]
    weeks = sorted(set(week))
    member = np.array([[w == v for w in week] for v in weeks], float)
    pick = np.random.default_rng(SEED).integers(0, len(weeks), (DRAWS, len(weeks)))
    times = np.array([(pick == k).sum(1) for k in range(len(weeks))]).T @ member        # how often each evening is counted in each draw
    def interval(x):
        m = times @ x / times.sum(1)
        return dict(mean=float(x.mean()), lower5=float(np.percentile(m, 5)), low95=float(np.percentile(m, 2.5)), high95=float(np.percentile(m, 97.5)))
    def col(size, name, mode, c):
        q = e[(e.fleet == size) & (e["map"] == name) & (e["mode"] == ("none" if name == "stay" else mode))].set_index("date")
        return q.loc[days, c].to_numpy(float)
    rows = []
    for size in (7000, 10000):
        for mode in ("instant", "driven"):
            for a in ("winner", "demand", "greedy"):
                for v in ("stay", "demand", "greedy"):
                    if a == v or (a != "winner" and v != "stay"):
                        continue
                    for c, unit, sign, k in (("loss", "seconds", -1, 1), ("loss_h1", "seconds", -1, 1), ("loss_h2", "seconds", -1, 1), ("service", "points", 1, 100), ("served", "rides", 1, 1)):
                        x = k * sign * (col(size, a, mode, c) - col(size, v, mode, c))
                        rows.append(dict(fleet=size, mode=mode, map=a, against=v, measure=c, unit=unit, **interval(x), worst_evening=float(x.min()), worst_date=days[int(x.argmin())], evenings_better=int((x > 0).sum())))
    t = pd.DataFrame(rows)
    save_csv(OUT / "intervals.csv", t.round(5))
    q = lambda mode, v, c: t[(t.fleet == 7000) & (t["mode"] == mode) & (t["map"] == "winner") & (t.against == v) & (t.measure == c)].iloc[0]  # noqa: E731
    B = z["baseline_order"]
    h2 = {v: dict(gain=q("instant", v, "loss")["mean"], lower=q("instant", v, "loss").lower5, service=q("instant", v, "service")["mean"], service_lower=q("instant", v, "service").lower5) for v in B}
    h3 = dict(against=z["h3_baseline"], gain=q("instant", z["h3_baseline"], "loss_h2")["mean"], lower=q("instant", z["h3_baseline"], "loss_h2").lower5)
    h4 = {v: dict(gain=q("driven", v, "loss")["mean"], lower=q("driven", v, "loss").lower5, service=q("driven", v, "service")["mean"], service_lower=q("driven", v, "service").lower5) for v in B}
    verdict = dict(H2=dict(passed=bool(all(x["gain"] >= 2 and x["lower"] > 0 and x["service_lower"] > -.10 for x in h2.values())), contrasts=h2),
                   H3=dict(passed=bool(h3["lower"] > 0), contrast=h3), H4=dict(passed=bool(all(x["lower"] > 0 and x["service_lower"] > -.10 for x in h4.values())), contrasts=h4),
                   weeks=len(weeks), evenings_per_week=member.sum(1).astype(int).tolist(), draws=DRAWS, rows=len(e))
    save_text(OUT / "verdict.json", json.dumps(verdict, indent=1))
    Report().add("verdict", H2=verdict["H2"]["passed"], H3=verdict["H3"]["passed"], H4=verdict["H4"]["passed"])
    print(json.dumps(verdict, indent=1))
    print(e.groupby(["fleet", "mode", "map"])[["loss", "loss_h1", "loss_h2", "service", "pickup_median", "pickup_p90", "queue", "queue_loss", "queue_served", "movers", "empty_hours", "drive_median", "drive_p90", "rides_vs_stay"]].mean().round(3).to_string())
    print(swap.groupby(["fleet", "mode", "against"])[["riders_gained", "riders_lost"]].mean().round(1))
