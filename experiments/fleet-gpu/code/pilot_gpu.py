"""Job 01: the same 1,024 layouts on the card, in two timed halves. python pilot_gpu.py [batch]"""
from gpu import *
if __name__ == "__main__":
    f, m, pol = Fork(network(), PILOT), np.load(OUT / "pilot_maps.npz"), Policies()
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 512
    warm = [f.assign(a, m["target"][:4, a * NZ:(a + 1) * NZ]) for a in (0, 1)]
    base = [np.vstack([np.full(len(f.idle[a]), -1, np.int32)] + [f.assign(a, v[a])[0] for v in baseline_targets(pol, f).values()]) for a in (0, 1)]
    with Card("01", f"pilot, batches of {size}") as card:
        Batch(f).run(warm)                      # start the driver and load the travel tables, once per job
        loss, got, pairs, rate, times = [], [], [], [], []
        for h in (0, 512):
            t = time.monotonic()
            b = Batch(f)
            target = [pol.candidate(a, f.here[a], m["alpha"][h:h + 512], m["r"][h:h + 512], m["weight"][h:h + 512, a]) for a in (0, 1)]
            assert np.array_equal(np.hstack(target), m["target"][h:h + 512])
            for k in range(0, 512, size):
                x = b.run([f.assign(a, target[a][k:k + size]) for a in (0, 1)])
                loss.append(x[0]); got.append(x[1]); pairs.append(x[2])
            times.append(time.monotonic() - t); rate.append(512 / times[-1])
            print("half", h, round(rate[-1], 1), "layouts a second, longest kernel", round(b.longest.value, 3), flush=True)
        x = b.run(base)
    save_npz(OUT / "pilot_gpu.npz", requests=int(f.e.score.sum()), loss=np.concatenate(loss), served=np.concatenate(got), pairs=np.concatenate(pairs), rate=rate, base_loss=x[0], base_served=x[1])
    Report().add("pilot gpu", batch=size, layouts_per_second=rate, v=min(rate), longest_kernel_s=b.longest.value, pairs_per_layout=float(np.concatenate(pairs).mean()))
