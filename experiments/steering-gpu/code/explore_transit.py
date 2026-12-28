"""Fit-only descriptive variant of the simple rival. No imports of later loaders."""
from pathlib import Path
import fcntl
import json
import statistics
import numpy as np
import rivals
from policy import Target,action,suggest
import policy_run as pr
import study as st
from rules import DECISIONS,CALENDAR
from store import HOME,HERE,OUT,save_json,sha,digest

DEST=HOME/"transit-fit"


def move(c,e,day,h,target):
    path=[]
    for t in DECISIONS:
        v=pr.current(c,e,day,t,path)
        counts=np.zeros((2,c.NZ),int)
        for apps,points in ((v.idle_app,v.idle_at),(v.drive_app,v.drive_to)):
            np.add.at(counts,(apps,c.IX[points[:,2].astype(int)]),1)
        if counts.sum()!=len(v.idle)+len(v.drive) or np.intersect1d(v.drive,v.idle).size:
            raise ValueError("transit overlap")
        flow,_=suggest(v,h,np.arange(len(h.dates)),counts[None],target)
        car,to=action(flow,100)
        if not np.isin(car,v.idle).all():
            raise ValueError("non-idle mover")
        if len(car):
            path.append((t,car,to))
    return pr.outcome(c,e,path,target)


if __name__=="__main__":
    lock=open(Path.home()/"lab/cpu.lock","a")
    fcntl.flock(lock,fcntl.LOCK_EX)
    run=st.prepare(False)
    if run!=json.loads((OUT/"policy/freeze.json").read_text())["run"]:
        raise ValueError("wrong run")
    tag=digest(run,sha(HERE/"explore_transit.py"),sha(HERE/"rivals.py"),sha(HOME/"TRANSIT_EXPLORATION.md"))
    DEST.mkdir(exist_ok=True)
    rivals.simple=move  # local forked workers reuse A1's fit-only speed and target construction
    rows={}
    with st.pool(4) as p:
        for d,new in zip(CALENDAR,p.imap(rivals.one,CALENDAR)):
            old=json.loads((rivals.BASE/f"7000-{d}.json").read_text())
            if old["date"]!=d or old["checksum"]!=digest(old["paths"]):
                raise ValueError(d)
            before=old["paths"]["simple"]
            if before["requests"]!=new["requests"]:
                raise ValueError("different riders")
            rows[d]=dict(before=before,after=new)
            save_json(DEST/f"{d}.json",dict(date=d,tag=tag,**rows[d]))
            print(d,"complete",flush=True)
    def report(which):
        out={}
        for k in ("before","after"):
            vals=[rows[d][k] for d in which]
            avg=lambda fn: statistics.mean(fn(x) for x in vals)
            out[k]=dict(wait=avg(lambda x:x["wait"]/x["requests"]),hours=avg(lambda x:x["seconds"]/3600),
                        service=avg(lambda x:100*x["served"]/x["early"]),misplaced=avg(lambda x:x["misplaced"]))
        out["fewer_hours"]=sum(rows[d]["before"]["seconds"]>rows[d]["after"]["seconds"] for d in which)
        out["faster"]=sum(rows[d]["before"]["wait"]>rows[d]["after"]["wait"] for d in which)
        out["dates"]=len(which)
        return out
    save_json(DEST/"summary.json",dict(tag=tag,all=report(CALENDAR),other=report([d for d in CALENDAR if d not in ("2023-12-15","2024-01-19")])))
