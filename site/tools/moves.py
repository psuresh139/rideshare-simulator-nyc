"""Pack the 118-evening study for the page. Run from the study root: python3 site/tools/moves.py
Three fleet sizes side by side, and the robustness runs over every size."""
import csv
import gzip
import json
from pathlib import Path

D, S = Path("reports/gates/data"), Path("reports/robust")
SIZES, MIDDLE = (5000, 7000, 10000), 7000
folder = lambda f: D if f == 10000 else D.with_name(f"data{f}")  # noqa: E731
rows = lambda f: list(csv.DictReader(gzip.open(f, "rt")))  # noqa: E731
two = lambda v: round(float(v), 2)  # noqa: E731
page = json.loads((D / "page.json").read_text())
sure = json.loads((S / "results.json").read_text())
zones = {r["zone_id"]: r for r in csv.DictReader(open("docs/geography/zones-v1.csv"))}


def refusal(path):
    """Same sums as gates/page.py, over all 118 evenings."""
    x, got = rows(path), []
    for both in (0., .5):
        for picky in (0., .25, .5, .75, 1.):
            g = [r for r in x if float(r["both"]) == both and float(r["picky"]) == picky]
            s = lambda k: sum(float(r[k]) for r in g)  # noqa: E731
            who = {n: dict(trips=two(s(f"{n}_trips") / s(f"{n}_cars")), pay=two(s(f"{n}_pay") / s(f"{n}_cars"))) for n in ("picky", "rest") if s(f"{n}_cars")}
            got.append(dict(both=both, picky=picky, missed=[two(100 * (1 - s(f"served{k}") / s(f"riders{k}"))) for k in range(4)],
                            rides=round(sum(s(f"served{k}") for k in range(4)) / len(g)), minutes=round(sum(s(f"minutes{k}") for k in range(4)) / len(g)), who=who))
    return got


def ends(d):
    """Where the 100 chosen moves start and finish."""
    b = json.loads((d / "best.json").read_text())
    north, south = ("Northern Manhattan", "Harlem/East Harlem"), ("Downtown",)
    part = lambda i, names: sum(zones[str(m[i])]["reporting_group"] in names for m in b)  # noqa: E731
    return dict(north=part(0, north), downtown=part(1, south), areas=len({m[1] for m in b}))


def ten(g, f):
    return dict(fleet=f, own=two(g["every"]["own"]), net=two(g["every"]["gain"]), ratio=g["new"]["ratio"], interval=g["new"]["interval"], evenings=g["every"]["evenings"], areas=g["areas"], luck=g["luck"], verdict=g["verdict"])


at = {}
for f in SIZES:
    d = folder(f)
    res = json.loads((d / "results.json").read_text())
    t = res["g5"]["table"]
    at[f] = dict(ten=ten(res["g1"], f), g3=res["g3"], g4=res["g4"], g5={k: v for k, v in res["g5"].items() if k != "table"}, moves=dict(t, zones=[str(z) for z in t["zones"]]), taste=refusal(d / "refuse.csv.gz"), ends=ends(d))
assert at[10000]["taste"] == [{**t, "who": {k: {a: v[a] for a in ("trips", "pay")} for k, v in t["who"].items()}} for t in page["taste"]]
assert at[7000]["ten"]["net"] == page["p3m"]["net"]
old = json.loads(Path("reports/moves/data/results.json").read_text())   # the 24-evening study
count = lambda d, k: len(rows(d / f"{k}.csv.gz")) if (d / f"{k}.csv.gz").exists() else 0  # noqa: E731
runs = {k: sum(count(folder(f), k) for f in SIZES) for k in ("add", "light", "match", "arrivals", "move", "best", "rules", "refuse", "fleet")}
runs["robust"] = sum(len(rows(f)) for f in S.glob("*.csv.gz"))
out = dict(match=page["match"], p3=page["p3"], p3m=page["p3m"], main=page["main"], middle=MIDDLE, sizes=list(SIZES), at=at, sure={k: sure[k] for k in ("fleets", "limits", "starts", "fit", "verdict", "fitted")}, g2=dict(verdict=page["g2"]["verdict"], rides=page["g2"][f"measured-{page['main']}-new"]["rides"]),
           p5=dict(old["p5"]["net"], fewer=old["p5"]["fewer"], verdict=old["p5"]["verdict"]), known=page["p3"]["known"]["evenings"], runs=runs)
Path("site/data/moves.js").write_text("LAB.moves = " + json.dumps(out, separators=(",", ":")) + ";\n")
print(len(json.dumps(out)) // 1024, "KB", sum(runs.values()), "runs", {f: a["ends"] for f, a in at.items()})
