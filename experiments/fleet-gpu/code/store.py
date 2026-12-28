"""Files, folders and the run log. Nothing here needs the box, so verdict.py and chart.py also run elsewhere.
Every result is written to a temporary name, forced to disk, then renamed. A power cut leaves the old file, the new file or a stray .tmp, never half a result."""
import hashlib
import io
import json
import os
import sys
import time
from pathlib import Path

if not __debug__:
    raise SystemExit("Assertions are off (python -O or PYTHONOPTIMIZE). This study relies on them and will not start.")
for k in ("OPENBLAS", "OMP", "MKL", "ARROW", "NUMEXPR"):
    os.environ.setdefault(f"{k}_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
OUT = HOME / os.environ.get("FLEET_OUT", "out")       # another folder is a rehearsal on fit evenings
REHEARSAL = "FLEET_OUT" in os.environ
OUT.mkdir(exist_ok=True)
SEED, DRAWS = 271224, 20000


def need(ok, why):
    """A check that stops the run whatever the interpreter's settings."""
    if not ok:
        raise RuntimeError(why)


def digest(x):
    """One hash for a set of facts, such as the inputs of a run."""
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def save_bytes(path, data, once=False):
    """once: refuse if the name is already taken, even by a moment."""
    path = Path(path)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    if once:
        try:
            os.link(tmp, path)
        finally:
            os.unlink(tmp)
    else:
        os.replace(tmp, path)
    d = os.open(path.parent, os.O_RDONLY)
    os.fsync(d)
    os.close(d)


def save_text(path, text, once=False):
    save_bytes(path, text.encode(), once)


def save_csv(path, table):
    save_text(path, table.to_csv(index=False))


def save_npz(path, compress=False, **arrays):
    b = io.BytesIO()
    (np.savez_compressed if compress else np.savez)(b, **arrays)
    save_bytes(path, b.getbuffer())


def set_aside(path):
    """Move a bad file to OUT/broken. Nothing is deleted."""
    path, box = Path(path), OUT / "broken"
    box.mkdir(exist_ok=True)
    k = 0
    while (to := box / f"{path.name}.{k}").exists():
        k += 1
    path.rename(to)
    print("SET ASIDE", path.name, "as", to, flush=True)


def contents(path, tag, facts, shapes):
    """Read a whole result file and prove it is the one wanted: same inputs (tag), same facts (date, fleet, IDs in order), right shapes, finite numbers.
    Raises if not. Reading every array also checks its checksum."""
    with np.load(path, allow_pickle=False) as x:
        data = {k: x[k] for k in x.files}
    need(str(data["tag"]) == tag, f"{path.name}: made from other inputs")
    for k, v in facts.items():
        need(np.array_equal(data[k], np.asarray(v)), f"{path.name}: wrong {k}")
    for k, v in shapes.items():
        need(data[k].shape == v, f"{path.name}: {k} has shape {data[k].shape}, not {v}")
    need(all(np.isfinite(v).all() for v in data.values() if v.dtype.kind == "f"), f"{path.name}: a number is missing")
    return data


def finished(path, tag, facts, shapes, redo=True):
    """True if a result is already there and right. A bad file is set aside: made again if redo, otherwise the run stops."""
    if not path.exists():
        return False
    try:
        contents(path, tag, facts, shapes)
        return True
    except Exception as e:
        print("BAD FILE", path.name, type(e).__name__, e, flush=True)
        set_aside(path)
        need(redo, f"{path.name} was not usable and is kept in broken/. Nothing is repeated without a decision.")
        return False


def strays():
    """Temporary files left by a run that was cut off."""
    for p in sorted(OUT.glob("*.tmp")):
        set_aside(p)


class Report:
    """run.json: what ran, on what, for how long. One entry per step."""

    def __init__(self):
        self.path = OUT / "run.json"

    def add(self, name, **k):
        import fcntl
        with open(OUT / "run.lock", "w") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            x = json.loads(self.path.read_text()) if self.path.exists() else dict(steps=[])
            x["steps"].append(dict(step=name, at=time.strftime("%Y-%m-%d %H:%M:%S"), **k))
            save_text(self.path, json.dumps(x, indent=1, default=float))
