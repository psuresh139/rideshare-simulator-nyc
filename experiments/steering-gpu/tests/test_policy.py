"""What the policy may see and send. Each rule is then broken on purpose, and the same check must notice."""
import copy
import itertools

import numpy as np
import pytest
from conftest import GREEDY, NOTHING, WINNER

import data
import engines
import policy
from rules import BEATS, DECISIONS, FUTURES, SHARES, TARGET, TESTS

D0, D1 = TESTS[0], TESTS[1]


# ---------------------------------------------------------------- the flow
def flow_faults(kit, rule, spoil=None):
    """Count breaches of the flow rules, from the view and the flow alone. spoil changes the flow first."""
    bad = sent = 0
    for d, k in itertools.product((D0, D1), (0, 3, 6, 9, 11)):
        v, _, _ = kit.view(d, DECISIONS[k])
        which, worlds = kit.futures(v, 10)
        (flow, plan), free = kit.flow(v, which, worlds, rule)
        if spoil:
            spoil(v, flow)
        at = {int(j): i for i, j in enumerate(v.idle)}
        speed = kit.past[d].speed[which][:, :, v.t // 3600]
        for f in flow:
            app, sent = f["app"], sent + len(f["car"])
            bad += len(f["car"]) - len(set(f["car"].tolist()) & set(v.idle[v.idle_app == app].tolist()))       # each is an idle car of this app, once
            here, want, _ = plan[app]
            assert abs(here.sum() - free[:, app].sum(1).mean()) <= .5 and here.sum() == want.sum()
            for z in range(kit.city.NZ):
                mine = [j for j in v.idle[v.idle_app == app].tolist() if kit.city.IX[int(v.idle_at[at[j], 2])] == z]
                out = sum(kit.city.IX[int(v.idle_at[at[j], 2])] == z for j in f["car"].tolist() if j in at)
                come = int((kit.city.IX[f["to"][:, 2].astype(int)] == z).sum())
                bad += max(0, out - len(mine)) + max(0, out - max(0, here[z] - want[z])) + max(0, come - max(0, want[z] - here[z]))
            for j, to in zip(f["car"].tolist(), f["to"]):
                if j in at:
                    far = kit.city.distance(v.idle_at[at[j]][None], to[None])[0, 0]
                    late = np.ceil(far / speed[:, int(to[3])]) > TARGET - v.t
                    bad += int((~late).mean() < .8)
            bad += int((np.diff(f["seconds"]) < 0).any())
        counts = [len(policy.action(flow, s)[0]) for s in SHARES]
        bad += int(counts[0] != 0) + int(counts != sorted(counts)) + int(counts[-1] > len(v.idle))
        small, full = policy.action(flow, 25), policy.action(flow, 100)
        bad += len(set(small[0].tolist()) - set(full[0].tolist()))
    assert sent > 20
    return bad


@pytest.mark.parametrize("rule", [GREEDY, WINNER], ids=["greedy", "winner"])
def test_flow_never_sends_more_than_is_idle(kit, rule):
    assert flow_faults(kit, rule) == 0


def test_flow_faults_are_caught(kit, monkeypatch):
    def twice(v, flow):
        for f in flow:
            f["car"] = np.r_[f["car"], f["car"]]
            f["to"], f["seconds"] = np.vstack([f["to"], f["to"]]), np.r_[f["seconds"], f["seconds"]]
    def busy(v, flow):
        for f in flow:
            f["car"][:1] = v.trip[:1]
    assert flow_faults(kit, GREEDY, twice) > 0 and flow_faults(kit, GREEDY, busy) > 0
    honest = policy.cheapest
    monkeypatch.setattr(policy, "cheapest", lambda cost, zone, spare: honest(cost, zone, spare + 99))      # let every car of a zone go
    with pytest.raises(ValueError, match="more cars than a zone can spare"):
        flow_faults(kit, GREEDY)


def best_by_hand(cost, zone, spare):
    """Every possible matching of a tiny case."""
    n, m = cost.shape
    best = (0, 0.)
    for pick in itertools.product(range(-1, m), repeat=n):
        used = [p for p in pick if p >= 0]
        if len(used) != len(set(used)) or any(p >= 0 and not np.isfinite(cost[i, p]) for i, p in enumerate(pick)):
            continue
        if any(sum(p >= 0 and zone[i] == z for i, p in enumerate(pick)) > spare[z] for z in range(3)):
            continue
        best = min(best, (-len(used), round(sum(cost[i, p] for i, p in enumerate(pick) if p >= 0), 6)))
    return best


def test_matching_is_the_best_there_is():
    rng = np.random.default_rng(0)
    for _ in range(60):
        n, m = rng.integers(1, 6), rng.integers(1, 5)
        cost = np.where(rng.random((n, m)) < .3, np.inf, rng.integers(1, 900, (n, m)).astype(float))
        zone, spare = np.sort(rng.integers(0, 3, n)), rng.integers(0, 4, 3)
        got = policy.cheapest(cost, zone, spare)
        i = np.flatnonzero(got >= 0)
        assert (-len(i), round(cost[i, got[i]].sum(), 6)) == best_by_hand(cost, zone, spare)
        assert (np.bincount(zone[i], minlength=3) <= spare).all() and len(set(got[i])) == len(i)


# ---------------------------------------------------------------- cars on their way
def transit_faults(kit, forget=False, copy_back=False):
    """Give orders at 17:00 and 17:20, look at 17:30, and count cars that are missing or counted twice."""
    e = kit.rec.evening(D0)
    v0, _, _ = kit.view(D0, DECISIONS[0], evening=e)
    far = kit.city.points(np.full(len(v0.idle), 236), np.random.default_rng(1))
    o1 = (DECISIONS[0], v0.idle[::2].astype(np.int32), far[::2])
    v1, _, _ = kit.view(D0, DECISIONS[2], [o1], evening=e)
    free = np.setdiff1d(v1.idle, o1[1])
    o2 = (DECISIONS[2], free[:6].astype(np.int32), kit.city.points(np.full(len(free[:6]), 4), np.random.default_rng(2)))
    t, orders = DECISIONS[2] + 120, [o1, o2]
    state, drive = engines.played(kit.city, e, t, orders)
    moves = [(car, to, when + s) for (when, car, to), s in zip(orders, drive)]
    v = policy.observe(kit.city, e, state, t, kit.rec.day(D0).recent(t, kit.city), [] if forget else moves)
    if copy_back:                                  # also leave the car where it came from
        v.idle, v.idle_app, v.idle_at = np.r_[v.idle, v.drive], np.r_[v.idle_app, v.drive_app], np.vstack([v.idle_at, v.drive_to])
    known = np.flatnonzero(e.c[:, 4] <= t)         # every car that has reached the city by now
    truth = {int(c): (int(s), to) for car, to, when in moves for c, to, s in zip(car, to, when) if s > t}
    assert len(truth) >= 3
    bad = len(set(known.tolist()) ^ set(np.concatenate([v.idle, v.trip, v.drive]).tolist())) + len(set(truth) ^ set(v.drive.tolist()))
    which, worlds = kit.futures(v, 3)
    for w in worlds:
        seen, n = w.car[w.car >= 0], (w.car >= 0).sum()
        bad += int(n != len(known)) + int(len(np.unique(seen)) != n)
        for c, (arrive, to) in truth.items():
            i = np.flatnonzero(w.car == c)
            bad += int(len(i) != 1 or w.c[i[0], 4] != arrive or not np.array_equal(w.c[i[0], :4], to))
        # At 19:00 each app has as many cars free, driving or carrying a rider as it has cars. Nothing is free before it arrives.
        _, _, log, count, _ = engines.scalar(kit.city, w, NOTHING)
        got = log[:, 0] >= 0
        away, before = np.zeros(len(w.c), bool), got & (log[:, 1] < TARGET)
        last = {}
        for i in np.flatnonzero(before)[np.argsort(log[before, 1], kind="stable")]:
            last[int(log[i, 0])] = log[i, 1] + log[i, 2] + w.r[i, 11] + w.away[i] if w.r[i, 6] else np.inf
        for j, back in last.items():
            away[j] = back > TARGET
        free = (w.c[:, 4] <= TARGET) & ~away
        bad += int(abs(count.sum(1) - np.bincount(w.c[free, 5].astype(int), minlength=2)).sum())
    return bad


def test_cars_in_transit_are_counted_once(kit):
    assert transit_faults(kit) == 0


def test_miscounted_transit_is_caught(kit):
    assert transit_faults(kit, forget=True) > 0
    with pytest.raises(ValueError, match="counted twice"):
        transit_faults(kit, copy_back=True)


# ---------------------------------------------------------------- nothing from the future
def altered(e, day, t, log, rng):
    """The same evening up to t with a different future: later requests and arrivals, and the end of every trip still under way."""
    e, day = copy.copy(e), copy.copy(day)
    e.r, e.away, e.c = e.r.copy(), e.away.copy(), e.c.copy()
    late = e.r[:, 8] > t
    e.r[late, :8], e.r[late, 11] = e.r[rng.permutation(np.flatnonzero(late)), :8], rng.integers(60, 5000, late.sum())
    e.r[late, 9] = rng.integers(0, 2, late.sum())
    got = log[:, 0] >= 0
    until = np.where(got, log[:, 1] + log[:, 2] + e.r[:, 11] + e.away, np.inf)
    open_ = ~late & ((got & ((until > t) | (e.r[:, 6] == 0))) | (~got & (t - e.r[:, 8] < 600)))
    i = np.flatnonzero(open_)
    e.r[i, 4:8] = e.r[rng.permutation(np.flatnonzero(e.r[:, 6] > 0))[:len(i)], 4:8]
    e.r[i, 11] = np.where(got[i], np.maximum(0, t - log[i, 1] - log[i, 2]), 0) + rng.integers(1, 6000, len(i))
    e.away[i] = rng.integers(0, 2000, len(i))
    keep = np.flatnonzero(~late | (rng.random(len(late)) < .6))       # and a different number of requests
    e.r, e.away = np.ascontiguousarray(e.r[keep]), e.away[keep]
    inn = e.c[:, 4] > t
    e.c[inn, 4], e.c[inn, 5] = t + rng.integers(1, 9000, inn.sum()), rng.integers(0, 2, inn.sum())
    a, b = day.t >= t, day.drop >= t
    day.pu, day.dest, day.app, day.drop = day.pu.copy(), day.dest.copy(), day.app.copy(), day.drop.copy()
    day.pu[a & (day.pu > 0)], day.app[a] = 79, 1 - day.app[a]
    day.dest[b & (day.dest > 0)], day.drop[b] = 13, day.drop[b] + rng.integers(0, 900, b.sum())
    return e, day, len(i)


def leaks(kit, monkeypatch=None):
    """Decisions whose view, forecast, futures or flow change when only the future changes."""
    found = 0
    for d, k, seed in itertools.product((D0, D1), (0, 5, 11), (1, 2)):
        t = DECISIONS[k]
        v, state, e = kit.view(d, t)
        e2, day2, n = altered(e, kit.rec.day(d), t, state["log"], np.random.default_rng(seed))
        v2, state2, _ = kit.view(d, t, evening=e2, day=day2)
        assert n > 5 and not np.array_equal(state["cars"], state2["cars"])     # the true trip ends did change
        out = []
        for x in (v, v2):
            which, worlds = kit.futures(x, 4)
            (flow, plan), free = kit.flow(x, which, worlds)
            out.append((x.digest(), which.tolist(), [w.digest() for w in worlds], plan.tolist(), [f["car"].tolist() for f in flow]))
        found += sum(a != b for a, b in zip(*out))
    return found


def test_no_future_trip_or_trip_end_is_visible(kit):
    assert leaks(kit) == 0


@pytest.mark.parametrize("what", ["trip end", "later requests", "arrivals"])
def test_a_leak_is_caught(kit, monkeypatch, what):
    honest = policy.observe

    def leaky(city, evening, state, t, recent, moves=()):
        v = honest(city, evening, state, t, recent, moves)
        if what == "trip end":
            v.trip_zone = state["cars"][v.trip, 2].astype(int)                 # where the trip will really end
        elif what == "later requests":
            v.recent = v.recent + (evening.r[:, 8] > t).sum()
        else:
            soon = np.flatnonzero((evening.c[:, 4] > t) & (evening.c[:, 4] < t + 1200))
            v.idle, v.idle_app, v.idle_at = np.r_[v.idle, soon], np.r_[v.idle_app, evening.c[soon, 5].astype(int)], np.vstack([v.idle_at, evening.c[soon, :4]])
        return v
    monkeypatch.setattr(policy, "observe", leaky)
    assert leaks(kit) > 0


def test_forecast_leaves_the_date_out(kit):
    """Change everything about the test date. What the policy learned from other Fridays must not move."""
    def learned(include=False):
        rec = copy.copy(kit.rec)
        i = data.CALENDAR.index(D0)
        rec.counts, rec.day_speed, rec.flows = rec.counts.copy(), rec.day_speed.copy(), [[*f[:4], f[4] * (50 if f[0] == D0 and f[3] else 1), *f[5:]] for f in rec.flows]
        rec.counts[i] += 1000
        rec.day_speed[i] *= 3
        h = data.History(rec, D1 if include else D0)
        return [h.p.tolist(), h.counts.tolist(), np.nan_to_num(h.speed).tolist(), [x[0].tolist() for x in h.pools]], D0 in h.dates
    h = kit.past[D0]
    want = [h.p.tolist(), h.counts.tolist(), np.nan_to_num(h.speed).tolist(), [x[0].tolist() for x in h.pools]]
    got, inside = learned()
    assert got == want and not inside
    other, inside = learned(include=True)          # plan for another date and the changes do show
    assert inside and other != [kit.past[D1].p.tolist(), kit.past[D1].counts.tolist(), np.nan_to_num(kit.past[D1].speed).tolist(), [x[0].tolist() for x in kit.past[D1].pools]]


def test_busy_cars_get_trips_longer_than_they_have_lasted(kit):
    v, state, _ = kit.view(D0, DECISIONS[6])
    assert len(v.trip) > 5
    for w in kit.futures(v, 4)[1]:
        assert (w.c[np.isin(w.car, v.trip), 4] > v.t).all() and (w.c[w.car < 0, 4] > v.t).all()
        later = np.arange(len(w.r)) >= len(v.ask)
        assert (w.r[later, 8] > v.t).all() and (w.r[~later, 8] <= v.t).all() and np.array_equal(w.r[~later, :4], v.ask[:, :4])


# ---------------------------------------------------------------- target and choice
def test_targets(kit):
    h = kit.past[D0]
    here = np.array([5, 0, 9, 2, 0, 11])
    for rule in (GREEDY, WINNER):
        for app in (0, 1):
            t = policy.Target(rule, h.counts, len(h.dates))(app, here)
            assert t.sum() == here.sum() and (t >= 0).all()
    need, slow = (h.counts[1] - h.counts[2])[0] / len(h.dates), np.zeros(6, int)
    for _ in range(27):
        slow[int(np.argmax(np.round(need - slow, 9)))] += 1
    assert np.array_equal(slow, policy.Target(GREEDY, h.counts, len(h.dates))(0, here))


def test_choice_needs_three_quarters_of_futures():
    base = np.full((4, FUTURES), 100.)
    x = base.copy()
    need = int(np.ceil(BEATS / FUTURES * FUTURES))
    x[2, :need - 1] -= 50
    assert policy.choose(x) == 0
    x[2, :need] = 50
    assert policy.choose(x) == 2
    x[3] = 60                                      # beats nothing sent everywhere and has the lower mean
    x[2, :need] = 90
    assert policy.choose(x) == 3
    assert policy.choose(base) == 0


def test_weights_follow_the_formula(kit):
    v, _, _ = kit.view(D0, DECISIONS[4])
    h = kit.past[D0]
    raw = []
    for d in h.days:
        x = d.recent(v.t, kit.city).ravel().tolist()
        raw.append(np.exp(-sum((a ** .5 - b ** .5) ** 2 for a, b in zip(x, v.recent.ravel().tolist())) / len(x)))
    assert np.allclose(policy.weights(v, h), np.array(raw) / sum(raw))
