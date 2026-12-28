"""Additional descriptive comparisons. No writes to the original results."""
import fcntl
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

import numpy as np
import policy_run as pr
import study as st
from data import History
from gpu import Card
from policy import Target, action, choose, suggest
from rules import CALENDAR, DECISIONS, LO, SHARES, TESTS
from store import HERE, HOME, OUT, digest, save_json, sha

BASE = HOME/"comparisons"


def simple(c,e,day,h,target):
    path = []
    for t in DECISIONS:
        v = pr.current(c,e,day,t,path)
        now = np.zeros((2,c.NZ),np.int32)
        np.add.at(now,(v.idle_app,c.IX[v.idle_at[:,2].astype(int)]),1)
        flow,_ = suggest(v,h,np.arange(len(h.dates)),now[None],target)
        car,to = action(flow,100)
        if len(car):
            path.append((t,car,to))
    return pr.outcome(c,e,path,target)


def one(d):
    h = SimpleNamespace(city=st.C,dates=[x for x in CALENDAR if x!=d])
    rows = [CALENDAR.index(x) for x in h.dates]
    h.counts = st.R.counts[rows].sum(0)
    speed = st.R.day_speed[rows]
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",RuntimeWarning)
        h.speed = np.where(np.isnan(speed),np.nanmedian(speed,axis=0)[None],speed)
    return simple(st.C,st.R.evening(d),st.R.day(d),h,Target(st.RULE,h.counts,len(rows)))


def fleet(d,n):
    c = st.C
    c.fleet = n
    h = pr.HISTORY = History(st.R,d)
    day,e = st.R.day(d),st.R.evening(d)
    target = Target(st.RULE,h.counts,len(h.dates))
    results = dict(stay=pr.outcome(c,e,[],target),simple=simple(c,e,day,h,target))
    path = []
    with st.pool(8) as pool:
        card = Card(c)
        try:
            for t in DECISIONS:
                v = pr.current(c,e,day,t,path)
                _,flow,loss = pr.predict(v,h,target,pool,card)
                if t==LO:
                    results["once100"] = pr.outcome(c,e,[(t,*action(flow,100))],target)
                car,to = action(flow,SHARES[choose(loss)])
                if len(car):
                    path.append((t,car,to))
                print(n,d,st.clock(t),round(card.used,3),flush=True)
        finally:
            card.close("fleet",date=d,fleet=n)
    results["replan100"] = pr.outcome(c,e,path,target)
    return results


def main(n,dates):
    if (n==7000 and dates!=CALENDAR) or (n in (5000,10000) and (len(dates)!=1 or dates[0] not in TESTS)) or n not in (5000,7000,10000):
        raise ValueError("unplanned fleet or dates")
    lock = open(Path.home()/"lab/cpu.lock","a")
    fcntl.flock(lock,fcntl.LOCK_EX)
    run = st.prepare(False)
    freeze = json.loads((OUT/"policy/freeze.json").read_text())
    if run!=freeze["run"]:
        raise ValueError("changed first study")
    BASE.mkdir(exist_ok=True)
    tag = digest(run,pr.validate_first(),sha(HERE/"rivals.py"),sha(HOME/"RIVAL_PROTOCOL.md"),sha(HOME/"FLEET_PROTOCOL.md"),n)
    def path(d):
        return BASE/f"{n}-{d}.json"
    todo = []
    for d in dates:
        if not path(d).exists():
            todo.append(d)
        else:
            x = json.loads(path(d).read_text())
            if x["tag"]!=tag or x["date"]!=d or digest(x["paths"])!=x["checksum"]:
                raise ValueError(path(d))
    def write(d,paths):
        save_json(path(d),dict(date=d,fleet=n,tag=tag,paths=paths,checksum=digest(paths)))
        print(n,d,"done",flush=True)
    if n==7000:
        with st.pool(4) as p:
            for d,result in zip(todo,p.imap(one,todo)):
                write(d,dict(simple=result))
    else:
        # Keep the supplementary ledger separate, without redirecting fit inputs.
        import gpu,store
        gpu.OUT = BASE
        store.OUT = BASE
        for d in todo:
            write(d,fleet(d,n))


if __name__=="__main__":
    main(int(sys.argv[1]),sys.argv[2:] or CALENDAR)
