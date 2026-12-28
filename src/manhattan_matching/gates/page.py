"""Pack the judged results for the website. Computes nothing new except daily values. Run where the replay tables are, after analyze2.py all."""
import json

import numpy as np
from analyze2 import R, adds, g1, load, old

res = json.loads((R / "results.json").read_text())
fleet = json.loads((R / "fleet.json").read_text())
fleet["match"] = json.loads((R / "match.json").read_text())["match"]
res["match"] = g1("match")
two = lambda v: round(float(v), 2)  # noqa: E731


def shares(study, key):
    a, _, _ = adds(study)
    d = a.groupby("date")[["net", "own"]].sum()
    g = res[key]
    return dict(own=two(g["every"]["own"]), net=two(g["every"]["gain"]), ratio=g["new"]["ratio"], interval=g["new"]["interval"], known=g["known"], every=g["every"], minutes=g["minutes"], verdict=g["verdict"],
                fleet=int(a.fleet.iloc[0]), replays=len(a), areas=g["areas"], luck=g["luck"], bins=g["bins"], daily=[[k, round(v.net / v.own, 3), int(not old(k))] for k, v in d.iterrows()])


def refusal():
    x = load("refuse")
    out = []
    for (both, picky), g in x.groupby(["both", "picky"]):
        s = g.sum(numeric_only=True)
        who = {}
        for n in ("picky", "rest"):
            if s[f"{n}_cars"]:
                who[n] = dict(trips=two(s[f"{n}_trips"] / s[f"{n}_cars"]), pay=two(s[f"{n}_pay"] / s[f"{n}_cars"]), ride=two(s[f"{n}_ride_s"] / 60 / s[f"{n}_cars"]))
        out.append(dict(both=both, picky=picky, missed=[two(100 * (1 - s[f"served{k}"] / s[f"riders{k}"])) for k in range(4)], rides=round(sum(s[f"served{k}"] for k in range(4)) / len(g)),
                        minutes=round(sum(s[f"minutes{k}"] for k in range(4)) / len(g)), who=who))
    return out


r = load("rules")
runs = dict(add=len(load("add")), light=len(load("light")), match=len(load("match")), arrivals=len(load("arrivals")), move=len(load("move")), best=len(load("best")), rules=len(r), refuse=len(load("refuse")), fleet=len(load("fleet")))
out = dict(main=fleet["main"], comparison=fleet["comparison"], match=fleet["match"], reached=fleet["reached"], fleets=fleet["table"], runs=runs, p3=shares("add", "g1"), p3b=shares("light", "light"), p3m=shares("match", "match"), g2=res["g2"], g3=res["g3"], g4=res["g4"],
           g5={k: v for k, v in res["g5"].items() if k != "table"}, p6=dict(res["g5"]["table"], zones=[str(z) for z in res["g5"]["table"]["zones"]]), taste=refusal())
q = r[(r.back == "measured") & (r.fleet == fleet["main"])].pivot_table(index="date", columns="both", values="served")
out["g2daily"] = [[k, round(float(v[1.1] - v[0.])), int(not old(k))] for k, v in q.iterrows()]
(R / "page.json").write_text(json.dumps(out, default=float))
print({k: v for k, v in out.items() if k in ("main", "comparison", "reached", "runs")})
