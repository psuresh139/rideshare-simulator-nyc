"""The whole study on the invented town, stage by stage through the real commands: cut off, resumed, judged, and tampered with."""
import json
import os
import shutil
import signal
import subprocess
import sys
import time

import numpy as np
import pytest
from conftest import CODE, ROOT


def call(out, *words, ok=True):
    r = subprocess.run([sys.executable, *words], cwd=CODE, env={**os.environ, "STEER_OUT": str(out)}, capture_output=True, text=True)
    assert (r.returncode == 0) == ok, r.stdout[-3000:] + r.stderr[-3000:]
    return r.stdout + r.stderr


def same(a, b):
    with np.load(a) as x, np.load(b) as y:
        return x.files == y.files and all(x[k].tobytes() == y[k].tobytes() for k in x.files)


def test_the_whole_run():
    a, b = ROOT / "run-a", ROOT / "run-b"
    a.mkdir()
    call(a, "study.py", "fit")
    assert "Run the plan stage first" in call(a, "study.py", "states", ok=False)
    assert "H2 did not pass" in _winner(a, False) and "target rule winner" in _winner(ROOT / "run-w", True)
    call(a, "study.py", "plan", "--target", "greedy")
    call(a, "study.py", "states", "--workers", "2")
    assert "check stage has not passed" in call(a, "study.py", "rollouts", ok=False)
    call(a, "study.py", "check", "--workers", "2")
    call(a, "study.py", "trace", "--workers", "2")
    shutil.copytree(a, b)

    # One run straight through. The other is killed once its first results exist, then started again.
    whole = subprocess.Popen([sys.executable, "study.py", "rollouts", "--workers", "1"], cwd=CODE, env={**os.environ, "STEER_OUT": str(a), "STEER_LOCKS": str(a)}, stdout=subprocess.DEVNULL)
    cut = subprocess.Popen([sys.executable, "study.py", "rollouts", "--workers", "1", "--group", "2"], cwd=CODE, env={**os.environ, "STEER_OUT": str(b)}, stdout=subprocess.DEVNULL, start_new_session=True)
    first = time.monotonic() + 60
    while len(list((b / "rollouts").glob("*.npz"))) < 3:
        assert time.monotonic() < first and cut.poll() is None
        time.sleep(.05)
    os.killpg(cut.pid, signal.SIGKILL)
    cut.wait()
    left = {p: p.stat().st_mtime_ns for p in (b / "rollouts").glob("*.npz")}
    assert 3 <= len(left) < 24
    victim = sorted(left)[0]
    victim.write_bytes(victim.read_bytes()[:-100])                       # and one file is damaged
    call(b, "study.py", "rollouts", "--workers", "1", "--group", "3")
    assert whole.wait() == 0
    names = sorted(p.name for p in (a / "rollouts").glob("*.npz"))
    assert len(names) == 24 and names == sorted(p.name for p in (b / "rollouts").glob("*.npz"))
    assert all(same(a / "rollouts" / n, b / "rollouts" / n) for n in names)                 # same bytes, whatever the grouping
    assert all(p.stat().st_mtime_ns == t for p, t in left.items() if p != victim)             # finished work was not redone
    assert (b / "rollouts/broken").exists()

    assert "Incomplete" in call(a, "verdict.py", ok=False)
    call(a, "study.py", "exact", "--workers", "2")
    assert "exact done" in call(a, "study.py", "exact", "--workers", "2")
    text = call(a, "verdict.py")
    v = json.loads((a / "verdict.json").read_text())

    # The verdict again, from the files alone.
    cost = []
    for d in sorted({n[:10] for n in names}):
        x = np.load(a / f"rollouts/{d}-1800.npz")
        e = np.array([np.load(a / f"exact/{d}-{f}.npz")["wait"] for f in range(8)])
        full = ((x["past"][1] + e) / (x["past"][0] + x["scored"][:8, None])).mean(0)
        beats = [(x["loss"][k] < x["loss"][0]).mean() >= .75 for k in range(4)]
        c = min((k for k in range(4) if beats[k]), key=lambda k: x["loss"][k].mean(), default=0)
        cost.append(full[c] - full.min())
        assert min(cost) >= 0
    assert abs(np.mean(cost) - v["cost_seconds_per_request"]) < 1e-9 and v["stop"] == (np.mean(cost) > 1) and v["rollouts"] == 24 * 64
    assert ("STOP" in text) == v["stop"] and len((a / "decisions.csv").read_text().splitlines()) == 25

    # A result from another run, or a changed choice, is refused.
    p = a / "rollouts" / names[0]
    keep = p.read_bytes()
    x = dict(np.load(p))
    x["choice"] = (x["choice"] + 1) % 4
    np.savez(p, **x)
    assert "does not follow" in call(a, "verdict.py", ok=False)
    x["tag"] = np.array("another run")
    np.savez(p, **x)
    assert "made from other inputs" in call(a, "verdict.py", ok=False)
    assert not p.exists()
    p.write_bytes(keep)


def _winner(out, passed):
    """Step 1's files, invented, with H2 passed or failed."""
    out.mkdir(exist_ok=True)
    step1 = ROOT / f"step1-{passed}"
    step1.mkdir()
    (step1 / "verdict.json").write_text(json.dumps(dict(H2=dict(passed=passed))))
    (step1 / "frozen.json").write_text(json.dumps(dict(alpha=.3, r=.2, weight=np.zeros((2, 6)).tolist(), zones=[4, 13, 43, 79, 161, 236])))
    r = subprocess.run([sys.executable, "study.py", "plan", "--target", "winner"], cwd=CODE, env={**os.environ, "STEER_OUT": str(out), "STEER_STEP1": str(step1)}, capture_output=True, text=True)
    assert (r.returncode == 0) == passed
    return r.stdout + r.stderr


@pytest.mark.parametrize("gap, stop", [(.5, False), (1.0, False), (1.5, True)])
def test_stop_rule(monkeypatch, gap, stop):
    """Invented losses where the GPU picks 100% and the exact engine prefers 0% by a known gap."""
    import verdict
    n = verdict.FUTURES
    loss = np.full((4, n), 100.)
    loss[3] = 90
    wait = np.array([1000., 1200., 1200., 1000. + gap * 100])
    def fake(path, tag, shapes=None):
        name = path.stem
        if path.parent.name == "exact":
            return dict(wait=wait, scored=80)
        return dict(date=name[:10], time=int(name[11:13]) * 3600 + int(name[13:]) * 60, loss=loss, choice=3, idle=5, sent=[0, 1, 2, 3], free=np.ones((n, 2, 6)), flow_seconds=np.array([60.]), weights=np.full(22, 1 / 22), which=np.zeros(n), scored=np.full(n, 80), past=np.array([20., 0.]))
    monkeypatch.setattr(verdict, "load", fake)
    monkeypatch.setattr(verdict, "sha", lambda p: "x")
    out = verdict.judge("tag")
    assert abs(out["cost_seconds_per_request"] - gap) < 1e-9 and out["stop"] is stop
