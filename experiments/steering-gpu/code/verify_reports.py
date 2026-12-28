"""Independent later-set checks using downloaded per-Friday files only."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def verify(base):
    doc=json.loads((base/"report.json").read_text())
    rows=[]
    for d,h in sorted(doc["files"].items()):
        p=base/(d+".json")
        check(hashlib.sha256(p.read_bytes()).hexdigest()==h,d)
        x=json.loads(p.read_text())
        check(x["date"]==d and x["code"]==doc["code"] and x["run"]==doc["run"],d)
        rows.append(x)
    n=len(rows)
    check(n=={"first":9,"judgment":8}[doc["part"]],"size")
    s=doc["summary"]
    def values(k,metric):
        return np.array([r["paths"][k][metric] for r in rows],float)
    def wait(k):
        return values(k,"wait")/values(k,"requests")
    def service(k):
        return 100*values(k,"served")/values(k,"early")
    def same(a,b):
        check(np.allclose(a,b,rtol=0,atol=1e-9),(a,b))
    picks=np.random.default_rng(271224).choice(n,(20000,n))
    def bounds(a,z):
        same(a.mean(),z["mean"])
        q=np.quantile(a[picks].mean(axis=1),[.025,.05,.95,.975])
        same(q[[0,3]],z["interval"])
        same(q[1],z["lower"])
        if "upper" in z:
            same(q[2],z["upper"])
    for k in ("stay","once100","replan100","simple","once50","replan50"):
        z=doc["simple"] if k=="simple" else s["means"][k]
        same(wait(k).mean(),z["wait"])
        same((values(k,"seconds")/3600).mean(),z["hours"])
        same(service(k).mean(),z["early_pp" if k=="simple" else "service"])
        print(k,"rider-hours saved",round(float((values("stay","wait")-values(k,"wait")).mean()/3600),3))
    for k in ("stay","once100"):
        z=s["scenarios"]["100"]["contrasts"][k]
        bounds(wait(k)-wait("replan100"),z["seconds"])
        bounds(service("replan100")-service(k),z["service_pp"])
    rival=doc["simple"]["minus_replan100"]
    bounds(wait("simple")-wait("replan100"),rival["seconds"])
    bounds((values("simple","wait")-values("replan100","wait"))/3600,rival["rider_hours"])
    bounds((values("simple","seconds")-values("replan100","seconds"))/3600,rival["empty_hours"])
    bounds(service("simple")-service("replan100"),rival["service_pp"])
    for t in ("1700","1800","1840"):
        for k in ("coverage","width"):
            same(np.mean([r["confidence"][t][k] for r in rows]),s["confidence"][t][k])
    print("verified",doc["part"],n)


if __name__=="__main__":
    verify(Path(sys.argv[1]))
