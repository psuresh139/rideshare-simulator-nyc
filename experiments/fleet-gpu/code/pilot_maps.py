"""Job 01: draw 1,024 distinct pilot layouts. No scores are read or made here."""
from fleet import *
if __name__ == "__main__":
    f, pol = Fork(network(), PILOT), Policies()
    par, target, seen, tries = [], [], set(), 0
    for i in range(1024):
        g = np.random.default_rng([SEED, 1, 0, i])
        for _ in range(100):
            alpha, r, w = draw(g)
            t = np.concatenate([pol.candidate(a, f.here[a], alpha, r, w[a])[0] for a in (0, 1)])
            if t.tobytes() not in seen:
                break
            tries += 1
        else:
            raise SystemExit(f"no distinct layout for {i}")
        seen.add(t.tobytes()); par.append((alpha, r, w)); target.append(t)
    target = np.array(target)
    np.savez(OUT / "pilot_maps.npz", alpha=[p[0] for p in par], r=[p[1] for p in par], weight=np.array([p[2] for p in par]), target=target, id=np.arange(1024), here=np.concatenate(f.here), zones=Z)
    s = [f.assign(a, target[:, a * NZ:(a + 1) * NZ]) for a in (0, 1)]
    moved = sum((x >= 0).sum(1) for x in s)
    Report().add("pilot maps", redraws=tries, idle=[len(x) for x in f.idle], moved=[int(moved.min()), float(np.median(moved)), int(moved.max())])
    print("maps", len(seen), "redraws", tries, "idle", [len(x) for x in f.idle], "moved", moved.min(), np.median(moved), moved.max())
