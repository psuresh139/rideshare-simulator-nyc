"""Compare every number printed on the site with the sealed study files. Run: python3 tools/check.py"""
import base64, csv, gzip, json, re, sys
from collections import Counter
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
REPO = SITE.parent
REL = Path.home() / "uber-data/releases/thickness-9cb754af4c69/reports/thickness"   # the sealed release, or the copies kept in the public folder
if not REL.exists(): REL = REPO / "reports/thickness"
html, js = (SITE / "index.html").read_text(), (SITE / "src/content.js").read_text()
page = re.sub(r"<[^>]+>", " ", html) + js + (SITE / "src/main.js").read_text()
bad = []


def ok(name, shown, value):
    """shown must appear on the page, and value must round to it."""
    want = float(re.sub(r"[^\d.\-]", "", shown))
    places = len(shown.split(".")[1].rstrip("×% ")) if "." in shown else 0
    good = shown in page and abs(round(float(value) + 1e-9, places) - want) < 10 ** -places * .51
    print("ok  " if good else "FAIL", name, shown, round(float(value), 4))
    if not good: bad.append(name)


def pack(n):
    raw = gzip.decompress(base64.b64decode((SITE / f"data/{n}.js").read_text().split('"')[3]))
    k = int.from_bytes(raw[:4], "little")
    return json.loads(raw[4:4 + k])


rows = lambda p: list(csv.DictReader(open(p)))
says = lambda p, *s: [ok(f"{p.name}: {t}", d, v) for t, d, v in s if t in p.read_text() or bad.append(f"{p.name} lacks {t}")]

w = pack("worlds-index")["meta"]["worlds"]; e = pack("evidence")["meta"]; g = pack("graphs")["meta"]["graphs"]; core = pack("core")["arrays"]
ok("scored riders", "28,102", w["split"]["riders"]); ok("missed", "3,161", w["split"]["riders"] - w["split"]["served"]); ok("proofs", "3,161", len(g))
ok("pooled gained", "1,385", w["pooled"]["gained"]); ok("pooled lost", "1,167", w["pooled"]["lost"]); ok("pooled net", "218", w["pooled"]["gained"] - w["pooled"]["lost"])
z = w["plus10-163"]; ok("Midtown North own", "46", z["ownTrips"]); ok("Midtown North net", "26", z["gained"] - z["lost"]); ok("evenings packed", "66", len(w))
first = Counter(x["first"] for x in g.values()); [ok("reason " + k, s, first[k]) for k, s in (("h", "2158"), ("r", "564"), ("d", "439"))]
for f in ("4000", "6000"): ok("app cut worse on days at " + f, "11", sum(d["H1"] > 0 for d in e["fragmentDays"][f]))
F, A = e["fragmentation"]["4000"], e["atlas"]["4000"]
[ok("H1", s, v) for s, v in zip(("7.1", "4.3", "9.8"), (F["H1"]["mean"], *F["H1"]["interval"]))]
[ok("H2", s, -v) for s, v in zip(("1.2", "1.6", "0.6"), (F["H2"]["mean"], *F["H2"]["interval"]))]
[ok("H3", s, v) for s, v in zip(("0.79", "0.56", "1.03"), (A["ratio"], *A["interval"]))]
ok("H4", "0.64", e["gain"]["4000"]["spearman"]); ok("H4 at 6000", "0.46", e["gain"]["6000"]["spearman"])
ok("what-if replays", "2,904", len(rows(REL / "data/atlas.csv")))
c = json.loads((REL / "data/core-cuda.json").read_text())["timings"]; t = lambda k: (c[k]["cpu"]["median_ms"], c[k]["device"]["median_ms"])
ok("GPU sweep", "41×", t("full_atlas_4000")[0] / t("full_atlas_4000")[1])
[ok("GPU ms", s, v) for s, v in zip((".60", "1.10", "146.9", "49.2", "3918", "94.4"), (*t("links_1"), *t("links_64"), *t("full_atlas_4000")))]
ok("directed segments", "12,251", core["arcU"][2][0]); ok("corners", "6,387", core["nodeXY"][2][0]); ok("buildings", "44,489", pack("buildings")["arrays"]["height"][2][0])
ok("split runs", "2,277", len(rows(REPO / "reports/split/runs.csv")))
b = e["fleet"]; ok("wait low", "10", min(x["wait_mean"] for x in b)); ok("wait high", "20", max(x["wait_mean"] for x in b)); ok("rides low", "0.6", -max(x["completion_mean"] for x in b)); ok("rides high", "0.9", -min(x["completion_mean"] for x in b))
T, R = REL / "REPORT.md", REPO / "reports"
says(T, ("428,216,061", "428", 428.216), ("10,517,760", "10.8", (10517760 + 294912) / 1e6), ("9,321", "9,321", 9321), ("14,400 and 5,760", "20,160", 20160), ("972 replays", "972", 972))
says(R / "split/REPORT.md", ("39,024,511", "39 million", 39.02), ("14.8% over 76,251", "14.8", 14.8), ("25.7% at city speed", "25.7", 25.7))
says(REPO / "docs/planning/THICKNESS_AUDITS.md", ("3,142,611", "3.14", 3.1426), ("19,683", "19,683", 19683))
runs = [("MIDSUMMER_CAMPAIGN_REPORT.md", "1,000/1,000", 1000), ("MIDSUMMER_NEXTWORLD_REPORT_V2.md", "1,100 full-horizon", 1100), ("MIDSUMMER_CONTROLS_REPORT_V3.md", "800 full-horizon", 800), ("MIDSUMMER_FRONTIER_REPORT_V4.md", "4,960 full-horizon", 4960), ("MIDSUMMER_COVERAGE_REPORT_V5.md", "2,136 full-horizon", 2136), ("DISPATCH_TARGET_CONFIRMATION_REVIEW.md", "576 study runs", 576)]
for f, s, _ in runs:
    if s not in (R / f).read_text(): bad.append(f)
ok("policy runs", "10,572", sum(r[2] for r in runs))

# The 118-evening study, worked out again from the raw replays without the analysis code
M = json.loads((SITE / "data/moves.js").read_text().split("=", 1)[1].rstrip(";\n"))
if M.get("fixture"): bad.append("data/moves.js is a placeholder")
else:
    G, B = REPO / "reports/gates", REPO / "reports/robust"
    table = lambda f: list(csv.DictReader(gzip.open(f, "rt")))
    new = lambda x: not "2024-01" <= x["date"] < "2024-03"
    net = lambda x: float(x["gained"]) - float(x["lost"])
    avg = lambda v: sum(v) / len(v)
    def near(name, a, b, tol=.006):
        print("ok  " if abs(a - b) <= tol else "FAIL", name, round(a, 4), round(b, 4))
        if abs(a - b) > tol: bad.append(name)
    # Three fleet sizes: ten added cars, cancelled arrivals, chosen moves
    for f in M["sizes"]:
        d, at = G / ("data" if f == 10000 else f"data{f}"), M["at"][str(f)]
        added = table(G / "data/match.csv.gz" if f == 7000 else d / "add.csv.gz"); ref = {}
        for r in added:
            if r["kind"] == "instant" and r["origin"] == r["dest"]: ref.setdefault(r["date"], []).append(net(r))
        ref = {k: avg(v) for k, v in ref.items()}
        t = [r for r in added if r["kind"] == "add"]
        if len({r["date"] for r in t}) != 118 or any("2024-03" <= r["date"] < "2024-05" for r in t) or {int(r["fleet"]) for r in t} != {f}: bad.append(f"evenings or fleet at {f}")
        near(f"{f}: gain", avg([net(r) - ref[r["date"]] for r in t]), at["ten"]["net"]); near(f"{f}: own trips", avg([float(r["own"]) for r in t]), at["ten"]["own"])
        near(f"{f}: ratio", sum(net(r) - ref[r["date"]] for r in t if new(r)) / sum(float(r["own"]) for r in t if new(r)), at["ten"]["ratio"])
        t = [r for r in table(d / "arrivals.csv.gz") if new(r)]
        near(f"{f}: cancelled arrivals", sum(ref[r["date"]] - net(r) for r in t) / sum(float(r["own_before"]) for r in t), at["g3"]["new"]["ratio"])
        t = {}
        for r in table(d / "best.csv.gz"):
            if new(r): t.setdefault(r["date"], []).append(net(r) - ref[r["date"]])
        near(f"{f}: chosen moves", avg([avg(v) for v in t.values()]), at["g5"]["new"]["mean"])
        for k in ("ten", "g3", "g4", "g5"):
            if (at[k]["verdict"] != "held") != (f == 5000 and k in ("g4", "g5")): bad.append(f"the page misstates which tests held at {f}: {k}")
    if M["at"]["10000"]["ends"] != dict(north=M["at"]["10000"]["ends"]["north"], downtown=100, areas=6): bad.append("best moves at 10,000 do not all end in Lower Manhattan")
    # Every size and every changed assumption: rides under one pool less rides under two apps
    raw = lambda n: [r for f in sorted(B.glob(f"{n}*.csv.gz")) for r in table(f)]
    def lost(x):
        d = {}
        for r in x:
            if new(r): d.setdefault((r["date"], r["seed"]), {})[float(r["both"])] = float(r["served"])
        if len({k[0] for k in d}) != 94: bad.append("evenings in a robustness run")
        return avg([v[1.1] - v[0.] for v in d.values()])
    seeds, U, gap = raw("seeds"), M["sure"], {}
    for f, v in U["fleets"].items():
        x = [r for r in seeds if r["fleet"] == f]; q = [r for r in x if new(r) and float(r["both"]) == 0]
        near(f"rides lost at {f}", lost(x), v["rides"]); near(f"pickup at {f}", avg([float(r["pickup_median"]) for r in q]), U["fit"][f]["pickup_median"])
        near(f"share served at {f}", sum(float(r["served"]) for r in q) / sum(float(r["riders"]) for r in q), U["fit"][f]["served_share"])
        gap[int(f)] = abs(avg([float(r["pickup_median"]) - float(r["recorded_median"]) for r in q]))
    if min(gap, key=gap.get) != U["fitted"]: bad.append("size that fits pickup times")
    for n, keys in (("limits", ("patience", "reach", "step")), ("starts", ("start",))):
        x = raw(n)
        for v in U[n]: near(f"{n} {[v[k] for k in keys]} at {v['fleet']}", lost([r for r in x if int(r["fleet"]) == v["fleet"] and all(r[k] == str(v[k]) for k in keys)]), v["rides"])
    every = [*U["fleets"].values(), *U["limits"], *U["starts"]]; print(len(every), "versions of the evening, each with an interval above zero:", all(v["interval"][0] > 0 for v in every))
    if any(v["interval"][0] <= 0 for v in every) or U["verdict"] != "held": bad.append("the split did not cost rides in every version")
    lead, size = html[html.index('id="evening"'):html.index('class="bar"')], [v["rides"] for v in U["fleets"].values()]
    for name, value in (("least", min(size)), ("most", max(size))):
        if not re.search(rf"\b{round(value)}\b", lead): bad.append(f"the lead does not give the {name} rides lost, {round(value)}")
    v = {x["fleet"]: x["rides"] for x in U["limits"] if x["patience"] == 300}
    if not all(v[f] >= 2 * U["fleets"][str(f)]["rides"] for f in v): bad.append("the loss does not double when riders give up after five minutes")
    total = sum(len(table(f)) for f in [*G.glob("data*/*.csv.gz"), *B.glob("*.csv.gz")])
    ok("all runs", f"{total:,}", sum(M["runs"].values())) if f"{total:,}" in page else print("ok   all runs", total) if total == sum(M["runs"].values()) else bad.append("total runs")
# Steering on eight Fridays, worked out again from the total for each evening
S = {}
for r in rows(REPO / "experiments/steering-gpu/evidence/judgment-totals.csv"): S.setdefault(r["policy"], {})[r["date"]] = r
mean = lambda v: sum(v) / len(v)
if len(S["stay"]) != 8 or any(d[:7] not in ("2024-09", "2024-10") for d in S["stay"]): bad.append("steering evenings")
wait = {p: {d: float(r["wait"]) / float(r["requests"]) for d, r in v.items()} for p, v in S.items()}
save = {p: mean([wait["stay"][d] - v[d] for d in v]) for p, v in wait.items()}; empty = {p: mean([float(r["seconds"]) / 3600 for r in v.values()]) for p, v in S.items()}
steer = re.findall(r"<b>([\d.]+)</b>", html[html.index('id="steer"'):html.index('id="steer-say"')])
for p, s, h in zip(("once100", "replan100", "simple"), steer[::2], steer[1::2], strict=True): ok(f"steering {p} saved", s, save[p]); ok(f"steering {p} empty hours", h, empty[p])
ok("steering forecast", "90.13", 100 * mean([float(r["coverage1840"]) for r in S["stay"].values()])); ok("simple rule empty driving", "2.6", empty["simple"] / empty["replan100"])
if sum(wait["simple"][d] < wait["replan100"][d] for d in wait["stay"]) != 7: bad.append("Fridays the simple rule won")
if json.loads((REPO / "experiments/steering-gpu/evidence/judgment-report.json").read_text())["summary"]["passed"]: bad.append("the page calls the steering test a fail")
fl = json.loads((REPO / "experiments/steering-gpu/evidence/fleets.json").read_text())
for p, shown in (("replan100", ("0.1", "1", "11.1", "269", "30.7", "847")), ("simple", ("2.5", "265", "16.8", "780", "35.3", "1,186"))):
    for k, f in enumerate(("5000", "7000", "10000")): ok(f"steering {p} at {f}", shown[2 * k], fl[f][p]["saving_vs_stay"]); ok(f"steering {p} hours at {f}", shown[2 * k + 1], fl[f][p]["hours"])
print("\n" + ("FAILED: " + ", ".join(bad) if bad else "Every checked number matches its source.")); sys.exit(bool(bad))
