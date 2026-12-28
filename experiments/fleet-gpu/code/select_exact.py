"""Job 03, CPU: the 64 frozen candidates and the three baselines on every selection evening, exact engine. python select_exact.py [WORKERS]"""
import fleet
fleet.stage = "select"
from fleet import *
from crew import run_all
SHAPES = dict(loss=(67,), served=(67,), moved=(67,), requests=(), idle=(2,))


def slots(f, pol, snap):
    """Every candidate's assignment for one evening, per app."""
    return [f.assign(a, pol.candidate(a, f.here[a], snap["alpha"], snap["r"], snap["weight"][:, a])) for a in (0, 1)]


def snapshot():
    """Read the shortlist, its maps, the fit and the calendar once, check they belong together, and name the whole set with one digest."""
    raw = (OUT / "shortlist.json").read_bytes()
    s = json.loads(raw)
    need(sha(OUT / "search_maps.npz") == s["maps"], "the search maps are not the ones the shortlist was made from")
    ids = s["top"] + s["control"]
    need(len(s["top"]) == len(s["control"]) == 32 and len(set(ids)) == 64, "the shortlist is not 32 plus 32 different maps")
    days = json.loads((OUT / "calendar.json").read_text())["select"]
    need(REHEARSAL or days == calendar()["select"], "the selection calendar has changed")
    with np.load(OUT / "search_maps.npz", allow_pickle=False) as m:
        snap = dict(ids=np.array(ids), **{k: m[k][ids] for k in ("alpha", "r", "weight")}, fit=fitted())
    what = identity(days, ("select_exact.py",), shortlist=hashlib.sha256(raw).hexdigest(), maps=s["maps"], ids=ids)
    return days, snap | dict(tag=digest(what)), what


def place(date):
    return OUT / f"select-{date}.npz"


def facts(date, snap):
    return dict(date=date, fleet=7000, ids=snap["ids"])


def one(job):
    date, snap = job
    t = time.monotonic()
    f, pol = Fork(network(), date), Policies(snap["fit"])
    x = slots(f, pol, snap)
    base = baseline_targets(pol, f)
    runs = [NONE] + [f.movers([f.assign(a, base[k][a])[0] for a in (0, 1)]) for k in ("demand", "greedy")] + [f.movers([x[0][i], x[1][i]]) for i in range(64)]
    _, _, _, log = f.exact([NONE], logs=True)
    need(log[0].tobytes() == run2.whole(f.n, f.e, f.c).tobytes(), f"{date}: the untouched replay differs from the study's own")
    loss, got, _, _ = f.exact(runs)
    save_npz(place(date), tag=snap["tag"], **facts(date, snap), loss=loss, served=got, moved=[len(r[0]) for r in runs], requests=f.e.score.sum(), idle=[len(i) for i in f.idle])
    contents(place(date), snap["tag"], facts(date, snap), SHAPES)
    print(date, round(time.monotonic() - t, 1), "s", flush=True)
    return date


if __name__ == "__main__":
    t = time.monotonic()
    strays()
    days, snap, what = snapshot()
    save_text(OUT / "select_manifest.json", json.dumps(what, indent=1))
    todo = [d for d in days if not finished(place(d), snap["tag"], facts(d, snap), SHAPES)]
    print(len(days) - len(todo), "evenings already complete,", len(todo), "to do:", *todo, flush=True)
    done, info = run_all(one, [(d, snap) for d in todo], sum(p.stat().st_size for p in shared_tables()) / 2**20, workers=int(sys.argv[1]) if len(sys.argv) > 1 else None)
    need(done == todo, "some evenings did not finish")
    need(digest(snapshot()[2]) == snap["tag"], "an input changed while the evenings were running")
    Report().add("select exact", evenings=len(days), new=len(todo), tag=snap["tag"], hashes=what["data"], seconds=round(time.monotonic() - t, 1), **info)
    print("done", round(time.monotonic() - t, 1), "s")
