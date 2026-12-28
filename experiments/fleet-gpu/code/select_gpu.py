"""Job 03, GPU: the same 64 candidates and evenings in the quick model."""
import fleet
fleet.stage = "select"
from gpu import *
from select_exact import slots, snapshot


def gpu_tag(tag):
    return digest([tag] + [sha(HERE / k) for k in ("gpu.py", "greedy.cu", "greedy.so", "select_gpu.py")])


if __name__ == "__main__":
    days, snap, _ = snapshot()
    tag, path = gpu_tag(snap["tag"]), OUT / "select_gpu.npz"
    facts, shapes = dict(dates=days, ids=snap["ids"]), dict(loss=(len(days), 64))
    if finished(path, tag, facts, shapes):
        print("already done")
    else:
        n, pol = network(), Policies(snap["fit"])
        ready = [(f, slots(f, pol, snap)) for f in (Fork(n, d) for d in days)]
        CAPS["03"] -= spent().get("rehearsal 1", 0)
        need(spent().get("03", 0) < CAPS["03"], "transfer GPU budget exhausted")
        with Card("03", "rehearsal" if REHEARSAL else "transfer check"):
            loss = np.array([Batch(f).run(x)[0] for f, x in ready])
        save_npz(path, tag=tag, **facts, loss=loss)
        contents(path, tag, facts, shapes)
        print("done", loss.shape)
