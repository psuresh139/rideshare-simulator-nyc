"""Does the card follow the plain scalar rule exactly? python trace.py scalar|gpu DATE ids..."""
from fleet import *

def layouts(date, ids):
    f, m, pol = Fork(network(), date), np.load(OUT / "pilot_maps.npz"), Policies()
    t = [np.vstack([pol.candidate(a, f.here[a], m["alpha"][i], m["r"][i], m["weight"][i, a]) for i in ids]) for a in (0, 1)]
    if date == PILOT:
        assert np.array_equal(np.hstack(t), m["target"][ids])
    return f, [f.assign(a, t[a]) for a in (0, 1)]

if __name__ == "__main__":
    what, date, ids = sys.argv[1], sys.argv[2], list(map(int, sys.argv[3:]))
    f, s = layouts(date, ids)
    if what == "scalar":
        for k, i in enumerate(ids):
            t = time.monotonic()
            log = f.scalar(f.movers([s[0][k], s[1][k]]))
            np.save(OUT / f"scalar-{date}-{i}.npy", log)
            print("scalar", date, i, round(time.monotonic() - t, 1), "s, wait", wait(f.e, log)[f.e.score].mean(), flush=True)
    else:
        from gpu import *
        with Card("01", "trace check"):
            b = Batch(f)
            t = time.monotonic()
            loss, got, pairs, tr = b.run(s, trace=True)
            took = time.monotonic() - t
        ok = {}
        for k, i in enumerate(ids):
            a = np.load(OUT / f"scalar-{date}-{i}.npy")
            g = b.log(tr[k])
            bad = np.flatnonzero((g != a[:, :3]).any(1))
            lost = wait(f.e, a)[f.e.score].mean()
            ok[i] = dict(riders=f.nr, different=len(bad), loss_equal=bool(abs(loss[k] - lost) < 1e-9), loss=float(loss[k]))
            if len(bad):
                print(i, "first differences", bad[:3], g[bad[:3]].tolist(), a[bad[:3], :3].tolist())
        Report().add("trace", date=date, ids=ids, result=ok, longest_kernel_s=round(b.longest.value, 3))
        print("gpu", date, ok, "pairs per layout", pairs.mean(), "seconds", round(took, 2), "longest kernel", round(b.longest.value, 3))
        assert all(x["different"] == 0 and x["loss_equal"] for x in ok.values()), "TRACE MISMATCH"
