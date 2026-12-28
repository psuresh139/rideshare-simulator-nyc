"""One picture: where the best layout moves cars, and how long it helps. Run on the Mac from experiments/fleet-gpu.
python code/chart.py [folder of results] [folder for the picture]"""
import json
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.path import Path as MP
from matplotlib.patches import PathPatch

OUT, TO = (Path(sys.argv[k]) if len(sys.argv) > k else Path(d) for k, d in ((1, "out"), (2, ".")))
BLUE, RED, INK, SOFT = "#0b4dff", "#ff4a26", "#111418", "#5b6470"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 10.5, "svg.fonttype": "path", "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "axes.edgecolor": "#c9ced6"})

geo = json.loads((Path.home() / "uber-data/external/zones-v1/manhattan.geojson").read_text())
lay = pd.read_csv(OUT / "layouts.csv")
w = lay[(lay.fleet == 7000) & (lay["map"] == "winner")]
nights = w.date.nunique()
gap = (w.groupby("zone").after.sum() - w.groupby("zone").before.sum()) / nights
turn = np.deg2rad(61)       # lay the island on its side, downtown on the left
rot = np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])

def outline(f):
    g = f["geometry"]
    parts = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    v, c = [], []
    for ring in (r for p in parts for r in p):
        q = np.array(ring)[:, :2] - [-73.97, 40.78]
        q = q * [np.cos(np.deg2rad(40.78)), 1] @ rot.T
        v.append(q); c += [MP.MOVETO] + [MP.LINETO] * (len(q) - 2) + [MP.CLOSEPOLY]
    return MP(np.vstack(v), c)

fig = plt.figure(figsize=(10.5, 7.8), facecolor="white")
a = fig.add_axes([.02, .47, .96, .43])
fs = [f for f in geo["features"] if f["properties"]["eligible"]]
top = float(np.ceil(gap.abs().max() / 10) * 10)
cmap = LinearSegmentedColormap.from_list("d", [RED, "#eceef1", BLUE])
pc = PatchCollection([PathPatch(outline(f)) for f in fs], cmap=cmap, norm=TwoSlopeNorm(0, -top, top), edgecolor="white", linewidth=1.1)
pc.set_array(np.array([gap.get(f["properties"]["zone_id"], 0) for f in fs]))
a.add_collection(pc); a.autoscale_view(); a.set_aspect("equal"); a.axis("off")
name = {f["properties"]["zone_id"]: (f["properties"]["zone_name"], outline(f)) for f in fs}
for z in list(gap.nlargest(4).index) + list(gap.nsmallest(3).index):
    q = name[z][1].vertices
    a.annotate(f"{gap[z]:+.0f}", (q[:, 0].min() / 2 + q[:, 0].max() / 2, q[:, 1].min() / 2 + q[:, 1].max() / 2), ha="center", va="center", fontsize=9, color="white" if abs(gap[z]) > .45 * top else INK)
bar = fig.colorbar(pc, cax=fig.add_axes([.70, .50, .24, .014]), orientation="horizontal")
bar.outline.set_visible(False); bar.set_label("Free cars at 17:00, change per evening", color=SOFT)
fig.text(.04, .945, "Where the best layout puts free cars, against where they end up on their own", fontsize=15, weight="bold")
fig.text(.04, .915, f"Average of {nights} simulated evenings, September and October 2024, 7,000 starting cars. Downtown is on the left.", color=SOFT)

g = pd.read_csv(OUT / "breakdowns.csv")
b = fig.add_axes([.07, .09, .89, .27])
for mode, col, label in (("instant", BLUE, "Placed instantly"), ("driven", RED, "Cars must drive there")):
    y = g[(g.fleet == 7000) & (g["map"] == "winner") & (g["mode"] == mode) & (g.kind == "quarter")].sort_values("key").gain_vs_stay
    x = 17.125 + .25 * np.arange(8)
    b.plot(x, y, color=col, lw=2, marker="o", ms=7, mec="white", mew=1.5, label=label)
b.axhline(0, color=INK, lw=.8)
b.set_xticks(np.arange(17, 19.01, .25), [f"{int(h)}:{int(round(h % 1 * 60)):02d}" for h in np.arange(17, 19.01, .25)]); b.set_xlim(17, 19)
b.set_ylabel("Seconds saved per request"); b.grid(axis="y", color="#e7eaee", lw=.8); b.set_axisbelow(True)
b.spines[["top", "right", "left"]].set_visible(False); b.tick_params(length=0); b.legend(frameon=False, loc="upper right")
fig.text(.04, .395, "How long it helps: seconds saved against leaving cars alone, by when the ride was requested (average of evenings)", fontsize=12.5, weight="bold")
fig.savefig(TO / "map.svg"); fig.savefig(TO / "map.png", dpi=150)
