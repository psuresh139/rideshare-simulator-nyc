"""The first GPU test, one command per stage. python study.py doctor | data | plan | fit | states | check | trace | rollouts | exact
Then python verdict.py. Each stage skips what is already finished and made from the same inputs, so a stage cut off by a power loss is simply run again."""
import argparse
import fcntl
import json
import multiprocessing as mp
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np

import build_fridays
from box import open_city
from data import Records, History, data_tag, fit
from policy import View, action, choose, draw_dates, in_world, observe, suggest, weights, world, Target
from rules import CALENDAR, CHECK_AT, CHECK_FUTURES, DECISIONS, FUTURES, INVENTED, SHARES, TESTS
from store import HERE, HOME, OUT, digest, load, note, save_json, save_npz, sha, strays

STEP1 = Path(os.environ.get("STEER_STEP1", HOME.parent / "fleet-gpu/out"))
SCIENCE = ("rules.py", "build_fridays.py", "box.py", "data.py", "policy.py", "engines.py", "gpu.py", "study.py", "engine.cpp", "exact.cpp", "exactfast.cpp", "states.cpp", "rollout.cpp", "rollout.cu", "build.sh")
clock = lambda t: f"{t // 3600:02d}{t % 3600 // 60:02d}"  # noqa: E731
C = R = None                                    # city and records, set in the parent and shared with forked workers
PAST, SEEN, RULE = {}, {}, None


def plan():
    p = OUT / "plan.json"
    if not p.exists():
        raise SystemExit("Run the plan stage first: python study.py plan --target greedy|winner")
    return json.loads(p.read_text())


def prepare(views=True):
    """Open the city and the fitted records, and return the tag that every result of this run must carry."""
    global C, R, RULE
    C = open_city()
    base = data_tag(C)
    R = Records(C, digest("fit", base, *(sha(HERE / k) for k in ("rules.py", "data.py"))))
    RULE = plan()["rule"]
    tag = digest("run", base, R.tag, RULE, sha(HOME / "PROTOCOL.md"), {k: sha(HERE / k) for k in SCIENCE})
    if views:
        for d in TESTS:
            x = load(OUT / f"states/{d}.npz", digest(tag, "states", d))
            if x is None:
                raise SystemExit(f"No usable state file for {d}. Run the states stage first.")
            for t in DECISIONS:
                SEEN[d, t] = View(d, t, *(x[f"{t}-{k}"] for k in FIELDS), tuple(x[f"{t}-past"].tolist()), x[f"{t}-recent"])
    return tag


FIELDS = [k for k in View.__dataclass_fields__ if k not in ("date", "t", "past", "recent")]


def learn(dates):
    for d in dates:
        PAST[d] = History(R, d)


def pool(workers):
    """Workers share the parent's tables. Made before the card is opened."""
    return mp.get_context("fork").Pool(workers)


# ---------------------------------------------------------------- work done in the pool
def make_state(job):
    d, t = job
    e = R.evening(d)
    s, _ = played(C, e, t)
    return observe(C, e, s, t, R.day(d).recent(t, C))


def make_world(job):
    from gpu import pack
    d, t, f, which = job
    w = world(SEEN[d, t], PAST[d], f, which)
    return pack(C, w), w.digest()


def make_flow(job):
    d, t, which, free = job
    h = PAST[d]
    return suggest(SEEN[d, t], h, which, free, Target(RULE, h.counts, len(h.dates)))


def futures(d, t):
    w = weights(SEEN[d, t], PAST[d])
    return w, draw_dates(SEEN[d, t], w)


def small_flow(d, t, n):
    """A flow from n futures and the scalar rollout, for the checks only."""
    _, which = futures(d, t)
    w = [world(SEEN[d, t], PAST[d], f, which[f]) for f in range(n)]
    nothing = (np.zeros(0, np.int32), np.zeros((0, 4)))
    free = np.array([scalar(C, x, nothing)[3] for x in w])
    flow, _ = make_flow((d, t, which[:n], free))
    return w, [action(flow, s) for s in SHARES]


def check_engines(job):
    d, t = job
    w, moves = small_flow(d, t, 2)
    out = dict(date=d, time=clock(t), movers=[len(m[0]) for m in moves])
    for x in w:
        a = exact(C, x, [in_world(x, m) for m in moves], logs=True, fast=False)
        b = exact(C, x, [in_world(x, m) for m in moves], logs=True) if F is not None else a
        same = a[2].tobytes() == b[2].tobytes() and a[0].tobytes() == b[0].tobytes()
        nothing = a[2][0].tobytes() == untouched(C, x).tobytes()
        out["fast_equals_study"], out["zero_equals_untouched"] = out.get("fast_equals_study", True) and same, out.get("zero_equals_untouched", True) and nothing
    return out


def scalar_logs(job):
    d, t = job
    w, moves = small_flow(d, t, 1)
    from gpu import pack
    return pack(C, w[0]), moves, [scalar(C, w[0], in_world(w[0], m)) for m in moves]


def exact_future(job):
    d, f, tag, source = job
    path = OUT / f"exact/{d}-{f}.npz"
    mine = digest(tag, "exact", d, f, source)
    x = load(OUT / f"rollouts/{d}-{clock(CHECK_AT)}.npz", digest(tag, "rollouts", d, CHECK_AT))
    if x is None:
        raise RuntimeError(f"no usable GPU result for {d} at {clock(CHECK_AT)}")
    if load(path, mine, dict(wait=(len(SHARES),), served=(len(SHARES),))) is not None:
        return d, f, 0.
    tic = time.monotonic()
    w = world(SEEN[d, CHECK_AT], PAST[d], f, int(x["which"][f]))
    if w.digest() != str(x["worlds"][f]):
        raise RuntimeError(f"{d} future {f}: this is not the future the GPU saw")
    flow = [dict(car=x["flow_car"][i], to=x["flow_to"][i]) for i in (np.flatnonzero(x["flow_app"] == a) for a in (0, 1))]
    wait, served, _ = exact(C, w, [in_world(w, action(flow, s)) for s in SHARES])
    save_npz(path, mine, wait=wait, served=served, scored=w.scored().sum(), date=np.array(d), future=f)
    return d, f, time.monotonic() - tic


# ---------------------------------------------------------------- stages
def doctor(a):
    """Is everything here that the run needs? Opens no trip file."""
    need = [HERE / k for k in SCIENCE] + [HOME / "PROTOCOL.md"] + [HERE / k for k in ("states.so", "rollout_cpu.so", "exactfast.so", "rollout.so")]
    if not INVENTED:
        from box import GATES, NEAR
        need += [build_fridays.RAW / f"{m}.parquet" for m in sorted({d[:7] for d in CALENDAR})] + [GATES / "zone_cost.npy", Path.home() / "uber-data/moves-v1/arrive.npy", Path.home() / "uber-data/split-v1/network.npz",
                                                                                                    NEAR / "near.npz", NEAR / "near_arrive.npy", NEAR / "near_leave.npy", build_fridays.ZONES]
    missing = [str(p) for p in need if not p.exists()]
    print("INVENTED TOWN" if INVENTED else "real city", "| dates", TESTS, "of", len(CALENDAR), "fit Fridays")
    print("disk free", shutil.disk_usage(OUT).free // 2**30, "GB; processors", os.cpu_count())
    if Path("/proc/meminfo").exists():
        print(Path("/proc/meminfo").read_text().splitlines()[2])
    print("missing:", *(missing or ["nothing"]), sep="\n  ")
    if missing:
        raise SystemExit(1)


def data(a):
    build_fridays.DATA.mkdir(parents=True, exist_ok=True)
    strays(build_fridays.DATA)
    for m in sorted({d[:7] for d in CALENDAR}):
        build_fridays.month(m)


def make_plan(a):
    """Fix the target rule before anything is scored. 'winner' needs step 1's primary claim, H2, to have passed."""
    if a.target not in ("greedy", "winner"):
        raise SystemExit("Name the rule: --target greedy or --target winner")
    rule, why = dict(name=a.target), {}
    if a.target == "winner":
        v, z = json.loads((STEP1 / "verdict.json").read_text()), json.loads((STEP1 / "frozen.json").read_text())
        if v["H2"]["passed"] is not True:
            raise SystemExit("Step 1's H2 did not pass, so the protocol says: greedy")
        if z["zones"] != open_city().Z.tolist():
            raise SystemExit("Step 1's zones are in another order")
        rule |= {k: z[k] for k in ("alpha", "r", "weight")}
        why = dict(verdict=sha(STEP1 / "verdict.json"), frozen=sha(STEP1 / "frozen.json"))
    old = json.loads((OUT / "plan.json").read_text()) if (OUT / "plan.json").exists() else None
    if old and old["rule"] != rule and (OUT / "rollouts").exists():
        raise SystemExit("Rollouts exist under another target rule. Keep them and start in a new STEER_OUT folder.")
    if not old or old["rule"] != rule:
        save_json(OUT / "plan.json", dict(at=time.strftime("%Y-%m-%d %H:%M:%S"), rule=rule, source=why, protocol=sha(HOME / "PROTOCOL.md")))
    print("target rule", a.target)


def make_fit(a):
    city = open_city()
    tag = digest("fit", data_tag(city), *(sha(HERE / k) for k in ("rules.py", "data.py")))
    if load(OUT / "fit.npz", tag) is None:
        arrays, late = fit(city)
        save_npz(OUT / "fit.npz", tag, **arrays)
        save_json(OUT / "coverage.json", late)
    print("fit", tag)


def states(a):
    tag = prepare(views=False)
    (OUT / "states").mkdir(exist_ok=True)
    strays(OUT / "states")
    todo = [d for d in TESTS if load(OUT / f"states/{d}.npz", digest(tag, "states", d)) is None]
    for d in todo:
        R.day(d)
    with pool(min(a.workers, 12)) as p:
        for d in todo:
            seen = p.map(make_state, [(d, t) for t in DECISIONS], 1)
            save_npz(OUT / f"states/{d}.npz", digest(tag, "states", d), **{f"{v.t}-{k}": np.asarray(getattr(v, k)) for v in seen for k in [*FIELDS, "past", "recent"]})
            print(d, "idle at 17:00, 18:00, 18:50:", [len(seen[k].idle) for k in (0, 6, 11)], flush=True)


def check(a):
    tag = prepare()
    old = OUT / "check.json"
    if old.exists() and json.loads(old.read_text())["tag"] == tag:
        return print("check already passed")
    learn(TESTS[:3])
    with pool(min(a.workers, 3)) as p:
        rows = p.map(check_engines, [(d, CHECK_AT) for d in TESTS[:3]], 1)
    print(*rows, sep="\n")
    if not all(r["fast_equals_study"] and r["zero_equals_untouched"] for r in rows):
        raise SystemExit("ENGINE MISMATCH")
    if F is None and not INVENTED:
        raise SystemExit("exactfast.so is missing")
    save_json(old, dict(tag=tag, rows=rows))


def trace(a):
    """Does the card follow the scalar rollout for every rider, on two dates and three decisions?"""
    from gpu import Batch, Card, orders
    tag = prepare()
    old = OUT / "trace.json"
    if old.exists() and json.loads(old.read_text())["tag"] == tag:
        return print("trace already passed")
    jobs = [(d, t) for d in (TESTS[0], TESTS[len(TESTS) // 2]) for t in (DECISIONS[0], DECISIONS[6], DECISIONS[11])]
    learn(sorted({d for d, _ in jobs}))
    with pool(min(a.workers, 6)) as p:
        made = p.map(scalar_logs, jobs, 1)
    b = Batch([m[0] for m in made], sum(len(m[1]) for q in made for m in q[1]))
    kerbs, roll, at = [], [], 0
    for i, (pk, moves, _) in enumerate(made):
        for m in moves:
            roll.append((i, orders(pk, C, m)[0], at))
            kerbs.append(m[1])
            at += len(m[1])
    card = Card(C)
    with card:
        b.upload(card)
        b.kerbs(C, np.vstack(kerbs))
        wait, served, free, _, tr = b.run(roll, trace=True)
    card.close("trace", longest_kernel_s=round(b.longest.value, 3))
    rows, k = [], 0
    for (d, t), (pk, moves, logs) in zip(jobs, made):
        for s, m, (w, n, log, f, _) in zip(SHARES, moves, logs):
            got = b.log(jobs.index((d, t)), tr[k])
            bad = np.flatnonzero((got != log).any(1))
            rows.append(dict(date=d, time=clock(t), share=s, movers=len(m[0]), riders=len(log), different=len(bad), wait_equal=bool(wait[k] == w), served_equal=bool(served[k] == n), free_equal=bool((free[k, :, :C.NZ] == f).all())))
            if len(bad):
                print("first differences", d, t, s, bad[:3], got[bad[:3]].tolist(), log[bad[:3]].tolist())
            k += 1
    print(*rows, sep="\n")
    if not all(r["different"] == 0 and r["wait_equal"] and r["served_equal"] and r["free_equal"] for r in rows):
        raise SystemExit("TRACE MISMATCH")
    save_json(old, dict(tag=tag, rows=rows))


SHAPES = dict(wait=(len(SHARES), FUTURES), served=(len(SHARES), FUTURES), which=(FUTURES,), worlds=(FUTURES,), scored=(FUTURES,))


def rollouts(a):
    from gpu import Batch, Card, orders
    tag = prepare()
    for name in ("check", "trace"):
        p = OUT / f"{name}.json"
        if not p.exists() or json.loads(p.read_text())["tag"] != tag:
            raise SystemExit(f"The {name} stage has not passed for these inputs.")
    (OUT / "rollouts").mkdir(exist_ok=True)
    strays(OUT / "rollouts")
    path = lambda d, t: OUT / f"rollouts/{d}-{clock(t)}.npz"  # noqa: E731
    todo = {d: [t for t in DECISIONS if load(path(d, t), digest(tag, "rollouts", d, t), SHAPES) is None] for d in TESTS}
    learn([d for d in TESTS if todo[d]])
    n, tic, card = 0, time.monotonic(), None
    with pool(a.workers) as p:                       # forked before the card is opened
        for d in TESTS:
            for g in range(0, len(todo[d]), a.group):
                ts = todo[d][g:g + a.group]
                drawn = [futures(d, t) for t in ts]
                made = p.map(make_world, [(d, t, f, w[1][f]) for t, w in zip(ts, drawn) for f in range(FUTURES)], 4)
                packs, names = [m[0] for m in made], [m[1] for m in made]
                del made
                b = Batch(packs, 3 * sum(len(SEEN[d, t].idle) for t in ts))        # joined before the card is taken
                nothing = action([], 0)
                first = [(i, orders(q, C, nothing)[0], 0) for i, q in enumerate(packs)]
                card = card or Card(C)
                with card:
                    b.upload(card)
                    stay = b.run(first, slice_=a.slice)
                    free = stay[2][:, :, :C.NZ].reshape(len(ts), FUTURES, 2, C.NZ)
                    flows = p.map(make_flow, [(d, t, w[1], free[i]) for i, (t, w) in enumerate(zip(ts, drawn))], 1)
                    kerbs, jobs, at = [], [], 0
                    for i, (flow, _) in enumerate(flows):
                        for s in SHARES[1:]:
                            m = action(flow, s)
                            jobs += [(i * FUTURES + f, orders(packs[i * FUTURES + f], C, m)[0], at) for f in range(FUTURES)]
                            kerbs.append(m[1])
                            at += len(m[1])
                    b.kerbs(C, np.vstack(kerbs))
                    sent = b.run(jobs, slice_=a.slice)
                for i, (t, (w, which), (flow, layout)) in enumerate(zip(ts, drawn, flows)):
                    v, j = SEEN[d, t], slice(i * FUTURES, (i + 1) * FUTURES)
                    pick = lambda q: np.vstack([stay[q][j][None], sent[q].reshape(len(ts), 3, FUTURES)[i]])  # noqa: E731, B023
                    scored = np.array([q["scored"] for q in packs[j]])
                    wait, served = pick(0), pick(1)
                    loss = (v.past[1] + wait) / (v.past[0] + scored)
                    if not np.isfinite(loss).all() or (loss < 0).any() or (loss > 600).any():
                        raise RuntimeError(f"{d} {clock(t)}: impossible loss")
                    cat = lambda k, e: np.concatenate([np.asarray(x[k]) for x in flow] + [e])  # noqa: E731, B023
                    save_npz(path(d, t), digest(tag, "rollouts", d, t), date=np.array(d), time=t, wait=wait, served=served, scored=scored, past=np.array(v.past), loss=loss, choice=choose(loss), free=free[i], layout=layout,
                             weights=w, which=which, sources=np.array(PAST[d].dates), worlds=np.array(names[j]), idle=len(v.idle), sent=[len(action(flow, s)[0]) for s in SHARES],
                             flow_car=cat("car", np.zeros(0, np.int64)), flow_to=np.vstack([x["to"] for x in flow] + [np.zeros((0, 4))]), flow_seconds=cat("seconds", np.zeros(0)),
                             flow_app=np.concatenate([np.full(len(x["car"]), x["app"]) for x in flow] + [np.zeros(0, int)]))
                    n += wait.size
                print(d, [clock(t) for t in ts], "rollouts", n, "GPU minutes", round(card.used, 2), flush=True)
    if card:
        card.close("rollouts", rollouts=n, seconds=round(time.monotonic() - tic, 1), group=a.group, longest_kernel_s=round(b.longest.value, 3))
    print("rollouts done:", n, "new")


def exact_check(a):
    tag = prepare()
    (OUT / "exact").mkdir(exist_ok=True)
    strays(OUT / "exact")
    learn(TESTS)
    tic = time.monotonic()
    source = {d: sha(OUT / f"rollouts/{d}-{clock(CHECK_AT)}.npz") for d in TESTS}
    with pool(a.workers) as p:
        done = p.map(exact_future, [(d, f, tag, source[d]) for d in TESTS for f in range(CHECK_FUTURES)], 1)
    note("exact", replays=4 * sum(s > 0 for *_, s in done), workers=a.workers, seconds=round(time.monotonic() - tic, 1))
    print("exact done:", len(done), "futures")


STAGES = dict(doctor=doctor, data=data, plan=make_plan, fit=make_fit, states=states, check=check, trace=trace, rollouts=rollouts, exact=exact_check)
if __name__ == "__main__":
    q = argparse.ArgumentParser(description=__doc__)
    q.add_argument("stage", choices=STAGES)
    q.add_argument("--target")
    q.add_argument("--workers", type=int, default=12)
    q.add_argument("--group", type=int, default=2, help="decisions on the card at once")
    q.add_argument("--slice", type=int, default=30, help="ten-second ticks per kernel")
    args = q.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.stage in ("states", "check", "trace", "rollouts", "exact"):
        from engines import F, exact, played, scalar, untouched
    lock = open(Path(os.environ.get("STEER_LOCKS", Path.home() / "lab")) / "cpu.lock", "a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("waiting for cpu.lock: another study is using the processors", flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
    tic = time.monotonic()
    STAGES[args.stage](args)
    note(args.stage, seconds=round(time.monotonic() - tic, 1), command=sys.argv[1:])
    print(args.stage, "finished in", round(time.monotonic() - tic, 1), "s")
