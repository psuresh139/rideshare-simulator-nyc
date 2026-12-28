"""After the interruption: is everything the next steps rest on still whole? Repairs only the run log and the GPU count. Exits non-zero if anything else is wrong."""
from fleet import *

# Seen on screen before the cut, so independent of the box's disk.
GATE = "aac5690aa46c9736223774d4580d33854cd353071edf46c0d626b951a5a05781"
TOP = [14205, 14540, 14148, 15806, 13727, 15075, 15136, 16279, 15254, 16345, 14963, 14077, 15866, 16160, 14942, 13481, 15907, 15231, 15145, 15834, 15166, 14697, 15674, 13603, 16329, 15290, 13782, 15942, 14215, 14325, 14283, 14038]
MINUTES = {"01": 0.7026276289873447, "02": 9.874437494499338}


def readable(path):
    try:
        json.loads(path.read_text())
        return True
    except (OSError, ValueError):
        return False


def log_and_ledger():
    p = OUT / "run.json"
    lost = not readable(p)
    if lost:
        if p.exists():
            set_aside(p)
        save_text(p, json.dumps(dict(note="The first run.json was lost in the interruption of 27 December 2026. Earlier steps are in the logs.", steps=[])))
    p = OUT / "gpu_minutes.json"
    s = json.loads(p.read_text()) if readable(p) else {}
    if p.exists() and not s:
        set_aside(p)
    for k, v in MINUTES.items():
        s[k] = max(s.get(k, 0), v)
    if "rehearsal 1" not in s:           # the first rehearsal kept its own count
        q = HOME / "out-dry/gpu_minutes.json"
        s["rehearsal 1"] = float(json.loads(q.read_text()).get("03", 1)) if readable(q) else 1.0
    save_text(p, json.dumps(s))
    print("run log", "LOST and restarted" if lost else "whole", "| GPU minutes so far", {k: round(v, 2) for k, v in s.items()}, flush=True)


def first_search():
    """The first search's own hashes. Damage here is not fatal: the rerun replaces it."""
    try:
        s = json.loads((OUT / "shortlist.json").read_text())
        need(sha(OUT / "search_maps.npz") == s["maps"], "search_maps.npz does not match the hash in shortlist.json")
        if (OUT / "first-run/shortlist.json").exists():
            print("search: the corrected search is in place", flush=True)
            return
        need(s["top"] == TOP, "shortlist.json is not the one seen before the cut")
        t = pd.read_csv(OUT / "search_scores.csv")
        days = [c for c in t if c.startswith("loss_")]
        need(len(t) == 16384 and len(days) == 12 and np.isfinite(t[days]).all().all() and np.allclose(t[days].mean(axis=1), t.loss, atol=2e-5), "search_scores.csv is damaged")
        need(np.allclose(t.loss[s["top"]], s["top_loss"], atol=1e-5) and np.allclose(t.loss[s["control"]], s["control_loss"], atol=1e-5) and np.allclose(np.sort(t.loss)[:32], s["top_loss"], atol=1e-5), "scores and shortlist disagree")
        print("search: hashes, scores and shortlist agree with what was seen before the cut", flush=True)
    except Exception as e:
        print("SEARCH OUTPUT DAMAGED:", e, "- the rerun will replace it", flush=True)


def inputs():
    x = json.loads((OUT / "run.json").read_text())["steps"]
    old = next((s["inputs"] for s in x if s["step"] == "fit"), None)
    if old:
        now = {p.name: sha(p) for m in FIT for p in (city2.H / f"{m}.parquet", city2.H / f"speeds-{m}.npy")} | {k: sha(city2.H / k) for k in ("flows.json", "zone_cost.npy")}
        now |= {str(p): sha(p) for p in (city2.D / "network.npz", Path.home() / "uber-data/moves-v1/arrive.npy")}
        need(now == old, "an input file changed: " + ", ".join(k for k in old if now.get(k) != old[k]))
    d, r, b = learn(calendar()["fit"])
    f = fitted()
    need(np.array_equal(f["D"], d) and np.array_equal(f["R"], r) and np.array_equal(f["B"], b), "fit.npz differs from a fresh fit")
    need(json.loads((OUT / "calendar.json").read_text()) == calendar(), "calendar.json is damaged")
    n = network()
    a, l = (np.load(near.H / f"near_{k}.npy", mmap_mode="r") for k in ("arrive", "leave"))
    new = np.load(near.H / "near.npz")
    old_id = np.argsort(new["id"])
    need(np.array_equal(np.sort(new["id"]), np.arange(len(old_id))), "near.npz is damaged")
    at = np.arange(0, len(old_id), 64)
    for k in range(0, len(old_id), 512):
        part = np.asarray(n.arrive[old_id[k:k + 512]])[:, old_id]
        need(np.array_equal(a[k:k + 512], part) and np.array_equal(l[:, k:k + 512], part.T), "the reordered travel tables are damaged")
        need(np.array_equal(new["arrive_low"][k:k + 512], np.minimum.reduceat(part, at, axis=1)), "near.npz is damaged")
        need(np.array_equal(new["leave_low"][:, k // 64:(k + 512) // 64], np.minimum.reduceat(l[:, k:k + 512], np.arange(0, part.shape[0], 64), axis=1)), "near.npz is damaged")
    print("inputs: fit, calendar and travel tables rebuilt and equal;", "file hashes equal to the first ones" if old else "first hashes lost, so only the rebuilt parts are proven", flush=True)


if __name__ == "__main__":
    t = time.monotonic()
    strays()
    log_and_ledger()
    need(sha(OUT / "gate.json") == GATE or (OUT / "first-run/gate.json").exists(), "gate.json is not the one seen before the cut")
    need(all(np.isfinite(np.load(OUT / k)["loss"]).all() for k in ("pilot_exact.npz", "pilot_gpu.npz")) and len(np.load(OUT / "pilot_maps.npz")["target"]) == 1024, "a pilot file is damaged")
    first_search()
    inputs()
    Report().add("verified after the interruption", seconds=round(time.monotonic() - t, 1))
    print("VERIFIED in", round(time.monotonic() - t, 1), "s")
