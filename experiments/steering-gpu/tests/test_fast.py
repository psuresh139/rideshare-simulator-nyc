"""The fast exact engine starting in the middle of an evening, as the exact check uses it, against the study engine. Needs an x86 processor with AVX2, or Rosetta."""
import platform
import subprocess

import numpy as np
import pytest
from conftest import CODE, HERE, ROOT

from engines import whole
from rules import HI, LO, STOP


@pytest.fixture(scope="module")
def program():
    flags = ["-std=c++17", "-O2", "-ffp-contract=off", "-mavx2"] + (["-arch", "x86_64"] if platform.system() == "Darwin" else [])
    try:
        for src, out, more in ((CODE / "exact.cpp", "slow86.so", ["-shared", "-fPIC"]), (CODE / "exactfast.cpp", "fast86.so", ["-shared", "-fPIC"]), (HERE / "fast_main.cpp", "fast_main", [])):
            subprocess.run(["c++", *flags, *more, str(src), "-o", str(ROOT / out)] + (["-ldl"] if platform.system() == "Linux" else []), check=True, capture_output=True)
        subprocess.run([str(ROOT / "fast_main")], capture_output=True)
    except (subprocess.CalledProcessError, OSError) as e:
        pytest.skip(f"no x86 processor or Rosetta here: {(getattr(e, 'stderr', None) or str(e).encode()).decode()[-600:]}")
    return ROOT / "fast_main"


def compare(kit, program, spoil=False):
    codes, moved = [], 0
    for w, moves in kit.cases():
        k = kit.city.near
        low = k["arrive_low"] + (400 if spoil else 0)            # a wrong lower bound hides cars that are near enough
        head = whole([len(w.r), len(w.c), len(kit.city.arrive), w.t, STOP - 610, LO, HI, len(moves), low.shape[1]], np.int32)
        parts = [head, kit.city.arrive, kit.city.road, w.r, w.c, w.away, w.speed, whole(np.cumsum([0] + [len(m[0]) for m in moves]), np.int32), whole(np.concatenate([m[0] for m in moves]), np.int32),
                 whole(np.vstack([m[1] for m in moves]), float), k["arrive"], k["leave"], low, k["leave_low"], k["id"]]
        with open(ROOT / "future.bin", "wb") as f:
            for p in parts:
                f.write(np.int64(p.nbytes).tobytes() + np.ascontiguousarray(p).tobytes())
        r = subprocess.run([str(program), str(ROOT / "slow86.so"), str(ROOT / "fast86.so"), str(ROOT / "future.bin")], capture_output=True, text=True)
        assert r.returncode in (0, 1), r.stdout + r.stderr
        codes.append(r.returncode)
        moved += int(r.stdout.split()[0])
    assert moved > 100
    return sum(codes)


def test_fast_engine_matches_the_study_engine(kit, program):
    assert compare(kit, program) == 0
    assert compare(kit, program, spoil=True) > 0
