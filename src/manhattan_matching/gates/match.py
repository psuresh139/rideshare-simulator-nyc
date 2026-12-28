"""The fleet whose median pickup time fits the records (GATES_PROTOCOL.md, amendment 1)."""
import json

import numpy as np
from analyze2 import R, load

x = load("fleet")
s = x[x.both == 0].groupby("fleet")[["pickup_median", "recorded_median", "pickup_p90", "recorded_p90", "utilization"]].mean()
grid = np.arange(s.index.min(), s.index.max() + 1, 500)
at = lambda c, k: float(np.interp(k, s.index, s[c]))  # noqa: E731
m = int(min(grid, key=lambda k: abs(at("pickup_median", k) - at("recorded_median", k))))
out = dict(match=m, **{c: at(c, m) for c in s.columns})
(R / "match.json").write_text(json.dumps(out))
print("MATCH", out)
