"""The rollout again, as a list of events and a full search over pairs. Shares no code with rollout.cpp. Slow on purpose."""
import math


def rollout(city, w, move, stop, target, lo, hi):
    road, table = city.road.tolist(), city.arrive
    app = [int(a) for a in w.c[:, 5]]
    due = {}                                    # second -> [(car, edge, share, zone)]
    for j, c in enumerate(w.c.tolist()):
        due.setdefault(max(w.t, 10 * math.ceil(c[4] / 10)), []).append((j, int(c[0]), c[1], int(c[2])))
    parked, queue, record, seen, later = {}, [], {}, None, sorted(range(len(w.r)), key=lambda i: (w.r[i, 8], i))

    def path(e, x, f, y):
        if e == f and x <= y:
            return (y - x) * road[e][2]
        return (1 - x) * road[e][2] + float(table[int(road[f][0]), int(road[e][1])]) + y * road[f][2]

    drives = []
    for t in range(w.t, stop, 10):
        for j, *where in due.pop(t, []):
            parked[j] = tuple(where)
        if t == w.t:
            for j, to in zip(move[0].tolist(), move[1].tolist()):
                e, x, _ = parked.pop(j)
                d = math.ceil(path(e, x, int(to[0]), to[1]) / w.speed[int(to[3])])
                drives.append(d)
                spot = (j, int(to[0]), to[1], int(to[2]))
                if d == 0:
                    parked[j] = spot[1:]
                else:
                    due.setdefault(10 * math.ceil((t + d) / 10), []).append(spot)
        if t == target:
            seen = {}
            for j, (_, _, z) in parked.items():
                seen[app[j], z] = seen.get((app[j], z), 0) + 1
        while later and w.r[later[0], 8] <= t:
            queue.append(later.pop(0))
        rest = []
        for i in queue:
            f, y, _, _, g, u, z, _, ask, a, speed, ride, _ = w.r[i].tolist()
            if t - ask >= 600:
                continue
            offers = []
            for j, (e, x, _) in parked.items():
                if app[j] == a:
                    eta = 30 + math.ceil(path(e, x, int(f), y) / speed)
                    if eta <= 480 and t - ask + eta < 600:
                        offers.append((eta, j))
            if not offers:
                rest.append(i)
                continue
            eta, j = min(offers)
            del parked[j]
            record[i] = (j, t, eta)
            if z != 0:
                due.setdefault(10 * math.ceil((t + eta + ride + w.away[i]) / 10), []).append((j, int(g), u, int(z)))
        queue = rest
    wait = sum((record[i][1] + record[i][2] - w.r[i, 8]) if i in record else 600 for i in range(len(w.r)) if lo <= w.r[i, 8] < hi)
    return wait, record, seen, drives
