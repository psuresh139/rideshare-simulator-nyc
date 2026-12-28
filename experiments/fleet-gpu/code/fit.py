"""Demand maps, return shares and calendar from the 66 fit evenings, plus the record of what they were made from."""
from fleet import *
if __name__ == "__main__":
    t, days = time.monotonic(), calendar()
    d, r, b = learn(days["fit"])
    save_npz(OUT / "fit.npz", D=d, R=r, B=b, zones=Z, empties=empties(), dates=days["fit"])
    save_text(OUT / "calendar.json", json.dumps(days, indent=1))
    import platform, subprocess
    lib = {k: sha(HERE / k) for k in sorted(os.listdir(HERE)) if not k.startswith("__")}
    data = {str(p.name): sha(p) for m in FIT for p in (city2.H / f"{m}.parquet", city2.H / f"speeds-{m}.npy")} | {k: sha(city2.H / k) for k in ("flows.json", "zone_cost.npy")}
    data |= {str(p): sha(p) for p in (city2.D / "network.npz", Path.home() / "uber-data/moves-v1/arrive.npy")}
    Report().add("fit", seconds=round(time.monotonic() - t, 1), plan={k: sha(HOME / k) for k in ("PROTOCOL.md", "JOBS.json", "AMENDMENTS.md")}, code=lib, inputs=data, seed=SEED,
                 versions=dict(python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__, gcc=subprocess.run(["gcc", "-dumpversion"], capture_output=True, text=True).stdout.strip()),
                 calendar={k: len(v) for k, v in days.items()}, requests=int(d.sum()), quarter=[int(r.sum()), int(b.sum())])
    print("fit", d.sum(1), r.sum(1), b.sum(1), empties().round(3), round(time.monotonic() - t, 1), "s")
