"""Job 03: does the shortlist travel, and which map is frozen. No judgment trip file has been opened.
Writes frozen.json once and never over an earlier one. Prints the hash that judge.py and verdict.py must be given."""
import fleet
fleet.stage = "select"
from fleet import *
from gate import spearman
from select_exact import SHAPES, facts, place, snapshot
from select_gpu import gpu_tag
NAMES = ["stay", "demand", "greedy"]
CODE = ("store.py", "fleet.py", "crew.py", "check.py", "judge.py", "verdict.py", "exact.cpp", "exactfast.cpp", "engine.cpp", "assign.cpp", "exact.so", "exactfast.so", "assign.so")

if __name__ == "__main__":
    need(not (OUT / "frozen.json").exists(), "a map is already frozen. It is never replaced.")
    days, snap, what = snapshot()
    need(len(days) == 25 or REHEARSAL, "not the 25 selection evenings")
    ids = snap["ids"]
    x = [contents(place(d), snap["tag"], facts(d, snap), SHAPES) for d in days]
    g = contents(OUT / "select_gpu.npz", gpu_tag(snap["tag"]), dict(dates=days, ids=ids), dict(loss=(len(days), 64)))
    ex, served, gp = np.array([y["loss"] for y in x]), np.array([y["served"] for y in x]), g["loss"]
    base, cand = ex[:, :3].mean(0), ex[:, 3:]
    rho = spearman(cand.mean(0), gp.mean(0))
    top, control = float(cand[:, :32].mean()), float(cand[:, 32:].mean())
    ok = bool(np.isfinite(rho) and rho >= .50 and top < control)
    order = np.lexsort((ids[:32], cand[:, :32].mean(0)))
    k = int(order[0])
    out = dict(spearman_of_means=rho, by_evening={d: spearman(cand[i], gp[i]) for i, d in enumerate(days)}, shortlist_exact=top, control_exact=control, passed=ok, baselines_exact=dict(zip(NAMES, base.tolist())),
               winner=int(ids[k]), winner_exact=float(cand[:, k].mean()), winner_rank_in_gpu_search=k + 1, within_shortlist_rho=spearman(cand[:, :32].mean(0), gp[:, :32].mean(0)),
               service={n: float((served[:, i] / [y["requests"] for y in x]).mean()) for i, n in enumerate(NAMES)}, selection=snap["tag"])
    save_text(OUT / "transfer.json", json.dumps(out, indent=1))
    save_csv(OUT / "selection.csv", pd.DataFrame([dict(date=d, id=i, group=q_, exact=round(float(a), 5), served=int(b), gpu=None if c is None else round(float(c), 5), moved=int(v), requests=int(x[q]["requests"]))
             for q, d in enumerate(days) for i, q_, a, b, c, v in zip(NAMES + ids.tolist(), ["baseline"] * 3 + ["shortlist"] * 32 + ["control"] * 32, ex[q], served[q], [None] * 3 + gp[q].tolist(), x[q]["moved"])]))
    Report().add("transfer", **{q: out[q] for q in ("spearman_of_means", "shortlist_exact", "control_exact", "passed", "winner", "winner_exact", "baselines_exact", "selection")})
    print(json.dumps(out, indent=1))
    if not ok:
        raise SystemExit("THE TRANSFER CHECK FAILED. Nothing is frozen and judgment stays closed.")
    pol, n0, al = Policies(snap["fit"]), [int(np.mean([y["idle"][a] for y in x])) for a in (0, 1)], snap["alpha"][k]
    share = [((1 - al) * pol.share[a] + al * pol.greedy(a, n0[a]) / n0[a]) * np.exp(snap["weight"][k, a]) for a in (0, 1)]
    frozen = dict(at=time.strftime("%Y-%m-%d %H:%M:%S"), id=int(ids[k]), alpha=float(al), r=float(snap["r"][k]), weight=snap["weight"][k].tolist(), zones=Z.tolist(), baseline_order=NAMES, h3_baseline=NAMES[int(base.argmin())],
                  shares_at_mean_idle=dict(idle=n0, share=[(q / q.sum()).tolist() for q in share]), code={q: sha(HERE / q) for q in CODE}, fit=what["fit"], returns=what["returns"], maps=what["maps"], shortlist=what["shortlist"],
                  calendar=sha(OUT / "calendar.json"), selection=snap["tag"], study=what["study"], tables={q: v for q, v in what["data"].items() if not q[:3] == "202" and not q.startswith("speeds-")}, rehearsal=REHEARSAL)
    save_text(OUT / "frozen.json", json.dumps(frozen, indent=1), once=True)
    print("FROZEN", frozen["id"], "h3 against", frozen["h3_baseline"], "\nFROZEN HASH", sha(OUT / "frozen.json"))
