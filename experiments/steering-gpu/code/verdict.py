"""The stop rule. Averages each evening first, then evenings with equal weight. Not part of the run's tag, so a change here never invalidates results."""
import csv
import io
import json

import numpy as np

from rules import CHECK_AT, CHECK_FUTURES, DECISIONS, FUTURES, INVENTED, LIMIT, SHARES, TESTS
from store import OUT, digest, load, save_bytes, save_json, sha
from policy import choose

clock = lambda t: f"{t // 3600:02d}{t % 3600 // 60:02d}"  # noqa: E731


def table(path, rows):
    b = io.StringIO()
    w = csv.DictWriter(b, rows[0].keys())
    w.writeheader()
    w.writerows(rows)
    save_bytes(path, b.getvalue().encode())


def judge(tag):
    n, decisions, checks = len(SHARES), [], []
    for d in TESTS:
        for t in DECISIONS:
            x = load(OUT / f"rollouts/{d}-{clock(t)}.npz", digest(tag, "rollouts", d, t), dict(loss=(n, FUTURES)))
            if x is None or str(x["date"]) != d or int(x["time"]) != t:
                raise SystemExit(f"Incomplete: no usable GPU result for {d} {clock(t)}")
            c = int(x["choice"])
            if c != choose(x["loss"]):
                raise SystemExit(f"{d} {clock(t)}: the saved choice does not follow from the saved losses")
            decisions.append(dict(date=d, time=clock(t), choice_percent=SHARES[c], **{f"loss_{s}": round(float(v), 4) for s, v in zip(SHARES, x["loss"].mean(1))},
                                  **{f"beats_{s}": int((x["loss"][k] < x["loss"][0]).sum()) for k, s in enumerate(SHARES) if k}, idle_now=int(x["idle"]), full_flow=int(x["sent"][-1]),
                                  free_at_1900=round(float(x["free"].sum((1, 2)).mean()), 1), median_drive_s=round(float(np.median(x["flow_seconds"])), 1) if len(x["flow_seconds"]) else "", effective_fridays=round(float(1 / (x["weights"] ** 2).sum()), 1),
                                  fridays_drawn=len(np.unique(x["which"]))))
            if t != CHECK_AT:
                continue
            source = sha(OUT / f"rollouts/{d}-{clock(t)}.npz")
            e = [load(OUT / f"exact/{d}-{f}.npz", digest(tag, "exact", d, f, source), dict(wait=(n,))) for f in range(CHECK_FUTURES)]
            if any(v is None for v in e):
                raise SystemExit(f"Incomplete: the exact check of {d} is missing futures")
            wait, scored = np.array([v["wait"] for v in e]).T, np.array([int(v["scored"]) for v in e])
            if (scored != x["scored"][:CHECK_FUTURES]).any():
                raise SystemExit(f"{d}: the two engines scored different riders")
            full, left = (x["past"][1] + wait) / (x["past"][0] + scored), wait / scored
            best = int(full.mean(1).argmin())
            gpu8 = x["loss"][:, :CHECK_FUTURES]
            checks.append(dict(date=d, gpu_choice=SHARES[c], exact_best=SHARES[best], cost=float(full[c].mean() - full[best].mean()), cost_per_open_request=float(left[c].mean() - left[best].mean()),
                               **{f"exact_{s}": float(v) for s, v in zip(SHARES, full.mean(1))}, **{f"gpu_same_futures_{s}": float(v) for s, v in zip(SHARES, gpu8.mean(1))}, cost_of_sending_nothing=float(full[0].mean() - full[best].mean())))
    cost = float(np.mean([c["cost"] for c in checks]))
    out = dict(invented_town=INVENTED, question="Does the GPU choice at 18:00 cost over one second per request against the exact best action?", stop=bool(cost > LIMIT), cost_seconds_per_request=cost, limit=LIMIT,
               cost_per_open_request=float(np.mean([c["cost_per_open_request"] for c in checks])), cost_of_always_sending_nothing=float(np.mean([c["cost_of_sending_nothing"] for c in checks])),
               same_action=sum(c["gpu_choice"] == c["exact_best"] for c in checks), dates=len(checks), rollouts=len(decisions) * n * FUTURES, choices={str(s): sum(r["choice_percent"] == s for r in decisions) for s in SHARES}, by_date=checks)
    table(OUT / "decisions.csv", decisions)
    table(OUT / "exact.csv", checks)
    save_json(OUT / "verdict.json", out)
    return out


if __name__ == "__main__":
    import study
    out = judge(study.prepare(views=False))
    print(json.dumps(out, indent=1))
    if INVENTED:
        print("INVENTED TOWN: a rehearsal of the code. These numbers say nothing about the city.")
    print("STOP: do not build the full policy on this model." if out["stop"] else "CONTINUE: the quick model may be used for the next stage. This does not show that steering helps riders.")
