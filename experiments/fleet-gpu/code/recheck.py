"""Compare the GPU scores made with the fixed code against the first run, integer for integer. Run with FLEET_OUT=out-recheck.
python recheck.py is-done | prepare | pilot | search | adopt-gate | adopt-search | finish      exit 0 equal or done, 10 different, anything else is a failure.
Scores are whole seconds: each layout's summed wait. The first search file kept five decimals of the average, which still fixes the sum."""
from store import *
FIRST, KEEP = HOME / "out", HOME / "out/first-run"
SAME, OTHER = 0, 10


def seconds(loss, requests, slack=1e-3):
    x = np.asarray(loss, float) * requests
    need(np.abs(x - np.rint(x)).max() < slack, "a score is not a whole number of seconds")
    return np.rint(x).astype(np.int64)


def note(**k):
    p = FIRST / "recheck.json"
    x = json.loads(p.read_text()) if p.exists() else {}
    save_text(p, json.dumps(x | k, indent=1))
    print(json.dumps(k, indent=1), flush=True)


def pilot():
    new = dict(np.load(OUT / "pilot_gpu.npz"))
    r = int(new["requests"])
    try:
        old = dict(np.load(FIRST / "pilot_gpu.npz"))
        a, b = (np.concatenate([x["loss"], x["base_loss"]]) for x in (old, new))
        bad = seconds(a, r) != seconds(b, r)
        bad |= np.concatenate([old["served"], old["base_served"]]) != np.concatenate([new["served"], new["base_served"]])
        n, pairs = int(bad.sum()), int((old["pairs"] != new["pairs"]).sum())
        note(pilot=dict(compared=len(a), different=n, ids=np.flatnonzero(bad)[:20].tolist(), comparisons_different=pairs, largest_change_seconds=int(np.abs(seconds(a, r) - seconds(b, r)).max())))
    except (OSError, ValueError, KeyError, EOFError, RuntimeError) as e:
        note(pilot=dict(compared=0, different=None, reason=f"the first run cannot be read: {e}"))
        n = 1
    return SAME if n == 0 else OTHER


def search():
    new, m1 = dict(np.load(OUT / "search_raw.npz")), dict(np.load(OUT / "search_maps.npz"))
    dates, r = new["dates"].tolist(), new["requests"]
    need((r < 90000).all(), "too many requests for five decimals")
    try:
        t, m0 = pd.read_csv(FIRST / "search_scores.csv"), dict(np.load(FIRST / "search_maps.npz"))
        need(len(t) == len(new["loss"]) and m0["dates"].tolist() == dates and (t.id == np.arange(len(t))).all(), "the first search has another shape")
        old = np.column_stack([seconds(t[f"loss_{d}"], k, .46) for d, k in zip(dates, r)])
        layout = np.array([(m0[k] != m1[k]).reshape(len(t), -1).any(1) for k in ("alpha", "r", "weight")]).any(0)
        layout |= (t.target != pd.read_csv(OUT / "search_scores.csv", usecols=["target"]).target).to_numpy()
        got = np.column_stack([t[f"served_{d}"] for d in dates]) != new["served"]
        moved = np.column_stack([t[f"moved_{d}"] for d in dates]) != new["moved"]
        score = old != seconds(new["loss"], r)
        bad, short = (score | got | moved), [json.loads((p / "shortlist.json").read_text()) for p in (FIRST, OUT)]
        list_ok = all(short[0][k] == short[1][k] for k in ("top", "control"))
        n = int(bad.sum()) + int(layout.sum()) + (not list_ok)
        note(search=dict(compared=int(bad.size), different=int(bad.sum()), by_evening={d: int(v) for d, v in zip(dates, bad.sum(0)) if v}, by_round=bad.reshape(4, -1).sum(1).tolist(), layouts_different=int(layout.sum()),
                         same_layout_other_score=int(bad[~layout].sum()), largest_change_seconds=int(np.abs(old - seconds(new["loss"], r))[~layout].max(initial=0)), same_shortlist=list_ok))
    except (OSError, ValueError, KeyError, EOFError, RuntimeError) as e:
        note(search=dict(compared=0, different=None, reason=f"the first run cannot be read: {e}"))
        n = 1
    return SAME if n == 0 else OTHER


def adopt(names):
    """Put the corrected files in place of the first ones. The first ones are kept in out/first-run."""
    KEEP.mkdir(exist_ok=True)
    for k in names:
        if (FIRST / k).exists() and not (KEEP / k).exists():
            save_bytes(KEEP / k, (FIRST / k).read_bytes())
        save_bytes(FIRST / k, (OUT / k).read_bytes())
        need(sha(FIRST / k) == sha(OUT / k), f"{k} was not copied whole")
        print("adopted corrected", k, flush=True)


if __name__ == "__main__":
    need(OUT != FIRST, "set FLEET_OUT to the recheck folder")
    what = sys.argv[1]
    engine = digest([sha(HERE / k) for k in ("gpu.py", "greedy.cu", "greedy.so", "search.py")])
    if what == "is-done":
        p = FIRST / "recheck.json"
        x = json.loads(p.read_text()) if p.exists() else {}
        raise SystemExit(0 if x.get("engine") == engine and x.get("maps") == sha(FIRST / "search_maps.npz") else 1)
    elif what == "finish":
        note(engine=engine, maps=sha(FIRST / "search_maps.npz"))
        x = json.loads((FIRST / "recheck.json").read_text())
        r = Report()
        r.path = FIRST / "run.json"
        r.add("gpu recheck", **x)
    elif what == "prepare":
        note(pilot=None, search=None, gate="as first run", kept="first search")
        for k in ("fit.npz", "calendar.json", "gate.json", "pilot_maps.npz", "pilot_exact.npz", "pilot_base.json"):
            save_bytes(OUT / k, (FIRST / k).read_bytes())
    elif what == "pilot":
        raise SystemExit(pilot())
    elif what == "search":
        raise SystemExit(search())
    elif what == "adopt-gate":
        adopt(("pilot_gpu.npz", "gate.json", "pilot.csv", "pilot.svg", "pilot.png"))
        note(gate="redone from the corrected pilot scores")
    elif what == "adopt-search":
        adopt(("search_raw.npz", "search_scores.csv", "search_maps.npz", "shortlist.json"))
        for p in sorted(FIRST.glob("select-*.npz")) + sorted(FIRST.glob("select_gpu.npz")):      # made from the old shortlist
            KEEP.joinpath("selection").mkdir(exist_ok=True)
            p.rename(KEEP / "selection" / p.name)
            print("discarded", p.name, flush=True)
        note(kept="corrected search")
    else:
        raise SystemExit("unknown step")
