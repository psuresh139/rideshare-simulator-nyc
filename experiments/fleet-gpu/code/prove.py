"""Was the freed array the cause, and is the fixed code repeatable? Round 0 only: same draws in both runs, no parents.
FLEET_OUT=out-recheck python prove.py list | scalar | cause | repeat | pattern | rebuild       one CPU thread; job 02 pays for the card
cause     the old expression against the new one, upload by upload. With MALLOC_PERTURB_=126 the allocator fills freed memory with a huge number.
pattern   which of the first run's 48 uploads were damaged, from layouts that both runs share
rebuild   put the guessed damage into the fixed code on purpose and ask for the first run's own numbers back"""
from fleet import *
from recheck import FIRST, KEEP, seconds
W = 4096


def runs():
    new = dict(np.load(OUT / "search_raw.npz"))
    src = KEEP if (KEEP / "search_scores.csv").exists() else FIRST
    t, m0, m1 = pd.read_csv(src / "search_scores.csv", nrows=W), dict(np.load(src / "search_maps.npz")), dict(np.load(OUT / "search_maps.npz"))
    dates, r = new["dates"].tolist(), new["requests"]
    need(all(np.array_equal(m0[k][:W], m1[k][:W]) for k in ("alpha", "r", "weight")), "round 0 is not the same draws")
    old = np.column_stack([seconds(t[f"loss_{d}"], k, .46) for d, k in zip(dates, r)])
    return dates, r, m1, old, seconds(new["loss"][:W], r), np.column_stack([t[f"served_{d}"] for d in dates]), new["served"][:W], np.column_stack([t[f"moved_{d}"] for d in dates]), new["moved"][:W]


def slots(f, pol, m, ids):
    return [f.assign(a, pol.candidate(a, f.here[a], m["alpha"][ids], m["r"][ids], m["weight"][ids, a])) for a in (0, 1)]


def keep(**k):
    p = FIRST / "proof.json"
    x = json.loads(p.read_text()) if p.exists() else {}
    save_text(p, json.dumps(x | k, indent=1))
    print(json.dumps(k, indent=1), flush=True)


def worst(old, new):
    return int((old != new).sum(0).argmax())


if __name__ == "__main__":
    what = sys.argv[1]
    dates, r, m, old, new, g0, g1, v0, v1 = runs()
    diff = (old != new) | (g0 != g1) | (v0 != v1)
    pol = Policies(fitted())
    if what == "list":
        keep(round0=dict(layouts=W, layouts_changed=int(diff.any(1).sum()), moved_changed=int((v0 != v1).sum()), evenings=[dict(date=d, requests=int(r[i]), changed=int(diff[:, i].sum()), worse_in_first_run=int((old[:, i] > new[:, i]).sum()),
             total_seconds_mean=round(float(np.abs(old - new)[diff[:, i], i].mean()), 1) if diff[:, i].any() else 0, total_seconds_largest=int(np.abs(old - new)[:, i].max()), per_request_largest=round(float(np.abs(old - new)[:, i].max() / r[i]), 4), served_largest=int(np.abs(g0 - g1)[:, i].max())) for i, d in enumerate(dates)]))
    elif what == "scalar":
        from gpu import *
        d = worst(old, new)
        c = np.flatnonzero(old[:, d] != new[:, d])
        ids = sorted({int(c[int(q * (len(c) - 1))]) for q in (0, .25, .5, .75, 1)} | {int(np.abs(old - new)[:, d].argmax())})
        f = Fork(network(), dates[d])
        s = slots(f, pol, m, ids)
        with Card("02", "proof: traces of changed layouts"):
            b = Batch(f)
            loss, _, _, tr = b.run(s, trace=True)
        rows = []
        for k, i in enumerate(ids):
            log = f.scalar(f.movers([s[0][k], s[1][k]]))
            true = int(np.rint(wait(f.e, log)[f.e.score].sum()))
            rows.append(dict(id=i, riders=f.nr, riders_different=int((b.log(tr[k]) != log[:, :3]).any(1).sum()), scalar=true, fixed=int(new[i, d]), fixed_again=int(seconds(loss[k:k + 1], r[d])[0]), first=int(old[i, d])))
            print(rows[-1], flush=True)
        good = all(x["riders_different"] == 0 and x["scalar"] == x["fixed"] == x["fixed_again"] != x["first"] for x in rows)
        keep(scalar=dict(date=dates[d], passed=good, layouts=rows))
        need(good, "PROOF 2 FAILED")
    elif what == "cause":
        # The same uploads with one difference: whether the coarse copy is still owned when the card reads it. "freed" is the first run's own expression.
        import gpu
        from gpu import *
        real, seen, rows, fill = G.gpu_evening, {}, [], os.environ.get("MALLOC_PERTURB_")
        room = np.zeros(1 << 20, np.float32)

        def freed(*a):
            n = a[0]
            true = np.ctypeslib.as_array(ct.cast(a[5], ct.POINTER(ct.c_float)), (n,))
            sizes = np.ctypeslib.as_array(ct.cast(a[7], ct.POINTER(ct.c_int)), (6,)).tolist()
            address = (true + np.float32(0)).ctypes.data             # the array itself is gone after this line
            code = real(*a[:5], address, a[6], np.array(sizes, np.int32).ctypes.data, *a[8:])
            now = room[:n]                                         # memory taken long before: a fresh copy could land on the freed block and change it
            ct.memmove(now.ctypes.data, address, 4 * n)
            bad = np.flatnonzero(~(now == true))
            seen.update(damaged=len(bad), too_far=int((now[bad] > true[bad] + 1).sum()), first=int(bad[0]) if len(bad) else -1, last=int(bad[-1]) if len(bad) else -1)
            return code
        with Card("02", "proof: old expression against new, upload by upload"):
            for d in np.argsort(-(old != new).sum(0), kind="stable")[:12 if fill else 4]:
                f, ids = Fork(network(), dates[d]), np.arange(0, W, W // 64)
                for turn in range(1 if fill else 8):
                    tg = [pol.candidate(a, f.here[a], m["alpha"][:W], m["r"][:W], m["weight"][:W, a])[ids] for a in (0, 1)]      # the same memory traffic as in the search
                    s = [f.assign(a, tg[a]) for a in (0, 1)]
                    for way in ("freed", "kept"):
                        seen.clear()
                        gpu.G = type("Card", (), dict(gpu_evening=staticmethod(freed if way == "freed" else real), gpu_run=G.gpu_run, gpu_open=G.gpu_open))
                        x = seconds(Batch(f).run(s)[0], r[d])
                        rows.append(dict(date=dates[d], turn=turn, way=way, wrong_scores=int((x != new[ids, d]).sum()), equal_to_first_run=int((x == old[ids, d]).sum()), of=len(ids), **seen))
                        gpu.G = G
                        print(rows[-1], flush=True)
        t = pd.DataFrame(rows)
        keep(**{"cause_filled" if fill else "cause": dict(fill=fill, uploads=t.groupby("way").size().to_dict(), uploads_with_wrong_scores=t[t.wrong_scores > 0].groupby("way").size().to_dict(), rows=rows)})
        need((t[t.way == "kept"].wrong_scores == 0).all(), "THE FIXED WAY GAVE A WRONG SCORE")
    elif what in ("pattern", "rebuild"):
        t0, t1, m0 = pd.read_csv(KEEP / "search_scores.csv"), pd.read_csv(OUT / "search_scores.csv", usecols=["target"]), dict(np.load(KEEP / "search_maps.npz"))
        full = np.column_stack([seconds(t0[f"loss_{d}"], k, .46) for d, k in zip(dates, r)])
        got = np.column_stack([t0[f"served_{d}"] for d in dates])
        x = dict(np.load(OUT / "search_raw.npz"))
        same = (t0["target"] == t1["target"]).to_numpy()
        bad = (full != seconds(x["loss"], r)) | (got != x["served"])
        table = [[int((bad[k * W:k * W + W, d] & same[k * W:k * W + W]).sum()) for k in range(4)] for d in range(len(dates))]
        shared = [int(same[k * W:k * W + W].sum()) for k in range(4)]
        if what == "pattern":
            keep(pattern=dict(shared_layouts=shared, changed={d: v for d, v in zip(dates, table)}))
            raise SystemExit
        import gpu
        from itertools import combinations
        from gpu import *
        real, hide, rows = G.gpu_evening, [], []

        def hidden(*a):
            far = np.ctypeslib.as_array(ct.cast(a[5], ct.POINTER(ct.c_float)), (a[0],)).copy()
            far[hide] = 1e30
            code = real(*a[:5], far.ctypes.data_as(P), *a[6:])
            return code if len(far) else -1                          # far is still owned here
        sets = [list(c) for n in range(1, 5) for c in combinations((0, 2, 4, 6), n)]      # a freed block starts with four pointers; their low halves are entries 0, 2, 4, 6
        with Card("02", "proof: the first run's numbers rebuilt from the damage"):
            gpu.G = type("Card", (), dict(gpu_evening=staticmethod(hidden), gpu_run=G.gpu_run, gpu_open=G.gpu_open))
            for d in range(len(dates)):
                f = None
                for k in np.flatnonzero(table[d]).tolist():
                    f = f or Fork(network(), dates[d])
                    at = np.arange(k * W, k * W + W)
                    tg = [pol.candidate(a, f.here[a], m0["alpha"][at], m0["r"][at], m0["weight"][at, a]) for a in (0, 1)]
                    few = np.unique(np.r_[np.flatnonzero(bad[at, d] & same[at])[:32], np.arange(0, W, W // 32)])
                    s, hits = [f.assign(a, tg[a][few]) for a in (0, 1)], {}
                    for c in sets:
                        hide[:] = c
                        y = Batch(f).run(s)
                        hits[tuple(c)] = int(((seconds(y[0], r[d]) == full[at[few], d]) & (y[1] == got[at[few], d])).sum())
                    best = max(hits, key=hits.get)                   # the smallest set among equals: sets are listed by size
                    hide[:] = best
                    b, equal = Batch(f), 0
                    for i in range(0, W, 512):
                        y = b.run([f.assign(a, tg[a][i:i + 512]) for a in (0, 1)])
                        equal += int(((seconds(y[0], r[d]) == full[at[i:i + 512], d]) & (y[1] == got[at[i:i + 512], d])).sum())
                    rows.append(dict(date=dates[d], round=k, hidden=list(best), tried=len(few), hits=hits[best], next_best=sorted(hits.values())[-2], layouts=W, equal_to_first_run=equal))
                    print(rows[-1], flush=True)
            gpu.G = G                                                # before the card is let go: clean-up needs the real one
        keep(rebuild=dict(uploads=len(rows), rebuilt=sum(x["equal_to_first_run"] == W for x in rows), rows=rows))
    elif what == "repeat":
        from gpu import *
        forks, bad = [Fork(network(), d) for d in dates], {}
        al = np.zeros((W, len(dates)), np.int64)
        with Card("02", "proof: round 0 a second time") as card:
            for d, f in enumerate(forks):
                b, s = Batch(f), None
                tg = [pol.candidate(a, f.here[a], m["alpha"][:W], m["r"][:W], m["weight"][:W, a]) for a in (0, 1)]
                for i in range(0, W, 512):
                    s = [f.assign(a, tg[a][i:i + 512]) for a in (0, 1)]
                    x = b.run(s)
                    al[i:i + 512, d] = (seconds(x[0], r[d]) != new[i:i + 512, d]) | (x[1] != g1[i:i + 512, d]) | (sum((y >= 0).sum(1) for y in s) != v1[i:i + 512, d])
                print(dates[d], "different", int(al[:, d].sum()), flush=True)
            used = card.minutes()
        keep(repeat=dict(compared=int(al.size), different=int(al.sum()), minutes=round(used, 2), passed=not al.any()))
        need(not al.any(), "PROOF 3 FAILED: the fixed code does not repeat itself")
