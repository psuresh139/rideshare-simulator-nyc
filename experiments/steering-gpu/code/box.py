"""The real street network and travel tables, read-only. Run from the gates folder on the box."""
import ctypes as ct
import sys
from pathlib import Path

import numpy as np

from rules import FLEET
from store import digest, sha

NEAR = Path.home() / "lab/tenx"
GATES = Path.home() / "uber-data/gates-v1"


class Near(ct.Structure):
    _fields_ = [(k, ct.c_void_p) for k in ("arrive", "leave", "arrive_low", "leave_low", "id")] + [("blocks", ct.c_int)]


class City:
    """What every other file needs to know about the streets. tests/town.py offers the same names for a small invented town."""

    def finish(self):
        self.Z = np.array(sorted(self.zones))
        self.NZ = len(self.Z)
        self.IX = np.full(266, -1, np.int32)
        self.IX[self.Z] = np.arange(self.NZ)
        k = self.near
        for name, kind in (("arrive", np.float32), ("leave", np.float32), ("arrive_low", np.float32), ("leave_low", np.float32), ("id", np.int32)):
            if k[name].dtype != kind or not k[name].flags.c_contiguous:
                raise ValueError(f"travel table {name} is {k[name].dtype}")
        self.near_struct = Near(*(k[q].ctypes.data for q in ("arrive", "leave", "arrive_low", "leave_low", "id")), k["arrive_low"].shape[1])
        if self.NZ > 64 or k["arrive_low"].shape[1] > 128:
            raise ValueError("more zones or neighbourhoods than the GPU code allows")

    def distance(self, a, b):
        """Directed street cost from each point a to each point b, both n x 4 (edge, share of the edge, zone, area)."""
        x, y, r = a[:, 0].astype(int), b[:, 0].astype(int), self.road
        far = ((1 - a[:, 1]) * r[x, 2])[:, None] + np.asarray(self.arrive[r[y, 0].astype(int)][:, r[x, 1].astype(int)], float).T + (b[:, 1] * r[y, 2])[None]
        same = (x[:, None] == y[None]) & (a[:, 1][:, None] <= b[:, 1][None])
        return np.where(same, (b[:, 1][None] - a[:, 1][:, None]) * r[x, 2][:, None], far)

    def points(self, zones, rng):
        e, x = self.sample(zones, rng)
        return np.column_stack([e, x, zones, self.group[zones]]).astype(float)


class Box(City):
    fleet, least = FLEET, 100          # least: trips an area and hour needs for its own speed on one Friday

    def __init__(self):
        sys.path.insert(0, "src/manhattan_matching/thickness")
        import city as streets
        n = self.n = streets.Network()
        self.arrive = np.load(Path.home() / "uber-data/moves-v1/arrive.npy", mmap_mode="r")
        self.road = np.ascontiguousarray(np.column_stack([n.u, n.v, n.cost]), dtype=float)
        self.zones, self.group, self.areas = streets.zones, streets.group, len(streets.areas)
        self.sample = n.sample
        self.zone_cost = np.load(GATES / "zone_cost.npy")
        z = dict(np.load(NEAR / "near.npz"))
        self.near = {k: np.load(NEAR / f"near_{k}.npy", mmap_mode="r") for k in ("arrive", "leave")} | z
        self.finish()

    def identity(self):
        """Hashes of the street inputs. Reading the two large tables takes a few seconds, so this runs once per stage."""
        data = Path.home() / "uber-data"
        return digest([sha(p) for p in (data / "split-v1/network.npz", data / "moves-v1/arrive.npy", GATES / "zone_cost.npy", NEAR / "near.npz", NEAR / "near_arrive.npy", NEAR / "near_leave.npy",
                                        Path("src/manhattan_matching/thickness/city.py"), Path("src/manhattan_matching/thickness/curb_order.json"), Path("docs/geography/zones-v1.csv"))])


def open_city():
    """The real city, or the invented one when STEER_CITY names a Python file."""
    import os
    other = os.environ.get("STEER_CITY")
    if not other:
        return Box()
    import importlib.util
    spec = importlib.util.spec_from_file_location("town", other)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.Town()
