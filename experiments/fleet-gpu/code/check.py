"""Checks on one evening, before any score is trusted. python check.py DATE FLEET part...   parts: noop hook fast scalar"""
from fleet import *
import fleet

def main(date, size, parts):
    n = network()
    t0 = time.monotonic()
    f = Fork(n, date, size)
    pol, done = Policies(), {}
    rng = np.random.default_rng(5)
    tg = [pol.candidate(a, f.here[a], .5, .4, rng.normal(0, .3, NZ)) for a in (0, 1)]
    slots = [f.assign(a, tg[a])[0] for a in (0, 1)]
    lay = f.movers(slots)
    if "noop" in parts:            # an untouched replay through the hooked copy equals the study's own whole evening
        whole = run2.whole(n, f.e, f.c)
        for slow in (True, False):
            _, _, _, log = f.exact([NONE], logs=True, slow=slow)
            assert log[0].tobytes() == whole.tobytes(), f"no-op differs, slow={slow}"
        done["noop"] = "same bytes as run2.whole, both engines"
    if "hook" in parts:
        s0 = f.at
        assert not s0["busy"][s0["idle"]].any()
        for a in (0, 1):           # the counts come out as asked, and as many cars as possible stay put
            z = f.zone[a].copy(); m = slots[a] >= 0; z[m] = slots[a][m] // len(z)
            assert np.array_equal(np.bincount(z, minlength=NZ), tg[a][0]) and (~m).sum() == np.minimum(tg[a][0], f.here[a]).sum()
            assert np.array_equal(slots[a], slow_assign(f, a, tg[a][0]))
        for mode in (0, 1):
            s = f.state(*lay, mode)
            away = lay[0][s["drive"] > 0]
            rest = np.setdiff1d(np.arange(f.nc), lay[0])
            assert np.array_equal(np.sort(np.append(s["idle"], away)), np.sort(s0["idle"]))      # same cars
            assert np.array_equal(s["cars"][:, 5], s0["cars"][:, 5]) and np.array_equal(s["cars"][rest], s0["cars"][rest])
            assert np.array_equal(s["cars"][lay[0], :4], lay[1]) and np.array_equal(s["busy"][rest], s0["busy"][rest])
            assert np.array_equal(s["waiting"], s0["waiting"]) and s["next"] == s0["next"] and s["log"].tobytes() == s0["log"].tobytes()
            assert s["old"] == np.isin(s0["idle"][:s0["old"]], rest).sum()
            assert np.array_equal(s["idle"][-(len(lay[0]) - len(away)):] if len(away) < len(lay[0]) else [], lay[0][s["drive"] == 0])
            ev, ev0 = (sorted(zip(x["when"].tolist(), x["who"].tolist())) for x in (s, s0))
            assert ev == sorted(ev0 + [(FORK + int(d), int(j)) for j, d in zip(lay[0], s["drive"]) if d > 0])
        a = f.exact([lay], logs=True)[3]
        b = f.exact([lay], mode=2, logs=True, drive=np.zeros(len(lay[0])))[3]
        assert a.tobytes() == b.tobytes()                                                        # a drive of zero seconds is an instant move
        _, _, d, c = f.exact([lay], mode=1, logs=True)
        early = first_trip(c[0], lay[0]) < FORK + d[0]
        assert not early.any() and (d[0] > 0).all()
        one = (lay[0][:1], lay[1][:1])
        c = f.exact([one], mode=2, logs=True, drive=np.array([1800]))[3][0]
        assert first_trip(c, one[0])[0] >= FORK + 1800
        done["hook"] = f"{len(lay[0])} movers of {len(s0['idle'])} idle; cars, apps, busy cars, waiting riders and events conserved; no driven car matched before it arrives"
    if "fast" in parts:            # hooked fast engine against hooked original
        for mode in (0, 1):
            a, b = (f.exact([lay], mode=mode, logs=True, slow=s) for s in (True, False))
            assert a[3].tobytes() == b[3].tobytes() and a[2][0].tobytes() == b[2][0].tobytes(), f"mode {mode} differs"
        done["fast"] = "same bytes, instant and driven"
    fleet.Report().add("check", date=date, fleet=size, seconds=round(time.monotonic() - t0, 1), idle=[len(x) for x in f.idle], waiting=len(f.at["waiting"]), **done)
    print(date, size, done, round(time.monotonic() - t0, 1), "s, idle", [len(x) for x in f.idle], flush=True)

def first_trip(log, cars):
    """When each car was first matched after the fork, or infinity."""
    t = np.full(len(cars), np.inf)
    i = np.flatnonzero((log[:, 0] >= 0) & (log[:, 1] >= FORK))[::-1]
    i = i[np.argsort(-log[i, 1], kind="stable")]
    at = {int(c): k for k, c in enumerate(cars)}
    for q in i:
        k = at.get(int(log[q, 0]))
        if k is not None:
            t[k] = log[q, 1]
    return t

def slow_assign(f, app, target):
    """The assignment rule again, written the long way."""
    cost, zone, n = zone_cost(), f.zone[app], len(f.zone[app])
    spare = {o: np.flatnonzero(zone == o)[min(target[o], (zone == o).sum()):].tolist() for o in range(NZ)}
    out = np.full(n, -1)
    for z in range(NZ):
        for k in range(target[z] - f.here[app][z]):
            o = min((o for o in range(NZ) if spare[o]), key=lambda o: (cost[o, z], o))
            out[spare[o].pop(0)] = z * n + k
    return out

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3:])
