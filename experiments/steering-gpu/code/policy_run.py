"""One fit Friday per stage. Rebuild the exact evening from its accepted orders."""
import fcntl
import json
import os
from pathlib import Path
import sys
import time

import numpy as np

import study as st
from data import History
from engines import played
from gpu import Batch, Card, orders, pack
from policy import Target, action, choose, draw_dates, observe, suggest, weights, world
from rules import CALENDAR, DECISIONS, END, FUTURES, HI, LO, SEED, SHARES, TARGET, TESTS, key
from store import HOME, HERE, OUT, digest, save_json, sha

CLOCKS = (LO, LO+3600, TARGET-1200)
HISTORY = None                   # read-only in forked workers
ROOT = OUT / "policy"


def make(job):
    v, f, source = job
    return pack(HISTORY.city, world(v, HISTORY, f, source))


def predict(v, h, target, pool, card, stay_only=False):
    c = h.city
    which = draw_dates(v, weights(v,h))
    packs = pool.map(make, [(v,f,src) for f,src in enumerate(which)], 2)
    b = Batch(packs, 3*len(v.idle))
    first = [(j, orders(p,c,action([],0))[0], 0) for j,p in enumerate(packs)]
    with card:
        b.upload(card)
        base = b.run(first)
        free = base[2][:,:,:c.NZ].copy()
        if stay_only:
            return free, None, None
        flow, _ = suggest(v,h,which,free,target)
        jobs, kerbs, offset = [], [], 0
        for share in SHARES[1:]:
            move = action(flow,share)
            jobs.extend((j,orders(p,c,move)[0],offset) for j,p in enumerate(packs))
            kerbs.append(move[1])
            offset += len(move[1])
        b.kerbs(c,np.vstack(kerbs))
        moved = b.run(jobs)
    wait = np.vstack([base[0],moved[0].reshape(3,FUTURES)])
    counts = np.array([p["scored"] for p in packs])
    loss = (wait+v.past[1])/(counts+v.past[0])
    if not np.isfinite(loss).all() or loss.min()<0 or loss.max()>600:
        raise ValueError("invalid forecast")
    return free, flow, loss


def accept(e,t,move,rate):
    car,to = move
    if rate == 100:
        return car,to
    if rate != 50:
        raise ValueError(rate)
    take = np.random.default_rng([SEED,key(e.date),t,502]).random(len(e.c))[car] < .5
    return car[take],to[take]


def current(c,e,day,t,path):
    s,drive = played(c,e,t,path)
    prior = [(car,to,at+seconds) for (at,car,to),seconds in zip(path,drive)]
    return observe(c,e,s,t,day.recent(t,c),prior)


def outcome(c,e,path,target):
    s,drive = played(c,e,TARGET,path)
    idle = s["idle"]
    z = c.IX[s["cars"][idle,2].astype(int)]
    counts = np.zeros((2,c.NZ),int)
    np.add.at(counts,(e.c[idle,5].astype(int),z),1)
    want = np.array([target(a,row) for a,row in enumerate(counts)])
    if not np.array_equal(counts.sum(1),want.sum(1)):
        raise ValueError("target changed fleet size")
    gap = int(np.abs(want-counts).sum())
    log = played(c,e,END+10,path)[0]["log"]
    t = e.r[:,8]
    score = (t>=LO)&(t<HI)
    early = (t>=LO)&(t<TARGET)
    wait = np.where(log[:,0]>=0,log[:,1]+log[:,2]-t,600)
    if (wait[score]<0).any() or (wait[score]>600).any():
        raise ValueError("invalid rider log")
    return dict(requests=int(score.sum()), wait=int(wait[score].sum()), early=int(early.sum()),
                served=int((log[early,0]>=0).sum()), idle=counts.tolist(), target=want.tolist(),
                misplaced=gap/(2*len(idle)) if len(idle) else None, moves=sum(map(len,drive)),
                seconds=sum(int(x.sum()) for x in drive))


def confidence(free,actual,demand):
    lo,hi = np.percentile(free,[10,90],axis=0)
    w = demand/demand.sum()
    return dict(width=float(((hi-lo)*w).sum()),coverage=float((((lo<=actual)&(actual<=hi))*w).sum()),
                low=lo.tolist(),high=hi.tolist())


def evaluate(c,e,day,h,rule,forecast,reference=None):
    target = Target(rule,h.counts,len(h.dates))
    result = {"stay":outcome(c,e,[],target)}
    actual = np.array(result["stay"]["idle"])
    conf, decisions, paths = {}, {}, {100:[],50:[]}
    for t in DECISIONS:
        cache = {}
        for rate,path in paths.items():
            v = current(c,e,day,t,path)
            k = v.digest()
            if k not in cache:
                cache[k] = forecast(v,h,target,False)
            free,flow,loss = cache[k]
            if reference is not None and not path:
                reference(t,free,flow,loss)
            selected = SHARES[choose(loss)]
            move = action(flow,selected)
            if not np.isin(move[0],v.idle).all() or len(np.unique(move[0])) != len(move[0]):
                raise ValueError("non-idle or duplicate order")
            car,to = accept(e,t,move,rate)
            decisions[f"{rate}-{st.clock(t)}"] = dict(share=selected, offered=len(move[0]), accepted=len(car),
                means=loss.mean(1).tolist(),wins=(loss<loss[0]).sum(1).tolist(),cars=car.tolist(),to=to.tolist())
            if t == LO:
                once = accept(e,t,action(flow,100),rate)
                result[f"once{rate}"] = outcome(c,e,[(t,*once)],target)
            if len(car):
                path.append((t,car,to))
        if t in CLOCKS:
            plain = current(c,e,day,t,[])
            hit = cache.get(plain.digest())
            free = hit[0] if hit else forecast(plain,h,target,True)[0]
            conf[st.clock(t)] = confidence(free,actual,h.counts[0])
    for rate,path in paths.items():
        result[f"replan{rate}"] = outcome(c,e,path,target)
    return dict(paths=result,confidence=conf,decisions=decisions)


def validate_first():
    a = json.loads((OUT/"audit.json").read_text())
    v = json.loads((OUT/"verdict.json").read_text())
    if (a["stop"] or v["stop"] or v["invented_town"] or a["first_files"]!=4 or a["repeated"]!=12
            or abs(a["cost"]-v["cost_seconds_per_request"])>1e-10 or a["cost"]>1):
        raise SystemExit("First test has no verified pass")
    return digest(sha(OUT/"audit.json"),sha(OUT/"verdict.json"),sha(HOME/"POLICY_PROTOCOL.md"),sha(HERE/"policy_run.py"))


def tagged(d,tag):
    p = ROOT/f"{d}.json"
    if not p.exists():
        return None
    x = json.loads(p.read_text())
    checksum = x.pop("checksum")
    if x["date"] != d or x["tag"] != tag or digest(x) != checksum or len(x["decisions"])!=24:
        raise ValueError(f"Wrong inputs or damaged policy result for {d}")
    return x


def main(d):
    global HISTORY
    if d not in CALENDAR:
        raise SystemExit("fit Fridays only")
    lock = open(Path.home()/"lab/cpu.lock","a")
    fcntl.flock(lock,fcntl.LOCK_EX)
    start = time.monotonic()
    run = st.prepare(False)
    if any(json.loads((OUT/f"{k}.json").read_text())["tag"] != run for k in ("check","trace")):
        raise SystemExit("First test gates do not match these inputs")
    tag = digest(run,validate_first(),d)
    ROOT.mkdir(exist_ok=True)
    if tagged(d,tag):
        print(d,"verified existing")
        return
    h = HISTORY = History(st.R,d)
    e,day = st.R.evening(d),st.R.day(d)
    def compare(t,free,flow,loss):
        with np.load(OUT/f"rollouts/{d}-{st.clock(t)}.npz") as x:
            if (str(x["tag"])!=digest(run,"rollouts",d,t) or not np.array_equal(free,x["free"])
                    or not np.array_equal(loss,x["loss"]) or choose(loss)!=int(x["choice"])):
                raise ValueError(f"Unsteered decisions disagree on {d} {t}")
    with st.pool(8) as pool:
        card = Card(st.C)
        def forecast(v,h,target,plain):
            print(d,st.clock(v.t),"confidence" if plain else "decision",round(time.monotonic()-start,1),flush=True)
            return predict(v,h,target,pool,card,plain)
        try:
            answer = evaluate(st.C,e,day,h,st.RULE,forecast,compare if d in TESTS else None)
        finally:
            card.close("policy",date=d)
    row = dict(date=d,tag=tag,run=run,**answer)
    save_json(ROOT/f"{d}.json",dict(**row,checksum=digest(row)))
    tagged(d,tag)
    print(d,"done",round(time.monotonic()-start,1),"GPU total",card.used,flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
