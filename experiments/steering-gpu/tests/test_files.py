"""Months, filters and files."""
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest
from conftest import CODE, ROOT

import build_fridays
import data
import rules
import store
from filters import extract

GATES = CODE.parents[2] / "src/manhattan_matching/gates/build.py"


def refused():
    """Closed months that some reader would open."""
    out = []
    for m in ("2024-03", "2024-04", "2024-05", "2024-09", "2023-08"):
        for f in (rules.allowed, rules.fridays, lambda m: data.read_day(m + "-08"), build_fridays.month):
            try:
                f(m)
            except PermissionError:
                continue
            except Exception:
                pass
            out.append(m)
    return out


def test_closed_months_are_refused(monkeypatch):
    assert refused() == []
    monkeypatch.setattr(rules, "FIT", rules.FIT + ("2024-03",))            # one lock gone: the sealed list still holds
    assert "2024-03" not in refused()
    monkeypatch.setattr(rules, "SEALED", ())                               # both gone: the test notices
    assert "2024-03" in refused()


def test_calendar():
    assert len(rules.CALENDAR) == 23 and rules.TESTS[:2] == ["2023-09-01", "2023-09-08"] and all(pd.Timestamp(d).weekday() == 4 for d in rules.CALENDAR)
    assert not any("2023-12-19" <= d <= "2024-01-08" for d in rules.CALENDAR) and "2023-11-24" in rules.CALENDAR
    out = subprocess.run([sys.executable, "-c", "import rules; print(*rules.TESTS)"], cwd=CODE, env={k: v for k, v in os.environ.items() if k != "STEER_SMALL"}, capture_output=True, text=True)
    assert out.stdout.split() == ["2023-09-01", "2023-09-08", "2023-09-15", "2023-09-22", "2023-09-29", "2023-10-06"]


def test_filters_are_those_of_the_study():
    """Line by line against gates/build.py. Only the weekday and the time window may differ."""
    if not GATES.exists():
        pytest.skip("the study's own builder is not here")
    a, b = GATES.read_text(), (CODE / "build_fridays.py").read_text()
    sql = lambda s: s[s.index('c.execute(f"""create temp table r as'):s.index("group by all order by all")]  # noqa: E731
    clean = lambda s: [x for x in sql(s).splitlines() if "copy (select" not in x and "tmp = temporary" not in x]  # noqa: E731
    assert clean(a) == clean(b)
    assert "order by d, t, id" in b and "{keep} and t >= {WINDOW[0]} and t < {WINDOW[1]}" in b and "{keep} and t >= 43200" in a
    rule = lambda s: s[s.index("return (d.weekday()"):].split("\n\n")[0]  # noqa: E731
    assert rule(a).replace("d.weekday() in (1, 2, 3)", "d.weekday() == 4") == rule((CODE / "rules.py").read_text())


def sql_differs():
    wrong = 0
    for m in rules.FIT:
        f, flow = extract(build_fridays.RAW / f"{m}.parquet", build_fridays.ZONES, rules.fridays(m))
        g = pd.read_parquet(build_fridays.DATA / f"{m}.parquet")
        g["d"] = pd.to_datetime(g.d).dt.strftime("%Y-%m-%d")
        g = g.sort_values(["d", "t", "id"]).reset_index(drop=True)
        first = f.id.min() - g.id.min() if len(g) else 0
        wrong += int(len(f) != len(g)) or int((f[["d", "t", "w", "dur", "lyft", "go", "gd", "pu", "dest", "special"]].to_numpy() != g[["d", "t", "w", "dur", "lyft", "go", "gd", "pu", "dest", "special"]].to_numpy()).sum())
        wrong += int(((f.id - g.id) != first).sum()) if len(f) == len(g) else 0
        note = json.loads((build_fridays.DATA / f"{m}.json").read_text())
        got = {}
        for d, gate, _, out, k, *_ in note["flow"]:
            got[d, gate, out] = got.get((d, gate, out), 0) + k
        wrong += int(got != {k: int(v) for k, v in flow.items()})
    return wrong


def test_sql_keeps_the_right_trips(monkeypatch):
    pytest.importorskip("duckdb")
    assert sql_differs() == 0
    keep = {p: p.read_bytes() for p in build_fridays.DATA.glob("*.*") if p.is_file()}
    monkeypatch.setattr(build_fridays, "WINDOW", (43200, 79201 + 600))
    build_fridays.month("2023-09")
    try:
        assert sql_differs() > 0
    finally:
        for p, b in keep.items():
            p.write_bytes(b)


def test_a_power_cut_never_leaves_a_whole_looking_file():
    box = ROOT / "cut"
    box.mkdir()
    script = f"""
import sys; sys.path.insert(0, {str(CODE)!r})
import os, numpy as np, store
def cut(*a): os._exit(9)
store.save_npz({str(box / 'old.npz')!r}, 'a', x=np.arange(5))
store.{{}} = cut
store.save_npz({str(box / 'old.npz')!r}, 'b', x=np.arange(9))
"""
    for step in ("publish", "os.replace"):
        r = subprocess.run([sys.executable, "-c", script.format(step)])
        assert r.returncode == 9
        assert store.load(box / "old.npz", "a")["x"].tolist() == list(range(5))         # the old file, whole
        assert list(box.glob("*.tmp"))
        store.strays(box)
        assert not list(box.glob("*.tmp"))


def test_only_a_matching_whole_file_is_reused():
    p = ROOT / "one.npz"
    good = dict(x=np.arange(6.))
    store.save_npz(p, "tag", **good)
    assert store.load(p, "tag", dict(x=(6,))) is not None and p.exists()
    for spoil, ask, shape in ((lambda: None, "other", (6,)), (lambda: None, "tag", (7,)), (lambda: p.write_bytes(p.read_bytes()[:-40]), "tag", (6,)), (lambda: store.save_npz(p, "tag", x=np.array([1., np.nan])), "tag", (2,))):
        store.save_npz(p, "tag", **good)
        spoil()
        assert store.load(p, ask, dict(x=shape)) is None and not p.exists()
    assert len(list((ROOT / "broken").glob("one.npz.*"))) == 4                         # set aside, not deleted


def test_checks_cannot_be_switched_off():
    r = subprocess.run([sys.executable, "-O", "-c", "import store"], cwd=CODE, capture_output=True, text=True)
    assert r.returncode and "without -O" in r.stderr
