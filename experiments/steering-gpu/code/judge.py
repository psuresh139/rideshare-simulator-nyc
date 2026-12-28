"""Hash without opening data, or evaluate the ordered sets after explicit release."""
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import statistics
import sys

import numpy as np
import pandas as pd

import data
import gpu
import judge_build
import judge_guard as gate
import policy_run as pr
import rivals
import store
import study as st
from policy import Target
from policy_summary import summarise
from rules import CALENDAR, END, HI, INVENTED, SEED, START
from store import OUT, digest, save_json, sha


def load_month(m,c):
    gate.allow(m)
    base = gate.ROOT/"extracts"
    note = json.loads((base/f"{m}.json").read_text())
    path = base/f"{m}.parquet"
    if note["days"]!=gate.days(m) or note["month"]!=m or note["sha"]!=sha(path):
        raise ValueError("wrong or damaged later extract")
    result = {}
    for d in gate.days(m):
        frame = pd.read_parquet(path,columns=data.COLUMNS+["d"],filters=[("d","==",dt.date.fromisoformat(d))])
        day = data.Day(d,frame)
        if not len(day.t) or (np.diff(day.t)<0).any():
            raise ValueError(d)
        late = ((day.go==0)&(day.t>=HI)&(day.t<END)).sum()
        inbound = ((day.go>0)&(day.drop>=HI)&(day.drop<END+600)).sum()
        if not late or not inbound:
            raise ValueError("incomplete late coverage "+d)
        result[d] = day
    return result,data.fit_speeds(list(result.values()),c),note["sha"]


def evaluate(c,rec,day,speed,rule):
    d = day.date
    h = pr.HISTORY = data.History(rec,d)
    if h.dates!=CALENDAR or max(h.dates)>=d:
        raise ValueError("later data in forecast")
    e = data.Evening(c,day,speed,data.shares(rec.flows,CALENDAR))
    target = Target(rule,h.counts,len(h.dates))
    rival = rivals.simple(c,e,day,h,target)
    with st.pool(1 if INVENTED else 8) as pool:
        card = gpu.Card(c)
        def forecast(v,h,target,plain):
            return pr.predict(v,h,target,pool,card,plain)
        try:
            answer = pr.evaluate(c,e,day,h,rule,forecast)
        finally:
            card.close("later",date=d)
    answer["paths"]["simple"] = rival
    answer["coverage_counts"] = dict(late=int(((day.go==0)&(day.t>=HI)&(day.t<END)).sum()),
        inbound=int(((day.go>0)&(day.drop>=HI)&(day.drop<END+600)).sum()),
        returns=[int(((day.go==g)&(day.t>=START)&(day.t<END)).sum()) for g in range(1,10)])
    return answer


def existing(p,d,code,run,source):
    x = json.loads(p.read_text())
    if (x.pop("checksum")!=digest(x) or x["date"]!=d or x["code"]!=code or x["run"]!=run
            or x["source"]!=source or len(x["decisions"])!=24):
        raise ValueError(f"stale or damaged result {p}")
    return x


def report(part,code,run):
    base = gate.ROOT/part
    rows,files = [],{}
    for d in gate.dates(part):
        gate.allow(d[:7])
        p = base/f"{d}.json"
        source = sha(gate.ROOT/"extracts"/(d[:7]+".parquet"))
        rows.append(existing(p,d,code,run,source))
        files[d] = sha(p)
    summary = summarise(rows)
    def simple(metric):
        return statistics.mean(metric(x["paths"]["simple"]) for x in rows)
    extra = dict(wait=simple(lambda v:v["wait"]/v["requests"]),early_pp=simple(lambda v:100*v["served"]/v["early"]),
                 hours=simple(lambda v:v["seconds"]/3600),wins=sum(x["paths"]["simple"]["wait"]<x["paths"]["replan100"]["wait"] for x in rows))
    gaps = [x["paths"]["simple"]["misplaced"] for x in rows if x["paths"]["simple"]["misplaced"] is not None]
    extra.update(misplaced=statistics.mean(gaps) if gaps else None,zero_idle=len(rows)-len(gaps))
    draw = np.random.default_rng(SEED).integers(len(rows),size=(20000,len(rows)))
    def paired(metric):          # simple rival minus GPU replanning, one Friday per week, the same draws as summarise
        x = np.array([metric(r["paths"]["simple"])-metric(r["paths"]["replan100"]) for r in rows],float)
        low,one,top,high = np.percentile(x[draw].mean(1),[2.5,5,95,97.5])
        return dict(mean=float(x.mean()),lower=float(one),upper=float(top),interval=[float(low),float(high)],dates=x.tolist())
    if any(x["paths"]["simple"][k]!=x["paths"]["replan100"][k] for x in rows for k in ("requests","early")):
        raise ValueError("rider counts differ")
    extra["minus_replan100"] = dict(seconds=paired(lambda v:v["wait"]/v["requests"]),rider_hours=paired(lambda v:v["wait"]/3600),
                                    empty_hours=paired(lambda v:v["seconds"]/3600),service_pp=paired(lambda v:100*v["served"]/v["early"]))
    extra["empty_hours"] = dict(simple=extra["hours"],replan100=summary["means"]["replan100"]["hours"])
    result = dict(part=part,code=code,run=run,files=files,summary=summary,simple=extra)
    out = base/"report.json"
    if out.exists() and json.loads(out.read_text())!=result:
        raise ValueError("cannot change completed report")
    save_json(out,result)
    print(part, json.dumps(result,sort_keys=True),flush=True)


def main(part,job):
    if part not in gate.MONTHS or job not in (*gate.MONTHS[part],*gate.dates(part),"report"):
        raise PermissionError("unknown stage")
    if any(k.startswith("STEER_") for k in os.environ):
        raise PermissionError("no STEER_ overrides in the real run")
    code = gate.allow(gate.MONTHS[part][0])
    lock = open(Path.home()/"lab/cpu.lock","a")
    fcntl.flock(lock,fcntl.LOCK_EX)
    if code!=gate.allow(gate.MONTHS[part][0]):
        raise PermissionError("release changed")
    if INVENTED:
        raise ValueError("use the isolated test harness")
    run = st.prepare(False)
    freeze = json.loads((OUT/"policy/freeze.json").read_text())
    if run!=freeze["run"] or any(sha(store.HOME/p)!=h for p,h in freeze["sha256"].items()):
        raise ValueError("frozen study changed")
    base = gate.ROOT/part
    base.mkdir(exist_ok=True)
    gpu.OUT = store.OUT = base
    if job=="report":
        return report(part,code,run)
    if job in gate.MONTHS[part]:
        return judge_build.month(job)
    days,speed,source = load_month(job[:7],st.C)
    p = base/f"{job}.json"
    if not p.exists():
        if (base/"report.json").exists():
            raise ValueError("missing result after report")
        result = evaluate(st.C,st.R,days[job],speed,st.RULE)
        x = dict(code=code,run=run,source=source,date=job,**result)
        save_json(p,dict(**x,checksum=digest(x)))
    existing(p,job,code,run,source)
    print(part,job,"complete",flush=True)


if __name__=="__main__":
    if sys.argv[1:]==["hash"]:
        print(gate.fingerprint())
    else:
        main(*sys.argv[1:])
