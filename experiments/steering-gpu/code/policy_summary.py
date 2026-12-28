"""Equal-Friday results with paired calendar-week resampling. Fit only."""
import datetime as dt
import json
import numpy as np

from rules import CALENDAR, SEED
from store import HOME, HERE, OUT, digest, save_json, sha


def summarise(rows):
    dates = [dt.date.fromisoformat(x["date"]) for x in rows]
    weeks = [d-dt.timedelta(days=d.weekday()) for d in dates]
    if dates != sorted(dates) or any(d.weekday()!=4 for d in dates) or len(set(weeks))!=len(rows):
        raise ValueError("Expected one Friday per distinct week in chronological order")
    draw = np.random.default_rng(SEED).integers(len(rows), size=(20000,len(rows)))

    def bounds(delta):
        boot = delta[draw].mean(1)
        low,one,high = np.percentile(boot,[2.5,5,97.5])
        return dict(mean=float(delta.mean()),lower=float(one),interval=[float(low),float(high)])

    conf = {t:{k:float(np.mean([r["confidence"][t][k] for r in rows])) for k in ("width","coverage")}
            for t in ("1700","1800","1840")}
    w = conf["1700"]["width"]
    change = 1-conf["1840"]["width"]/w if w else None
    calibrated = change is not None and change>=.25 and all(.7<=conf[t]["coverage"]<=.9 for t in ("1700","1840"))
    data,means = {},{}
    for path in ("stay","once100","replan100","once50","replan50"):
        values = [r["paths"][path] for r in rows]
        if any((v["requests"],v["early"]) != (r["paths"]["stay"]["requests"],r["paths"]["stay"]["early"]) for r,v in zip(rows,values)):
            raise ValueError("Inconsistent rider counts")
        loss = np.array([v["wait"]/v["requests"] for v in values])
        service = np.array([100*v["served"]/v["early"] for v in values])
        gap = np.array([v["misplaced"] for v in values],float)
        data[path] = loss,service,gap
        means[path] = dict(wait=float(loss.mean()),service=float(service.mean()),zero_idle=int(np.isnan(gap).sum()),
                           misplaced=float(np.nanmean(gap)) if np.isfinite(gap).any() else None,
                           hours=float(np.mean([v["seconds"]/3600 for v in values])),
                           moves=float(np.mean([v["moves"] for v in values])))
    scenarios = {}
    for rate in ("100","50"):
        loss,service,gap = data["replan"+rate]
        base = data["stay"][2]
        paired = np.isfinite(gap+base)
        reduction = 1-gap[paired].mean()/base[paired].mean() if paired.any() and base[paired].sum()>0 else None
        contrasts = {}
        for name in ("stay","once"+rate):
            gain = bounds(data[name][0]-loss)
            pp = bounds(service-data[name][1])
            contrasts[name] = dict(seconds=gain,service_pp=pp,passed=gain["mean"]>=2 and gain["lower"]>0 and pp["mean"]>=-.10)
        scenarios[rate] = dict(reduction=float(reduction) if reduction is not None else None,paired=int(paired.sum()),
                               placement_pass=bool(reduction is not None and reduction>=.2),
                               rider_pass=all(c["passed"] for c in contrasts.values()),contrasts=contrasts)
    primary = scenarios["100"]
    return dict(dates=len(rows),confidence=conf,shrinkage=change,confidence_pass=calibrated,means=means,scenarios=scenarios,
                passed=calibrated and primary["placement_pass"] and primary["rider_pass"])


def main():
    import study as st
    from policy_run import ROOT, tagged, validate_first
    run = st.prepare(False)
    first = validate_first()
    rows = [tagged(d,digest(run,first,d)) for d in CALENDAR]
    if any(x is None for x in rows):
        raise SystemExit("unfinished fit run")
    result = summarise(rows)
    result["gpu_minutes"] = json.loads((OUT/"gpu_minutes.json").read_text())["minutes"]
    save_json(ROOT/"summary.json",result)
    paths = [HERE/k for k in (*st.SCIENCE,"policy_run.py","policy_summary.py","fit_policy.sh","verdict.py","audit.py","store.py")]
    paths += [HOME/"POLICY_PROTOCOL.md",HOME/"PROTOCOL.md",OUT/"plan.json",OUT/"fit.npz",OUT/"audit.json",OUT/"verdict.json"]
    paths += [ROOT/f"{d}.json" for d in CALENDAR] + [ROOT/"summary.json"]
    manifest = dict(run=run,dates=CALENDAR,sha256={str(p.relative_to(HOME)):sha(p) for p in paths})
    dest = ROOT/"freeze.json"
    if dest.exists() and json.loads(dest.read_text()) != manifest:
        raise SystemExit("Existing freeze differs")
    save_json(dest,manifest)
    print("FROZEN",len(rows),sha(dest),"pass",result["passed"])


if __name__ == "__main__":
    main()
