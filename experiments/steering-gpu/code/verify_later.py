"""Read-only completeness checks for one finished set. No scores are displayed."""
import hashlib
import json
from pathlib import Path
import sys
import judge_guard as gate

def require(ok,detail):
    if not ok:
        raise ValueError(detail)


def verify(part):
    root = gate.ROOT
    base = root/part
    code = gate.allow(gate.MONTHS[part][0])
    report = json.loads((base/"report.json").read_text())
    dates = gate.dates(part)
    require(report["code"]==code and report["part"]==part and report["summary"]["dates"]==len(dates),"wrong report")
    require(sorted(report["files"])==dates and sorted(p.stem for p in base.glob("20*.json"))==dates,"wrong dates")
    for m in gate.MONTHS[part]:
        gate.allow(m)
        note = json.loads((root/"extracts"/f"{m}.json").read_text())
        src = gate.sha(root/"extracts"/f"{m}.parquet")
        require(note["sha"]==src and note["days"]==gate.days(m),m)
        print(m,src)
        for d in gate.days(m):
            p = base/f"{d}.json"
            require(gate.sha(p)==report["files"][d],d)
            x=json.loads(p.read_text())
            require(x["date"]==d and x["source"]==src and x["code"]==code and x["run"]==report["run"],d)
            require(len(x["decisions"])==24 and len(x["confidence"])==3 and len(x["paths"])==6,d)
            require(len({(v["requests"],v["early"]) for v in x["paths"].values()})==1,d)
            c=x["coverage_counts"]
            require(c["late"]>0 and c["inbound"]>0,d)
            print(d,"late",c["late"],"inbound",c["inbound"])
    print("verified",part,len(dates),code)


if __name__=="__main__":
    verify(sys.argv[1])
