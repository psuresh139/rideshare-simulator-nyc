"""Exercise the independent reader and both replay comparisons without CUDA."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import audit


def test_independent(tmp_path):
    r = tmp_path / "repeat"
    for p in (r / "rollouts", tmp_path / "first-attempt", tmp_path / "rollouts", tmp_path / "exact"):
        p.mkdir(parents=True)
    for p in (tmp_path, r):
        (p / "gpu_minutes.json").write_text('{"minutes": 2}')
    for d in audit.dates:
        for t in range(61200,68400,600):
            name = f"{d}-{t//3600}{t%3600//60:02d}.npz"
            wait = np.repeat([[100],[90],[99],[100]],64,axis=1)
            wait[2,:47] = 5
            wait[2,47:] = 101
            x = dict(date=d,time=t,wait=wait,past=[5,25],scored=np.full(64,5),choice=1)
            np.savez(tmp_path / "rollouts" / name,tag="new",**x)
            if d == audit.dates[0] and t < 63600:
                np.savez(tmp_path / "first-attempt" / name,tag="old",**x)
            if d == audit.dates[2]:
                np.savez(r / "rollouts" / name,tag="new",**x)
        for f in range(8):
            np.savez(tmp_path / f"exact/{d}-{f}.npz",date=d,future=f,wait=[80,90,100,110],scored=5)
    (tmp_path / "verdict.json").write_text(json.dumps(dict(cost_seconds_per_request=1,stop=False)))
    out = audit.calculate(tmp_path,r)
    assert out["cost"] == 1 and out["gpu_minutes"] == 4
    assert out["raw"]["1800"] == [50]*6 and out["choices"]["1800"] == [25]*6
    assert out["qualified_of_72"] == [72,0,0] and out["wins_of_48"] == [0,0,0]
    p = r / "rollouts/2023-09-15-1700.npz"
    with np.load(p) as z:
        data = dict(z)
    data["wait"][0,0] += 1
    np.savez(p, **data)
    with pytest.raises(ValueError,match="wait"):
        audit.calculate(tmp_path,r)
