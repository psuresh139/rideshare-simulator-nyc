"""Which run was right? On every search evening, score layouts whose GPU result changed (or a fixed one if none did) with the plain scalar rule on the CPU.
FLEET_OUT=out-recheck python audit_search.py        One thread, no GPU. Needs the rerun's files here and the first run's kept beside them."""
from fleet import *
from recheck import FIRST, KEEP, seconds

if __name__ == "__main__":
    new, m = dict(np.load(OUT / "search_raw.npz")), dict(np.load(OUT / "search_maps.npz"))
    src = KEEP if (KEEP / "search_scores.csv").exists() else FIRST
    t, m0, pol, r, rows = pd.read_csv(src / "search_scores.csv"), dict(np.load(src / "search_maps.npz")), Policies(fitted()), new["requests"], []
    same = np.array([(m0[k] == m[k]).reshape(len(t), -1).all(1) for k in ("alpha", "r", "weight")]).all(0)      # the same layout in both runs
    for d, date in enumerate(new["dates"].tolist()):
        a, b = seconds(t[f"loss_{date}"], r[d], .46), seconds(new["loss"][:, d], r[d])
        change = np.where(same, np.abs(a - b), 0)
        ids = [int(change.argmax()), int(np.flatnonzero(change)[0])] if change.any() else [0]
        f = Fork(network(), date)
        for i in sorted(set(ids)):
            s = [f.assign(k, pol.candidate(k, f.here[k], m["alpha"][i], m["r"][i], m["weight"][i, k]))[0] for k in (0, 1)]
            true = int(np.rint(wait(f.e, f.scalar(f.movers(s)))[f.e.score].sum()))
            rows.append(dict(date=date, id=i, changed_here=int((change > 0).sum()), same_layouts=int(same.sum()), scalar=true, first=int(a[i]), fixed=int(b[i]), first_right=bool(a[i] == true), fixed_right=bool(b[i] == true)))
            print(rows[-1], flush=True)
    save_csv(FIRST / "search_audit.csv", pd.DataFrame(rows))
    need(all(x["fixed_right"] for x in rows), "THE FIXED CODE DISAGREES WITH THE SCALAR RULE")
    print("AUDIT OK: the fixed run equals the scalar rule on", len(rows), "layouts; the first run did on", sum(x["first_right"] for x in rows))
