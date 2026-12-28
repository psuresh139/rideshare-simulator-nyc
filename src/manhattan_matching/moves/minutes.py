"""Typical driving minutes between areas at 17:00: 40 random curb pairs, recorded evening speed at the destination."""
import numpy as np
from run import D, H, Network, Z, group, seed

n = Network()
rng = np.random.default_rng([seed, 5])
speed = np.load(D / "speed.npy")[:, 17]
pts = {z: n.sample(np.full(40, z), rng) for z in Z}
out = np.zeros((61, 61))
for i, a in enumerate(Z):
    ea, fa = pts[a]
    for j, b in enumerate(Z):
        eb, fb = pts[b]
        d = (1 - fa) * n.cost[ea] + n.table[n.v[ea], n.u[eb]] + fb * n.cost[eb]
        out[i, j] = np.median(d) / speed[group[b]] / 60
np.save(H / "minutes.npy", out)
print(out.min(), np.median(out), out.max())
