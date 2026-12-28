"""Read-only verification of the frozen fit results. Run on the Mac after export."""
import csv
import datetime
import hashlib
import json
import statistics
import sys
from pathlib import Path

import numpy as np


def check(ok, what):
    if not ok:
        raise ValueError(what)


def read(p):
    return json.loads(p.read_text())


def close(x,y):
    return abs(x-y)<1.e-9


def verify(folder):
    freeze = read(folder/"freeze.json")
    root = Path(__file__).resolve().parents[1]
    for name,want in freeze["sha256"].items():
        if name.startswith("out/policy/"):
            p = folder/Path(name).name
        elif name.startswith("out/"):
            continue  # these input files live on the box
        else:
            p = root/name
        check(hashlib.sha256(p.read_bytes()).hexdigest()==want,name)
    dates = freeze["dates"]
    check(len(dates)==len(set(dates))==23 and all("2023-09-01"<=d<="2024-02-29" and datetime.date.fromisoformat(d).weekday()==4 for d in dates),"dates")
    report = read(folder/"summary.json")
    metrics = []
    for d in dates:
        x = read(folder/(d+".json"))
        check(x["date"]==d and x["run"]==freeze["run"],d)
        r = {"date":d}
        for path,v in x["paths"].items():
            idle = np.array(v["idle"])
            target = np.array(v["target"])
            check(np.array_equal(idle.sum(1),target.sum(1)),path)
            gap = np.maximum(target-idle,0).sum()/idle.sum() if idle.sum() else None
            check(v["misplaced"]==gap,path)
            r[path+"_seconds"] = v["wait"]/v["requests"]
            r[path+"_early_pp"] = 100*v["served"]/v["early"]
            r[path+"_misplaced"] = gap
            r[path+"_empty_h"] = v["seconds"]/3600
        for rate in ("100","50"):
            steps = [v for k,v in x["decisions"].items() if k.startswith(rate+"-")]
            check(len(steps)==12 and sum(v["accepted"] for v in steps)==x["paths"]["replan"+rate]["moves"],d)
            for s in steps:
                good = [i for i,n in enumerate(s["wins"]) if n>=48]
                best = min(good,key=lambda i:s["means"][i],default=0)
                check(s["share"]==(0,25,50,100)[best] and len(set(s["cars"]))==s["accepted"]<=s["offered"],d)
                if rate=="100":
                    check(s["accepted"]==s["offered"],d)
        for t,c in x["confidence"].items():
            for k in ("coverage","width"):
                r[t+"_"+k]=c[k]
        metrics.append(r)
    draw = np.random.default_rng(271224).choice(23,size=(20000,23))
    for rate,scenario in report["scenarios"].items():
        for base,vals in scenario["contrasts"].items():
            for metric,sign,name in (("seconds",1,"seconds"),("early_pp",-1,"service_pp")):
                diff = [sign*(r[base+"_"+metric]-r["replan"+rate+"_"+metric]) for r in metrics]
                check(close(statistics.mean(diff),vals[name]["mean"]),base)
                ordered = sorted(np.array(diff)[draw].mean(1))
                check(close(.05*ordered[999]+.95*ordered[1000],vals[name]["lower"]),base)
    writer = csv.DictWriter(sys.stdout,fieldnames=list(metrics[0]))
    writer.writeheader()
    writer.writerows(metrics)


if __name__=="__main__":
    verify(Path(sys.argv[1]))
