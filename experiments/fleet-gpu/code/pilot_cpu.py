"""Job 01: every pilot layout through the exact engine, one core. Resumes from the last finished block."""
from fleet import *
if __name__ == "__main__":
    f, m, pol = Fork(network(), PILOT), np.load(OUT / "pilot_maps.npz"), Policies()
    s = [f.assign(a, m["target"][:, a * NZ:(a + 1) * NZ]) for a in (0, 1)]
    path = OUT / "pilot_exact.npz"
    x = dict(np.load(path)) if path.exists() else dict(loss=np.full(1024, np.nan), served=np.zeros(1024, int), seconds=np.zeros(1024))
    if not (OUT / "pilot_base.json").exists():
        t = {k: f.movers([f.assign(a, v[a])[0] for a in (0, 1)]) for k, v in baseline_targets(pol, f).items()}
        loss, got, _, _ = f.exact([NONE, t["demand"], t["greedy"]])
        (OUT / "pilot_base.json").write_text(json.dumps({k: dict(loss=float(a), served=int(b), moved=len(c)) for k, a, b, c in zip(("stay", "demand", "greedy"), loss, got, (NONE[0], t["demand"][0], t["greedy"][0]))}))
    t = time.monotonic(); f.exact([]); warm = time.monotonic() - t       # the shared hour before 17:00, paid once per call
    for a in range(0, 1024, 64):
        if np.isfinite(x["loss"][a:a + 64]).all():
            continue
        t = time.monotonic()
        loss, got, _, _ = f.exact([f.movers([s[0][i], s[1][i]]) for i in range(a, a + 64)])
        x["loss"][a:a + 64], x["served"][a:a + 64], x["seconds"][a:a + 64] = loss, got, (time.monotonic() - t - warm) / 64
        np.savez(OUT / "part.npz", **x); (OUT / "part.npz").rename(path)
        print(a, round(x["seconds"][a], 3), "s a layout", flush=True)
    import resource
    Report().add("pilot exact", layouts=1024, seconds_per_layout=float(x["seconds"].mean()), per_core=1 / float(x["seconds"].mean()), times_14=14 / float(x["seconds"].mean()), warm_seconds=warm,
                 live_study_running=study_running(), peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
    print("done", x["seconds"].mean())
