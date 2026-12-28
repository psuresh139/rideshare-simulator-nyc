"""One invented city, built once per run in a temporary folder. Nothing here touches real data, the box or a card."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = HERE.parent / "code"
ROOT = Path(os.environ.get("STEER_TEST_DIR") or tempfile.mkdtemp(prefix="steering-"))
sys.path[:0] = [str(CODE), str(HERE)]
os.environ.update(STEER_RAW=str(ROOT / "raw"), STEER_DATA=str(ROOT / "data"), STEER_ZONES=str(ROOT / "zones.csv"), STEER_OUT=str(ROOT / "out"), STEER_LOCKS=str(ROOT), STEER_CITY=str(HERE / "town.py"),
                  STEER_LIB=str(ROOT / "lib"), STEER_GPU_LIB=str(ROOT / "lib/fake_gpu.so"), STEER_SMALL="1", PYTHONDONTWRITEBYTECODE="1")
for k in ("data", "out"):
    (ROOT / k).mkdir(parents=True, exist_ok=True)
import numpy as np  # noqa: E402
import pytest  # noqa: E402
import town as town_file  # noqa: E402

subprocess.run(["bash", str(HERE / "build_tests.sh"), str(ROOT / "lib")], check=True, capture_output=True)
town_file.write_raw(ROOT / "raw")
town_file.write_zones(ROOT / "zones.csv")
import build_fridays  # noqa: E402

try:
    import duckdb  # noqa: F401
except ImportError:                       # then the pandas filters stand in, and the SQL test is skipped
    from filters import extract
    from rules import fridays
    from store import digest, save_json, sha

    def month(m):
        f, flow = extract(build_fridays.RAW / f"{m}.parquet", build_fridays.ZONES, fridays(m))
        f["d"] = __import__("pandas").to_datetime(f.d).dt.date
        to = build_fridays.DATA / f"{m}.parquet"
        f.to_parquet(to, index=False)
        save_json(build_fridays.DATA / f"{m}.json", dict(month=m, days=fridays(m), tag=digest(m), sha=sha(to), flow=[[d, g, 0, out, int(k)] for (d, g, out), k in flow.items()]))
else:
    month = build_fridays.month
from rules import DECISIONS, FIT, TESTS  # noqa: E402

for m_ in FIT:
    month(m_)
import data  # noqa: E402
import engines  # noqa: E402
import policy  # noqa: E402
from store import save_npz  # noqa: E402

GREEDY = dict(name="greedy")
WINNER = dict(name="winner", alpha=.4, r=.3, weight=np.random.default_rng(3).normal(0, .3, (2, 6)).tolist())
NOTHING = (np.zeros(0, np.int32), np.zeros((0, 4)))


class Kit:
    """The pieces of one run, ready to use."""

    def __init__(self):
        self.city = town_file.Town()
        arrays, self.late = data.fit(self.city)
        save_npz(ROOT / "out/fit.npz", "test", **arrays)
        self.rec = data.Records(self.city, "test")
        self.past = {d: data.History(self.rec, d) for d in TESTS[:2]}

    def view(self, d, t, orders=(), evening=None, day=None):
        e = evening or self.rec.evening(d)
        state, drive = engines.played(self.city, e, t, orders)
        moves = [(car, to, when + s) for (when, car, to), s in zip(orders, drive)]
        return policy.observe(self.city, e, state, t, (day or self.rec.day(d)).recent(t, self.city), moves), state, e

    def futures(self, v, n):
        h = self.past[v.date]
        w = policy.weights(v, h)
        which = policy.draw_dates(v, w)[:n]
        return which, [policy.world(v, h, f, which[f]) for f in range(n)]

    def flow(self, v, which, worlds, rule=GREEDY):
        h = self.past[v.date]
        free = np.array([engines.scalar(self.city, w, NOTHING)[3] for w in worlds])
        return policy.suggest(v, h, which, free, policy.Target(rule, h.counts, len(h.dates))), free

    def cases(self, n=2, times=(0, 6, 11)):
        """(future, its four moves) for two dates and several decisions."""
        for d in TESTS[:2]:
            for k in times:
                v, _, _ = self.view(d, DECISIONS[k])
                which, worlds = self.futures(v, n)
                (flow, _), _ = self.flow(v, which, worlds)
                moves = [policy.action(flow, s) for s in (0, 25, 50, 100)]
                for w in worlds:
                    yield w, [policy.in_world(w, m) for m in moves]


@pytest.fixture(scope="session")
def kit():
    return Kit()
