"""Run evenings on several cores without filling the memory: one worker first, measured, then as many as fit."""
import resource
import sys
import threading
import time
from concurrent.futures import ProcessPoolExecutor

MOST, SPARE = 4, 1536      # workers, MiB always left free


def own_mib():
    """Memory this process alone holds. The big travel tables are shared between workers and counted once elsewhere."""
    try:
        with open("/proc/self/status") as f:
            return next(int(x.split()[1]) for x in f if x.startswith("RssAnon")) / 1024
    except OSError:
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20


def free_mib():
    with open("/proc/meminfo") as f:
        return next(int(x.split()[1]) for x in f if x.startswith("MemAvailable")) / 1024


def fits(peak, free, shared):
    budget = min(free - SPARE, 4608 - own_mib() - 256) - shared
    n = min(MOST, int(budget / (1.5 * peak)))
    if n < 1:
        raise MemoryError("No worker fits the study budget")
    return n


def watched(work, job):
    top, off = [own_mib()], threading.Event()

    def look():
        while not off.wait(.1):
            top[0] = max(top[0], own_mib())
    t = threading.Thread(target=look, daemon=True)
    t.start()
    try:
        out = work(job)
    finally:
        off.set()
        t.join()
    return out, max(top[0], own_mib())


def run_all(work, jobs, shared, probe=0, workers=None):
    """work(job) for every job. Returns the results in order and what was measured."""
    if not jobs:
        return [], dict(workers=0)
    t, rest = time.monotonic(), [k for k in range(len(jobs)) if k != probe]
    out = {}
    with ProcessPoolExecutor(1) as pool:
        out[probe], peak = pool.submit(watched, work, jobs[probe]).result()
    first, free = time.monotonic() - t, free_mib()
    n = min(workers or MOST, fits(peak, free, shared))
    print(f"one worker: {first:.0f} s, {peak:.0f} MiB of its own; free {free:.0f} MiB; using {n} workers", flush=True)
    if rest:
        with ProcessPoolExecutor(min(n, len(rest))) as pool:
            for k, x in zip(rest, pool.map(work, [jobs[k] for k in rest])):
                out[k] = x
    return [out[k] for k in range(len(jobs))], dict(workers=n, first_seconds=round(first, 1), worker_mib=round(peak), free_mib=round(free), shared_mib=round(shared))
