"""Job 01: the ranking test as written, the engine rule of amendment 1, and the search width."""
from fleet import *
from scipy.stats import rankdata
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def spearman(a, b):
    return float(np.corrcoef(rankdata(a), rankdata(b))[0, 1])

if __name__ == "__main__":
    m, x, g = (np.load(OUT / f) for f in ("pilot_maps.npz", "pilot_exact.npz", "pilot_gpu.npz"))
    base, ex, gp = json.loads((OUT / "pilot_base.json").read_text()), x["loss"], g["loss"]
    assert len(ex) == len(gp) == 1024 and np.isfinite(ex).all() and np.isfinite(gp).all()
    oe, og = np.argsort(ex, kind="stable"), np.argsort(gp, kind="stable")
    rho, both = spearman(ex, gp), len(set(oe[:102]) & set(og[:102]))
    gain = float(np.median(ex) - ex[og[:32]].mean())
    cpu, v = 14 / float(x["seconds"].mean()), float(min(g["rate"]))
    W = 128 * int(min(4096, .70 * 85 * 60 * v / 48) // 128)
    ok = bool(np.isfinite(rho) and rho >= .60 and both >= 32 and gain > 0)
    q = np.digitize(m["r"], np.quantile(m["r"], [.25, .5, .75]))
    out = dict(rho=rho, overlap_of_102=both, gain_top32_over_median=gain, regret_of_gpu_best=float(ex[og[0]] - ex[oe[0]]), regret_of_best_in_gpu32=float(ex[og[:32]].min() - ex[oe[0]]),
               exact=dict(best=float(ex.min()), median=float(np.median(ex)), worst=float(ex.max())), gpu=dict(best=float(gp.min()), median=float(np.median(gp)), worst=float(gp.max())),
               baselines_exact=base, baselines_gpu=dict(zip(("stay", "demand", "greedy"), g["base_loss"].tolist())),
               by_retention_quartile=[dict(r=[float(m["r"][q == k].min()), float(m["r"][q == k].max())], rho=spearman(ex[q == k], gp[q == k]), exact_mean=float(ex[q == k].mean()), gpu_mean=float(gp[q == k].mean())) for k in range(4)],
               gpu_layouts_per_second=v, gpu_halves=g["rate"].tolist(), cpu_layouts_per_second_one_core=cpu / 14, cpu_times_14=cpu, ranking_passed=ok,
               job02_engine="gpu" if ok and v >= 2 * cpu else "cpu", W=W, batch=int(sys.argv[1]), passed=ok and W >= 512)
    save_text(OUT / "gate.json", json.dumps(out, indent=1))
    pd.DataFrame(dict(id=m["id"], alpha=m["alpha"].round(5), r=m["r"].round(5), exact=ex.round(5), exact_served=x["served"], gpu=gp.round(5), gpu_served=g["served"])).to_csv(OUT / "pilot.csv", index=False)
    plt.rcParams.update({"svg.fonttype": "none", "font.size": 10})
    fig, a = plt.subplots(figsize=(6.4, 5.2))
    s = a.scatter(gp, ex, s=9, c=m["r"], cmap="viridis", alpha=.75, linewidths=0)
    for k, mk in (("stay", "s"), ("demand", "^"), ("greedy", "D")):
        a.scatter(out["baselines_gpu"][k], base[k]["loss"], marker=mk, s=60, facecolor="white", edgecolor="#b3261e", label=dict(stay="Stay", demand="Demand", greedy="Greedy")[k], zorder=3)
    a.set(xlabel="Wait per request in the quick GPU model, seconds", ylabel="Wait per request in the exact matcher, seconds", title=f"1,024 layouts, 6 February 2024: rank correlation {rho:.2f}")
    a.spines[["top", "right"]].set_visible(False); a.legend(frameon=False); fig.colorbar(s, label="Share left where they stand")
    fig.tight_layout(); fig.savefig(OUT / "pilot.svg"); fig.savefig(OUT / "pilot.png", dpi=130)
    Report().add("gate", **{k: out[k] for k in ("rho", "overlap_of_102", "gain_top32_over_median", "passed", "W", "job02_engine")})
    print(json.dumps(out, indent=1))
    raise SystemExit(0 if out["passed"] else "THE PILOT GATE FAILED")
