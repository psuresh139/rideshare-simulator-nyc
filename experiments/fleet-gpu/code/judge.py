"""Job 04: the frozen map and the three baselines on the 27 judgment evenings, exact engine only.
python judge.py FROZEN_HASH [WORKERS] [redo-set-aside]   The hash is the one freeze.py printed. Any other frozen.json is refused.
A finished evening is never run twice. One that cannot be read, or was made from other inputs, stops the run."""
import fleet
fleet.stage = "judge"
from fleet import *
from check import first_trip
from crew import run_all
RUNS = [("stay", "none"), ("demand", "instant"), ("greedy", "instant"), ("winner", "instant"), ("demand", "driven"), ("greedy", "driven"), ("winner", "driven")]

BLOCKS = ("rows", "sums", "flows", "counts", "swap")


def place(date, size):
    return OUT / f"judge-{date}-{size}.npz"


def facts(date, size):
    return dict(date=date, fleet=size, runs=["/".join(r) for r in RUNS])


def one(job):
    """job: evening, fleet, and the frozen map and fit as the parent read and checked them."""
    date, size, snap = job
    t0 = time.monotonic()
    z = snap["frozen"]
    f, pol = Fork(network(), date, size), Policies(snap["fit"])
    e, s = f.e, f.at
    tg = baseline_targets(pol, f)
    tg["winner"] = [pol.candidate(a, f.here[a], z["alpha"], z["r"], np.array(z["weight"])[a])[0] for a in (0, 1)]
    slot = {k: [f.assign(a, v[a])[0] for a in (0, 1)] for k, v in tg.items()}
    lay = {"stay": NONE} | {k: f.movers(v) for k, v in slot.items()}
    whole = run2.whole(f.n, e, f.c)
    a = f.exact([lay["stay"], lay["demand"], lay["greedy"], lay["winner"]], logs=True)
    b = f.exact([lay["demand"], lay["greedy"], lay["winner"]], mode=1, logs=True)
    need(a[3][0].tobytes() == whole.tobytes(), f"{date}: the untouched replay differs from the study's own")
    logs, drive = np.concatenate([a[3], b[3]]), a[2] + b[2]
    early = np.flatnonzero((s["log"][:, 0] < 0) & (e.r[:, 8] < FORK) & (FORK - e.r[:, 8] < 600))
    rows, sums, flows, counts = [], [], [], []
    app, zone, quarter = e.r[:, 9].astype(int), IX[e.r[:, 2].astype(int)], ((e.r[:, 8] - FORK) // 900).astype(int)
    w, got = np.array([wait(e, x) for x in logs]), logs[:, :, 0] >= 0
    for i, (k, mode) in enumerate(RUNS):
        car, d = lay[k][0], drive[i]
        need(len(car) == len(d) and abs(w[i][e.score].mean() - (a[0][i] if i < 4 else b[0][i - 4])) < 1e-9, f"{date}: two counts of the same wait disagree")
        if mode == "driven":            # nobody is matched before the drive the plan charged them is over
            speed = f.speed[lay[k][1][:, 3].astype(int)]
            r, p, q = e.road, s["cars"][car, :4], lay[k][1]
            x, y = p[:, 0].astype(int), q[:, 0].astype(int)
            far = np.where((x == y) & (p[:, 1] <= q[:, 1]), (q[:, 1] - p[:, 1]) * r[x, 2], (1 - p[:, 1]) * r[x, 2] + np.asarray(f.n.arrive[r[y, 0].astype(int), r[x, 1].astype(int)], float) + q[:, 1] * r[y, 2])
            need(np.array_equal(np.ceil(far / speed).astype(int), d) and (first_trip(logs[i], car) >= FORK + d).all(), f"{date}: a driven car was charged or released wrongly")
        h = [e.score & (e.r[:, 8] < FORK + 3600), e.score & (e.r[:, 8] >= FORK + 3600)]
        served_wait = w[i][e.score & got[i]]
        rides, hours = int((e.score & got[i]).sum() - (e.score & got[0]).sum()), float(d.sum() / 3600)
        rows.append(dict(date=date, fleet=size, map=k, mode=mode, requests=int(e.score.sum()), loss=w[i][e.score].mean(), served=int((e.score & got[i]).sum()), service=(e.score & got[i]).sum() / e.score.sum(),
                         pickup_median=float(np.median(served_wait)), pickup_p90=float(np.percentile(served_wait, 90)), requests_h1=int(h[0].sum()), loss_h1=w[i][h[0]].mean(), requests_h2=int(h[1].sum()), loss_h2=w[i][h[1]].mean(),
                         served_h1=int((h[0] & got[i]).sum()), served_h2=int((h[1] & got[i]).sum()), queue=len(early), queue_loss=w[i][early].mean() if len(early) else np.nan, queue_served=int(got[i][early].sum()),
                         idle_uber=len(f.idle[0]), idle_lyft=len(f.idle[1]), movers=len(car), empty_hours=hours, drive_median=float(np.median(d)) if len(d) else 0., drive_p90=float(np.percentile(d, 90)) if len(d) else 0.,
                         rides_vs_stay=rides, rides_per_empty_hour=rides / hours if hours else np.nan, recorded_median=float(np.median(e.wait[e.score]))))
        for kind, key, m in (("app", app, 2), ("zone", zone, NZ), ("quarter", quarter, 8)):
            j = e.score
            for q, (c, l, g) in enumerate(zip(np.bincount(key[j], minlength=m), np.bincount(key[j], w[i][j], m), np.bincount(key[j], got[i][j], m))):
                sums.append((date, size, k, mode, kind, int(Z[q]) if kind == "zone" else q, int(c), l, int(g)))
        if mode != "driven":
            for A_ in (0, 1):
                after = f.here[A_] if k == "stay" else tg[k][A_]
                counts += [(date, size, k, A_, int(Z[q]), int(f.here[A_][q]), int(after[q])) for q in range(NZ)]
                if k != "stay":
                    v = slot[k][A_]; mv = v >= 0
                    pair = np.bincount(f.zone[A_][mv] * NZ + v[mv] // len(v), minlength=NZ * NZ)
                    flows += [(date, size, k, A_, int(Z[q // NZ]), int(Z[q % NZ]), int(pair[q])) for q in np.flatnonzero(pair)]
    swap = [(date, size, RUNS[i][1], RUNS[j][0], int((e.score & got[i] & ~got[j]).sum()), int((e.score & got[j] & ~got[i]).sum())) for i, c in ((3, (0, 1, 2)), (6, (0, 4, 5))) for j in c]
    save_npz(place(date, size), tag=snap["tag"], **facts(date, size), rows=json.dumps(rows, default=float), sums=json.dumps(sums, default=float), flows=json.dumps(flows), counts=json.dumps(counts), swap=json.dumps(swap))
    contents(place(date, size), snap["tag"], facts(date, size), {k: () for k in BLOCKS})
    print(date, size, round(time.monotonic() - t0, 1), "s", flush=True)
    return date, size

def snapshot(pin):
    """Read the frozen map once, check it against the hash given by hand and against everything it was frozen with."""
    raw = (OUT / "frozen.json").read_bytes()
    need(hashlib.sha256(raw).hexdigest() == pin, "frozen.json is not the file whose hash was given")
    z = json.loads(raw)
    need(z["rehearsal"] == REHEARSAL, "a rehearsal freeze cannot be judged, nor a real one rehearsed")
    need(z["baseline_order"] == ["stay", "demand", "greedy"] and z["h3_baseline"] in z["baseline_order"], "the three baselines are not as planned")
    need(z["zones"] == Z.tolist() and np.shape(z["weight"]) == (2, NZ), "the frozen map does not fit these zones")
    for k, v in z["code"].items():
        need(sha(HERE / k) == v, f"{k} changed after the freeze")
    need(sha(OUT / "calendar.json") == z["calendar"], "the calendar changed after the freeze")
    days = json.loads((OUT / "calendar.json").read_text())["judge"]
    need(REHEARSAL or (len(days) == 27 and days == calendar()["judge"]), "not the 27 judgment evenings")
    need(sha(OUT / "shortlist.json") == z["shortlist"] and sha(OUT / "search_maps.npz") == z["maps"], "shortlist or maps changed since freeze")
    fit = fitted()
    what = identity(days, ("judge.py",), frozen=pin)
    need(what["fit"] == z["fit"] and what["returns"] == z["returns"] and what["study"] == z["study"] and all(what["data"][k] == v for k, v in z["tables"].items()), "the fit, return shares, study code or tables changed after the freeze")
    return days, dict(frozen=z, fit=fit, tag=digest(what)), what


if __name__ == "__main__":
    pin, t = sys.argv[1], time.monotonic()
    strays()
    days, snap, what = snapshot(pin)
    manifest = OUT / "judge_manifest.json"
    if manifest.exists():
        need(digest(json.loads(manifest.read_text())) == snap["tag"], "judgment was started from other inputs")
    else:
        save_text(manifest, json.dumps(what, indent=1), once=True)
    jobs = [(d, s) for s in (7000, 10000) for d in days]
    lost = sorted(p.name for p in (OUT / "broken").glob("judge-*"))
    need(not lost or "redo-set-aside" in sys.argv, f"set aside earlier, and not to be repeated without a decision: {lost}. Add redo-set-aside once that is decided.")
    todo = [j for j in jobs if not finished(place(*j), snap["tag"], facts(*j), {k: () for k in BLOCKS}, redo=False)]
    print(len(jobs) - len(todo), "of", len(jobs), "already complete", flush=True)
    done, info = run_all(one, [(*j, snap) for j in todo], sum(p.stat().st_size for p in shared_tables()) / 2**20, probe=len(todo) - 1, workers=next((int(x) for x in sys.argv[2:] if x.isdigit()), None))
    need([tuple(x) for x in done] == todo, "some evenings did not finish")
    need(digest(snapshot(pin)[2]) == snap["tag"], "an input changed during judgment")
    Report().add("judge", replays=7 * len(jobs), new=7 * len(todo), frozen=pin, tag=snap["tag"], hashes=what["data"], seconds=round(time.monotonic() - t, 1), **info)
    print("done", round(time.monotonic() - t, 1), "s")
