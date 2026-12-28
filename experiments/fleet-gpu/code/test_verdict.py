"""verdict.py and chart.py on made-up judged evenings, checked against sums done another way. Needs no box and no trip data.
python code/test_verdict.py            from experiments/fleet-gpu"""
import ast
import datetime as dt
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CODE = Path(__file__).resolve().parent
TMP = Path(tempfile.mkdtemp())
shutil.copytree(CODE, TMP / "code", ignore=shutil.ignore_patterns("*.so", "__pycache__"))
os.environ["FLEET_OUT"] = "case"
sys.path.insert(0, str(TMP / "code"))
sys.dont_write_bytecode = True
from store import *  # noqa: E402,F403

RUNS = [("stay", "none"), ("demand", "instant"), ("greedy", "instant"), ("winner", "instant"), ("demand", "driven"), ("greedy", "driven"), ("winner", "driven")]
ZONES = [int(x.split(",")[0]) for x in (CODE / "../../../docs/geography/zones-v1.csv").read_text().splitlines()[1:] if ",True," in x]


def tuesdays_to_thursdays():
    d = [dt.date(2024, 9, 1) + dt.timedelta(i) for i in range(61)]
    return [str(x) for x in d if x.weekday() in (1, 2, 3)]


def world(out, days, wait_of, served_of, riders_of, h3="demand"):
    """wait_of(run index, evening index, quarter) is the average wait there. Everything else follows from it."""
    out.mkdir(exist_ok=True)
    save_text(out / "calendar.json", json.dumps(dict(judge=days)))
    frozen = dict(id=out.name, baseline_order=["stay", "demand", "greedy"], h3_baseline=h3, rehearsal=True, calendar=sha(out / "calendar.json"), code={k: sha(TMP / "code" / k) for k in ("store.py", "verdict.py")})
    save_text(out / "frozen.json", json.dumps(frozen))
    pin = sha(out / "frozen.json")
    save_text(out / "judge_manifest.json", json.dumps(dict(frozen=pin, days=days)))
    tag = digest(dict(frozen=pin, days=days))
    for s in (7000, 10000):
        for i, d in enumerate(days):
            rows, sums, counts = [], [], []
            n = riders_of(i)                                      # requests in each of the 8 quarters
            for r, (k, mode) in enumerate(RUNS):
                w, g = np.array([wait_of(r, i, q) for q in range(8)], float), np.array([served_of(r, i, q) for q in range(8)])
                tot, req = float((w * n).sum()), int(n.sum())
                half = lambda a, b: float((w * n)[a:b].sum() / max(1, n[a:b].sum()))  # noqa: E731
                rows.append(dict(date=d, fleet=s, map=k, mode=mode, requests=req, loss=tot / req, served=int(g.sum()), service=g.sum() / req, pickup_median=200., pickup_p90=400., requests_h1=int(n[:4].sum()), loss_h1=half(0, 4),
                                 requests_h2=int(n[4:].sum()), loss_h2=half(4, 8), served_h1=int(g[:4].sum()), served_h2=int(g[4:].sum()), queue=3, queue_loss=300., queue_served=2, idle_uber=2000, idle_lyft=500, movers=0, empty_hours=0.,
                                 drive_median=0., drive_p90=0., rides_vs_stay=0, rides_per_empty_hour=None, recorded_median=220.))
                sums += [(d, s, k, mode, "quarter", q, int(n[q]), float(w[q] * n[q]), int(g[q])) for q in range(8)]
                sums += [(d, s, k, mode, "app", a, *((req, tot, int(g.sum())) if a == 0 else (0, 0., 0))) for a in (0, 1)]
                sums += [(d, s, k, mode, "zone", z, *((req, tot, int(g.sum())) if z == ZONES[0] else (0, 0., 0))) for z in ZONES]
                if mode != "driven":
                    counts += [(d, s, k, a, z, 40, 40 + (0 if k == "stay" else (j % 7 - 3) * 9)) for a in (0, 1) for j, z in enumerate(ZONES)]
            save_npz(out / f"judge-{d}-{s}.npz", tag=tag, date=d, fleet=s, runs=["/".join(r) for r in RUNS], rows=json.dumps(rows), sums=json.dumps(sums), counts=json.dumps(counts), flows=json.dumps([(d, s, "winner", 0, ZONES[0], ZONES[1], 5)]),
                     swap=json.dumps([(d, s, "instant", "stay", 9, 4)]))
    return pin


def run(case, pin, ok=True, flags=()):
    p = subprocess.run([sys.executable, *flags, str(TMP / "code/verdict.py"), pin], env=os.environ | {"FLEET_OUT": case}, capture_output=True, text=True)
    assert (p.returncode == 0) == ok, p.stdout[-800:] + p.stderr[-2000:]
    return p


def slow_interval(days, x):
    """The week draw again, one evening at a time."""
    week = [dt.date.fromisoformat(d).isocalendar()[:2] for d in days]
    names = sorted(set(week))
    pick = np.random.default_rng(271224).integers(0, len(names), (20000, len(names)))
    by = [[v for w, v in zip(week, x) if w == k] for k in names]
    m = [np.mean([v for k in row for v in by[k]]) for row in pick]
    return np.percentile(m, 5), np.percentile(m, 2.5), np.percentile(m, 97.5)


def main():
    keys = {k.arg for n in ast.walk(ast.parse((CODE / "judge.py").read_text())) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "append" and getattr(n.func.value, "id", "") == "rows" for k in n.args[0].keywords}
    # 1. Astra's example: evenings of 1 and 9 requests, gains +10 and -2. Headline and breakdown must both say +4.
    days = ["2024-09-03", "2024-09-10"]
    pin = world(TMP / "case", days, lambda r, i, q: 100 - ((10, -2)[i] if r == 3 else 0), lambda r, i, q: 0, lambda i: np.array([(1, 9)[i]] + [0] * 7))
    made = set(json.loads(str(np.load(TMP / "case" / f"judge-{days[0]}-7000.npz")["rows"]))[0])
    assert made == keys, f"made-up rows and judge.py differ: {made ^ keys}"
    run("case", pin)
    b, t = (pd.read_csv(TMP / "case" / f) for f in ("breakdowns.csv", "intervals.csv"))
    q = b[(b.fleet == 7000) & (b["map"] == "winner") & (b["mode"] == "instant")]
    assert abs(t[(t.fleet == 7000) & (t["mode"] == "instant") & (t["map"] == "winner") & (t.against == "stay") & (t.measure == "loss")]["mean"].iloc[0] - 4) < 1e-6
    for kind in ("quarter", "app", "zone"):
        x = q[q.kind == kind]
        assert len(x) == 1 and abs(x.gain_vs_stay.iloc[0] - 4) < 1e-6 and x.evenings.iloc[0] == 2 and x.requests.iloc[0] == 10
    print("1 uneven evenings: headline +4.0, breakdowns +4.0")

    # 2. 27 evenings, noisy, everything should pass; every interval recomputed the slow way
    days = tuesdays_to_thursdays()
    assert len(days) == 27
    noise, extra = np.random.default_rng(1).normal(0, 1, (7, 27, 8)), {0: 0, 1: 12, 2: 11, 3: 16, 4: 6, 5: 5, 6: 9}
    size = np.random.default_rng(2).integers(100, 900, (27, 8))
    w = lambda r, i, q: 250 - extra[r] * (1 - .08 * q) + noise[r, i, q]  # noqa: E731
    g = lambda r, i, q: int(size[i, q] * .93) + (r in (3, 6))  # noqa: E731
    pin = world(TMP / "pass", days, w, g, lambda i: size[i])
    run("pass", pin)
    v, t, b = json.loads((TMP / "pass/verdict.json").read_text()), pd.read_csv(TMP / "pass/intervals.csv"), pd.read_csv(TMP / "pass/breakdowns.csv")
    assert v["H2"]["passed"] and v["H3"]["passed"] and v["H4"]["passed"] and v["rows"] == 378 and v["weeks"] == 9
    mean = lambda r: np.array([sum(w(r, i, q) * size[i, q] for q in range(8)) / size[i].sum() for i in range(27)])  # noqa: E731
    late = lambda r: np.array([sum(w(r, i, q) * size[i, q] for q in range(4, 8)) / size[i, 4:].sum() for i in range(27)])  # noqa: E731
    for mode, a, base, f, m in (("instant", 3, 1, mean, "loss"), ("driven", 6, 0, mean, "loss"), ("instant", 3, 1, late, "loss_h2")):
        x, row = f(base) - f(a), t[(t.fleet == 7000) & (t["mode"] == mode) & (t["map"] == "winner") & (t.against == RUNS[base][0]) & (t.measure == m)].iloc[0]
        assert np.allclose([row["mean"], row.lower5, row.low95, row.high95], [x.mean(), *slow_interval(days, x)], atol=2e-5)
    assert abs(v["H3"]["contrast"]["gain"] - (late(1) - late(3)).mean()) < 1e-9
    x = b[(b.fleet == 7000) & (b["map"] == "winner") & (b["mode"] == "instant") & (b.kind == "quarter")].set_index("key").gain_vs_demand
    assert np.allclose(x, [np.mean([w(1, i, q) - w(3, i, q) for i in range(27)]) for q in range(8)], atol=1e-4)
    print("2 everything passes: H2, H3 and H4 true, means and intervals equal to the slow way")

    # 3. The driven winner loses to Stay, and it fades after 18:00: H2 true, H3 and H4 false
    e3 = {0: 0, 1: 5, 2: 5, 3: 12, 4: -3, 5: -3, 6: -1}
    w3 = lambda r, i, q: 250 - (e3[r] if not (r == 3 and q >= 4) else 4) + .2 * noise[r, i, q]  # noqa: E731
    pin3 = world(TMP / "mixed", days, w3, g, lambda i: size[i])
    run("mixed", pin3)
    v = json.loads((TMP / "mixed/verdict.json").read_text())
    assert (v["H2"]["passed"], v["H3"]["passed"], v["H4"]["passed"]) == (True, False, False)
    # 4. Large gain but 0.3 points of service lost: the guard must fail H2
    pin4 = world(TMP / "guard", days, w, lambda r, i, q: size[i, q] - (int(np.ceil(size[i, q] * .003)) if r == 3 else 0), lambda i: size[i])
    run("guard", pin4)
    assert not json.loads((TMP / "guard/verdict.json").read_text())["H2"]["passed"]
    print("3 and 4 the failing cases fail for the right reason")

    # 5. Refusals
    assert "not the file whose hash" in run("pass", "0" * 64, ok=False).stderr
    assert "will not start" in run("pass", pin, ok=False, flags=("-O",)).stderr
    p = TMP / "pass/judge-2024-09-10-7000.npz"
    good = p.read_bytes()
    p.write_bytes(good[:-40]); run("pass", pin, ok=False)
    p.write_bytes((TMP / "mixed" / p.name).read_bytes()); assert "made from other inputs" in run("pass", pin, ok=False).stderr
    p.write_bytes((TMP / "pass/judge-2024-09-11-7000.npz").read_bytes()); assert "wrong date" in run("pass", pin, ok=False).stderr
    p.write_bytes(good); run("pass", pin)
    print("5 refused: wrong freeze hash, python -O, a cut file, a file from another freeze, a file for another evening")

    out = subprocess.run([sys.executable, str(CODE / "chart.py"), str(TMP / "pass"), str(TMP)], cwd=CODE.parent, capture_output=True, text=True)
    assert out.returncode == 0 and (TMP / "map.svg").stat().st_size > 20000, out.stderr[-1500:]
    print("6 chart drawn:", TMP / "map.png")


if __name__ == "__main__":
    main()
