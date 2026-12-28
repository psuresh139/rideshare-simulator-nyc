"""Pair the supplementary results with the already frozen fit outcomes."""
import json
from pathlib import Path
import statistics as stats
import sys
from rules import CALENDAR,TESTS
from store import digest,save_json,sha


def load(folder,n,d):
    x=json.loads((folder/f"{n}-{d}.json").read_text())
    if x["date"]!=d or x["fleet"]!=n or x["checksum"]!=digest(x["paths"]):
        raise ValueError(d)
    if n==7000:
        f=folder.parent/"policy"/f"{d}.json"
        freeze=json.loads((f.parent/"freeze.json").read_text())
        if freeze["sha256"][f"out/policy/{d}.json"]!=sha(f):
            raise ValueError("fit mismatch")
        x["paths"].update(json.loads(f.read_text())["paths"])
    return x["paths"]


def summary(folder,n,dates):
    rows=[load(folder,n,d) for d in dates]
    def mean(k,func):
        return stats.mean(func(v[k]) for v in rows)
    wait=lambda v:v["wait"]/v["requests"]
    if any(len(set(x["requests"] for x in row.values()))!=1 for row in rows):
        raise ValueError("rider counts differ")
    result={}
    for k in ("stay","once100","simple","replan100"):
        gaps=[r[k]["misplaced"] for r in rows if r[k]["misplaced"] is not None]
        diff=[wait(r[k])-wait(r["replan100"]) for r in rows]
        result[k]=dict(mean_requests=mean(k,lambda v:v["requests"]),
                       saved_rider_hours=stats.mean((r["stay"]["wait"]-r[k]["wait"])/3600 for r in rows),
                       wait=mean(k,wait),early=mean(k,lambda v:100*v["served"]/v["early"]),
                       hours=mean(k,lambda v:v["seconds"]/3600),misplaced=stats.mean(gaps) if gaps else None,zero=len(rows)-len(gaps),
                       saving_vs_stay=mean("stay",wait)-mean(k,wait),replan_saving=stats.mean(diff),
                       replan_wins=sum(x>0 for x in diff),ties=diff.count(0))
    return result


if __name__=="__main__":
    folder=Path(sys.argv[1])
    save_json(folder/"simple.json",summary(folder,7000,CALENDAR))
    if len(sys.argv)>2:
        save_json(folder/"fleets.json",{n:summary(folder,n,TESTS) for n in (5000,7000,10000)})
