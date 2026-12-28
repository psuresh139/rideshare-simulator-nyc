"""What the policy sees, the futures it imagines, the flow it suggests and the choice it makes."""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import linear_sum_assignment

from data import returns
from rules import BEATS, FUTURES, LO, HI, SEED, SHARES, STOP, TARGET, key
from store import digest

NEVER = 10**9          # a time no rollout reaches


@dataclass
class View:
    """Everything the policy may know at time t. observe() is the only place where the recorded evening is read."""
    date: str
    t: int
    idle: np.ndarray          # car IDs, ascending
    idle_app: np.ndarray
    idle_at: np.ndarray       # n x 4 points
    trip: np.ndarray          # cars with a rider, or on the way to one
    trip_app: np.ndarray
    trip_zone: np.ndarray     # pickup zone
    trip_begin: np.ndarray    # when the rider boards
    drive: np.ndarray         # cars driving empty on our orders
    drive_app: np.ndarray
    drive_to: np.ndarray
    drive_arrive: np.ndarray
    ask: np.ndarray           # waiting riders: edge, share of the edge, zone, area, request time, app
    ask_id: np.ndarray        # their row in the evening, for the record only
    past: tuple               # riders since 17:00 already served or missed: how many, and their summed wait
    recent: np.ndarray        # last half hour of requests and drop-offs by app and zone

    def digest(self):
        return digest(*(np.asarray(v) if not isinstance(v, (str, int)) else v for v in self.__dict__.values()))


def observe(city, evening, state, t, recent, moves=()):
    """The view at time t. moves: (car, 4-column destination, arrival time) arrays for each earlier order, oldest first.
    state holds each car's true destination and release time. Neither may leave this function for a car that is still busy."""
    r, log, app = evening.r, state["log"], evening.c[:, 5].astype(np.int64)
    idle = np.sort(state["idle"])
    nc = len(evening.c)
    zone, begin = np.zeros(nc, np.int64), np.full(nc, -1)
    i = np.flatnonzero(log[:, 0] >= 0)
    i = i[np.argsort(log[i, 1], kind="stable")]              # a car's last match wins
    j = log[i, 0].astype(int)
    zone[j], begin[j] = r[i, 2].astype(int), (log[i, 1] + log[i, 2]).astype(int)
    to, arrive = np.zeros((nc, 4)), np.full(nc, -1)
    for car, where, when in moves:
        to[car], arrive[car] = where, when
    free = np.zeros(nc, bool)
    free[idle] = True
    drive = np.flatnonzero(~free & (arrive > t))             # a car cannot be matched before it arrives, so this order is its latest
    trip = np.flatnonzero(~free & (arrive <= t) & (begin >= 0))
    open_ = np.flatnonzero((r[:, 8] <= t) & (log[:, 0] < 0) & (t - r[:, 8] < 600))
    gone = (r[:, 8] >= LO) & (r[:, 8] < HI) & (r[:, 8] <= t)
    gone[open_] = False
    wait = np.where(log[gone, 0] >= 0, log[gone, 1] + log[gone, 2] - r[gone, 8], 600.)
    return View(evening.date, int(t), idle, app[idle], state["cars"][idle, :4].copy(), trip, app[trip], zone[trip], begin[trip], drive, app[drive], to[drive], arrive[drive],
                r[np.ix_(open_, [0, 1, 2, 3, 8, 9])], open_, (int(gone.sum()), float(wait.sum())), recent)


def weights(view, history):
    """How much each other Friday looks like the last half hour."""
    now = np.sqrt(view.recent)
    gap = np.array([((np.sqrt(d.recent(view.t, history.city)) - now) ** 2).mean() for d in history.days])
    w = np.exp(-gap)
    return w / w.sum()


@dataclass
class World:
    """One future, in the form the study engines read. Cars: idle now first come free at t, then trips and drives, then arrivals."""
    t: int
    c: np.ndarray            # cars x 7: point, time free, app, unused
    r: np.ndarray            # riders x 13: waiting now, then later requests
    away: np.ndarray
    speed: np.ndarray        # street speed by area for a car sent now
    car: np.ndarray          # the evening's car ID, -1 for an arrival
    source: str              # the Friday it came from

    def scored(self):
        return (self.r[:, 8] >= LO) & (self.r[:, 8] < HI)

    def digest(self):
        return digest(self.t, self.c, self.r, self.away, self.speed)


def draw_dates(view, w):
    return np.random.default_rng([SEED, key(view.date), view.t, 1]).choice(len(w), FUTURES, p=w)


def world(view, history, f, which):
    """Future number f of this decision, taken from the other Friday `which`."""
    city, day, speed = history.city, history.days[which], history.speed[which]
    rng = lambda k: np.random.default_rng([SEED, key(view.date), view.t, 100 + f, k])  # noqa: E731
    t = view.t
    # Cars known now. A busy car gets a past trip that lasted longer than its own has so far.
    dest, gone = history.trips(view.trip_zone, view.trip_begin, np.maximum(0, t - view.trip_begin), rng(1))
    back = np.where(dest > 0, view.trip_begin + gone, NEVER)
    trip_at = city.points(np.where(dest > 0, dest, view.trip_zone), rng(2))
    # Later arrivals and requests, as recorded on the other Friday.
    inn = np.flatnonzero((day.go > 0) & (day.drop > t) & (day.drop < STOP))
    a = np.flatnonzero((day.go == 0) & (day.t > t) & (day.t < STOP))
    car = np.concatenate([view.idle, view.trip, view.drive])
    order = car.argsort()
    if (np.diff(car[order]) <= 0).any():
        raise ValueError("a car is counted twice")
    at = np.vstack([view.idle_at, trip_at, view.drive_to])[order]
    when = np.concatenate([np.full(len(view.idle), t), back, view.drive_arrive])[order]
    app = np.concatenate([view.idle_app, view.trip_app, view.drive_app])[order]
    c = np.vstack([np.column_stack([at, when, app, np.zeros(len(car))]), np.column_stack([city.points(day.dest[inn], rng(3)), day.drop[inn], day.app[inn], np.zeros(len(inn))])])
    # Riders waiting now, with a guessed trip, then the other Friday's later requests.
    zone = view.ask[:, 2].astype(np.int64)
    to1, gone1 = history.trips(zone, view.ask[:, 4].astype(np.int64), np.zeros(len(zone), np.int64), rng(4))
    to2, away2 = returns(day, a, history.p, rng(5).random(len(a)), rng(6))
    pick = np.vstack([view.ask[:, :4], city.points(day.pu[a], rng(7))])
    to, z = np.concatenate([to1, to2]), np.concatenate([zone, day.pu[a]])
    stop = city.points(np.where(to > 0, to, z), rng(8))
    stop[:, 2] = to
    ask, who = np.concatenate([view.ask[:, 4], day.t[a]]).astype(np.int64), np.concatenate([view.ask[:, 5], day.app[a]])
    r = np.column_stack([pick, stop, ask, who, speed[city.group[z], ask // 3600], np.concatenate([gone1, day.dur[a]]), np.arange(len(ask))])
    return World(t, np.ascontiguousarray(c, float), np.ascontiguousarray(r, float), np.concatenate([np.zeros(len(zone)), away2]).astype(float), np.ascontiguousarray(speed[:, t // 3600], float),
                 np.concatenate([car[order], np.full(len(inn), -1)]).astype(np.int64), day.date)


# ---------------------------------------------------------------- target and flow
def whole(x, n=None):
    """Whole numbers with the same total: round down, then the largest remainders, smaller zone first."""
    n = int(np.floor(x.sum() + .5)) if n is None else n
    q = np.floor(x).astype(np.int64)
    lack = n - q.sum()
    if not 0 <= lack <= len(x):
        raise ValueError("rounding is off by more than one car a zone")
    q[np.argsort(-(x - q), kind="stable")[:lack]] += 1
    return q


class Target:
    """Step 1's rule with its counts taken again for 19:00 on Fridays. rule: {'name': 'greedy'} or {'name': 'winner', 'alpha', 'r', 'weight'}."""

    def __init__(self, rule, counts, dates):
        self.rule, self.dates = rule, dates
        self.net = counts[1] - counts[2]
        self.share = (counts[0] + 1) / (counts[0] + 1).sum(1, keepdims=True)

    def greedy(self, app, n):
        left, g = self.net[app].copy(), np.zeros(self.net.shape[1], np.int64)
        for _ in range(n):
            z = int(left.argmax())
            g[z] += 1
            left[z] -= self.dates
        return g

    def __call__(self, app, here):
        """Cars wanted in each zone at 19:00, given the whole-number forecast of cars that will be there anyway."""
        n = int(here.sum())
        if n == 0:
            return np.zeros_like(here)
        g = self.greedy(app, n)
        if self.rule["name"] == "greedy":
            return g
        if self.rule["name"] != "winner":
            raise ValueError(f"unknown target rule {self.rule['name']}")
        s = ((1 - self.rule["alpha"]) * self.share[app] + self.rule["alpha"] * g / n) * np.exp(np.asarray(self.rule["weight"])[app])
        return whole((1 - self.rule["r"]) * n * s / s.sum() + self.rule["r"] * here, n)


def cheapest(cost, zone, spare):
    """Match cars (rows) to places (columns): as many places as possible, then the least total cost. inf marks a pair that is not allowed.
    At most spare[z] cars leave zone z. Returns the place of each car, -1 to stay."""
    n, m = cost.shape
    if not n or not m or not np.isfinite(cost).any():
        return np.full(n, -1)
    fill = 10 * n * (cost[np.isfinite(cost)].max() + 1)       # one more place filled outweighs any saving in time
    stay = np.full((n, n), np.inf)                            # one stay place per car, usable only by cars of its own zone
    at = 0
    for z in np.unique(zone):
        i = np.flatnonzero(zone == z)
        must = max(0, len(i) - int(spare[z]))
        stay[np.ix_(i, np.arange(at, at + len(i)))] = np.r_[np.full(must, -4. * fill), np.zeros(len(i) - must)]
        at += len(i)
    row, col = linear_sum_assignment(np.hstack([cost - fill, stay]))
    out = np.full(n, -1)
    out[row] = np.where(col < m, col, -1)
    return out


def suggest(view, history, which, free, target):
    """The full suggested flow, both apps, shortest drives first within each app. free: futures x apps x zones, cars free at 19:00 with nothing sent."""
    city, left = history.city, TARGET - view.t
    speed = history.speed[which][:, :, view.t // 3600]                      # futures x areas
    need = int(np.ceil(.8 * len(which)))
    slowest = np.sort(speed, axis=0)[::-1][need - 1]                        # the speed that at least 80% of futures reach
    slowness = (1 / speed).mean(0)
    out, plan = [], []
    zone = city.IX[view.idle_at[:, 2].astype(int)]
    for app in (0, 1):
        here = whole(free[:, app].mean(0))
        want = target(app, here)
        gap = want - here
        now = np.bincount(zone[view.idle_app == app], minlength=city.NZ)
        spare = np.minimum(np.maximum(0, -gap), now)
        plan.append((here, want, now))
        i = np.flatnonzero((view.idle_app == app) & (spare[zone] > 0))
        lack = np.repeat(np.arange(city.NZ), np.maximum(0, gap))
        if not len(i) or not len(lack):
            continue
        to = np.vstack([city.points(np.full(k, city.Z[z]), np.random.default_rng([SEED, key(view.date), view.t, app, int(city.Z[z]), 801])) for z, k in enumerate(np.maximum(0, gap)) if k])
        area = to[:, 3].astype(int)
        far = city.distance(view.idle_at[i], to)
        seconds = far * slowness[area]
        seconds[np.ceil(far / slowest[area]) > left] = np.inf
        place = cheapest(seconds, zone[i], spare)
        go = np.flatnonzero(place >= 0)
        order = go[np.lexsort((view.idle[i[go]], seconds[go, place[go]]))]
        sent = np.bincount(zone[i[order]], minlength=city.NZ)
        if (sent > now).any() or (sent > spare).any() or len(np.unique(place[order])) != len(order):
            raise ValueError("the flow sends more cars than a zone can spare")
        out.append(dict(app=app, car=view.idle[i[order]], to=to[place[order]], seconds=seconds[order, place[order]]))
    return out, np.array(plan)


def action(flow, percent):
    """The part of the flow that this action sends now: car IDs in ascending order and their destinations."""
    car, to = [np.zeros(0, np.int64)], [np.zeros((0, 4))]
    for f in flow:
        k = (percent * len(f["car"]) + 50) // 100
        car.append(f["car"][:k])
        to.append(f["to"][:k])
    car, to = np.concatenate(car), np.vstack(to)
    o = car.argsort()
    return car[o], to[o]


def in_world(w, move):
    """The same move with this future's car numbers."""
    known = w.car[w.car >= 0]
    i = np.searchsorted(known, move[0])
    if len(i) and ((i >= len(known)).any() or (known[np.minimum(i, len(known) - 1)] != move[0]).any()):
        raise ValueError("a moved car is not in this future")
    return i.astype(np.int32), np.ascontiguousarray(move[1], float)


def choose(loss):
    """loss: actions x futures. The lowest mean among actions that beat sending nothing in enough futures, otherwise nothing."""
    need = int(np.ceil(BEATS / FUTURES * loss.shape[1]))
    good = [a for a in range(1, len(SHARES)) if (loss[a] < loss[0]).sum() >= need]
    return min(good, key=lambda a: (loss[a].mean(), a), default=0)
