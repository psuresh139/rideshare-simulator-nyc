"""Job 02: four rounds of W layouts, each on the same 12 fit evenings. Nothing from later months is opened."""
from gpu import *

def rounds(k, W, last):
    """Parameters of round k. last: the preceding round's 32 best (alpha, r, weight)."""
    al, r, w, par = np.zeros(W), np.zeros(W), np.zeros((W, 2, NZ)), np.full(W, -1)
    for i in range(W):
        g = np.random.default_rng([SEED, 2, k, i])
        if k == 0 or i < W // 4:
            al[i], r[i], w[i] = draw(g)
        else:
            p = par[i] = g.integers(32)
            al[i] = np.clip(last[0][p] + g.normal(0, .10), 0, 1)
            r[i] = np.clip(last[1][p] + g.normal(0, .10), 0, 1)
            w[i] = np.clip(last[2][p] + g.normal(0, (0, .20, .10, .05)[k], (2, NZ)), -2, 2)
    return al, r, w, par

if __name__ == "__main__":
    gate = json.loads((OUT / "gate.json").read_text())
    need(gate["passed"] and gate["job02_engine"] == "gpu", "the pilot gate is not open")
    W, size = gate["W"], gate["batch"]
    cal = json.loads((OUT / "calendar.json").read_text())["fit"]
    dates = sum(([d for d in cal if d[:7] == m][::len([d for d in cal if d[:7] == m]) - 1] for m in FIT), [])
    assert len(dates) == 12 and stage == "fit"
    n, pol = network(), Policies()
    forks = [Fork(n, d) for d in dates]
    need(not (OUT / "search_maps.npz").exists(), "this folder already holds a search")
    par = [np.zeros((4, W)), np.zeros((4, W)), np.zeros((4, W, 2, NZ)), np.full((4, W), -1)]
    loss, got, moved = np.full((4, W, 12), np.nan), np.zeros((4, W, 12), np.int32), np.zeros((4, W, 12), np.int32)
    target = np.zeros((4, W, 12, 2 * NZ), np.int16)
    longest, t0 = 0, time.monotonic()
    with Card("02", f"search, W={W}") as card:
        for k in range(4):
            best = None
            if k:
                o = np.argsort(loss[k - 1].mean(1), kind="stable")[:32]
                best = [par[q][k - 1][o] for q in range(3)]
            for q, v in enumerate(rounds(k, W, best)):
                par[q][k] = v
            for d, f in enumerate(forks):
                b = Batch(f)
                tg = [pol.candidate(a, f.here[a], par[0][k], par[1][k], par[2][k][:, a]) for a in (0, 1)]
                target[k, :, d] = np.hstack(tg)
                for i in range(0, W, size):
                    s = [f.assign(a, tg[a][i:i + size]) for a in (0, 1)]
                    x = b.run(s)
                    loss[k, i:i + size, d], got[k, i:i + size, d] = x[0], x[1]
                    moved[k, i:i + size, d] = sum((y >= 0).sum(1) for y in s)
                longest = max(longest, b.longest.value)
            m = loss[k].mean(1)
            print("round", k, "best", m.min().round(3), "best 32", np.sort(m)[:32].mean().round(3), "median", np.median(m).round(3), "minutes", round(card.minutes(), 2), "C", card.hot, flush=True)
        minutes = card.minutes()
    assert np.isfinite(loss).all() and np.array_equal(target[..., :NZ].sum(-1), np.broadcast_to([len(f.idle[0]) for f in forks], loss.shape)) and np.array_equal(target[..., NZ:].sum(-1), np.broadcast_to([len(f.idle[1]) for f in forks], loss.shape))
    N = 4 * W
    loss, got, moved, target = (x.reshape(N, *x.shape[2:]) for x in (loss, got, moved, target))
    al, r, w, parent = (x.reshape(N, *x.shape[2:]) for x in par)
    mean = loss.mean(1)
    key = [hashlib.sha256(t.tobytes()).hexdigest()[:16] for t in target]
    order, seen, distinct = np.argsort(mean, kind="stable"), set(), []
    for i in order.tolist():
        if key[i] not in seen:
            seen.add(key[i]); distinct.append(i)
    assert len(distinct) >= 64
    top, rest = distinct[:32], distinct[32:]
    control = [rest[int((j + .5) * len(rest) / 32)] for j in range(32)]
    save_npz(OUT / "search_raw.npz", loss=loss, served=got, moved=moved, requests=[int(f.e.score.sum()) for f in forks], dates=dates)
    save_npz(OUT / "search_maps.npz", compress=True, alpha=al, r=r, weight=w.astype(np.float64), parent=parent, dates=dates)
    save_csv(OUT / "search_scores.csv", pd.DataFrame(dict(id=np.arange(N), round=np.arange(N) // W, alpha=al.round(5), r=r.round(5), target=key, loss=mean.round(5)) | {f"loss_{d}": loss[:, i].round(5) for i, d in enumerate(dates)}
                 | {f"served_{d}": got[:, i] for i, d in enumerate(dates)} | {f"moved_{d}": moved[:, i] for i, d in enumerate(dates)}))
    save_text(OUT / "shortlist.json", json.dumps(dict(top=top, control=control, W=W, dates=dates, distinct=len(distinct), top_loss=mean[top].tolist(), control_loss=mean[control].tolist(),
                                                        alpha=al[top].tolist(), r=r[top].tolist(), maps=sha(OUT / "search_maps.npz")), indent=1))
    Report().add("search", W=W, replays=48 * W, gpu_minutes=round(minutes, 2), per_second=round(48 * W / minutes / 60, 1), longest_kernel_s=round(longest, 3), dates=dates, distinct=len(distinct))
    print("done", 48 * W, "replays,", round(48 * W / minutes / 60, 1), "a second")
