"""Files. Every result is written to a temporary name, forced to disk, then renamed. A power cut leaves the old file, the new file or a
stray .tmp, never half a result. A saved result is used again only if it is whole and its tag names exactly these inputs."""
import hashlib
import io
import json
import os
import sys
import time
from pathlib import Path

for k in ("OPENBLAS", "OMP", "MKL", "ARROW", "NUMEXPR"):
    os.environ.setdefault(f"{k}_NUM_THREADS", "1")
sys.dont_write_bytecode = True
if not __debug__:
    raise SystemExit("Run without -O: the checks here are assertions.")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
OUT = Path(os.environ.get("STEER_OUT", HOME / "out"))


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def digest(*parts):
    """One short name for a set of inputs: text, numbers, dictionaries and arrays."""
    h = hashlib.sha256()
    for p in parts:
        if isinstance(p, np.ndarray):
            h.update(f"{p.dtype}{p.shape}".encode())
            h.update(np.ascontiguousarray(p).tobytes())
        else:
            h.update(json.dumps(p, sort_keys=True, default=str).encode())
        h.update(b"|")
    return h.hexdigest()[:24]


def publish(tmp, path):
    """Force a finished temporary file to disk, then give it its real name."""
    with open(tmp, "rb") as f:
        os.fsync(f.fileno())
    os.replace(tmp, path)
    d = os.open(Path(path).parent, os.O_RDONLY)
    os.fsync(d)
    os.close(d)


def temporary(path):
    return Path(path).with_name(f"{Path(path).name}.{os.getpid()}.tmp")


def save_bytes(path, data):
    tmp = temporary(path)
    with open(tmp, "wb") as f:
        f.write(data)
    publish(tmp, path)


def save_json(path, x):
    save_bytes(path, json.dumps(x, indent=1, default=lambda v: v.item() if hasattr(v, "item") else v.tolist() if hasattr(v, "tolist") else str(v)).encode())


def save_npz(path, tag, **arrays):
    b = io.BytesIO()
    np.savez(b, tag=np.array(tag), **arrays)
    save_bytes(path, b.getbuffer())


def set_aside(path):
    """Move a bad file into broken/. Nothing is deleted."""
    path = Path(path)
    box = path.parent / "broken"
    box.mkdir(exist_ok=True)
    k = 0
    while (to := box / f"{path.name}.{k}").exists():
        k += 1
    path.rename(to)
    print("SET ASIDE", path.name, "as", to, flush=True)


def load(path, tag, shapes=None):
    """A saved result, or None if it is missing, damaged, or made from other inputs. Reading every array also checks its checksum."""
    path = Path(path)
    if not path.exists():
        return None
    try:
        with np.load(path, allow_pickle=False) as x:
            data = {k: x[k] for k in x.files}
        why = None
        if str(data.get("tag")) != tag:
            why = "made from other inputs"
        elif any(k not in data or data[k].shape != tuple(s) for k, s in (shapes or {}).items()):
            why = "wrong shape"
        elif any(np.isnan(v).any() for k, v in data.items() if v.dtype.kind == "f" and not k.endswith("_gaps")):
            why = "missing numbers"
    except Exception as e:
        why = f"unreadable, {type(e).__name__}"
    if why:
        print(path.name, why, flush=True)
        set_aside(path)
        return None
    return data


def strays(folder):
    for p in sorted(Path(folder).glob("*.tmp")):
        set_aside(p)


def note(step, **k):
    """run.json: what ran, on what, for how long."""
    import fcntl
    path = OUT / "run.json"
    with open(OUT / "run.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        x = json.loads(path.read_text()) if path.exists() else dict(steps=[])
        x["steps"].append(dict(step=step, at=time.strftime("%Y-%m-%d %H:%M:%S"), **k))
        save_json(path, x)
