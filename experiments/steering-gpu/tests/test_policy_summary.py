from policy_summary import summarise
from rules import CALENDAR


def test_claims():
    rows = []
    for i,d in enumerate(CALENDAR):
        n = 10 if i else 10000
        paths = {}
        for key in ("stay","once100","once50","replan100","replan50"):
            new = key.startswith("replan")
            paths[key] = dict(requests=n,wait=n*(100-3*new),early=n,served=n,misplaced=.3 if new else .5,moves=1,seconds=3600)
        c = {t:dict(width=w,coverage=.8) for t,w in zip(("1700","1800","1840"),(10,9,7))}
        rows.append(dict(date=d,confidence=c,paths=paths))
    out = summarise(rows)
    assert out["passed"] and out["scenarios"]["100"]["contrasts"]["stay"]["seconds"]["lower"]==3
    rows[0]["paths"]["replan100"]["wait"] += 100000
    out = summarise(rows)
    assert abs(out["scenarios"]["100"]["contrasts"]["stay"]["seconds"]["mean"]-(3-10/len(rows)))<1e-9
    for r in rows:
        r["paths"]["stay"]["misplaced"] = None
        r["confidence"]["1840"]["coverage"] = .4
        r["paths"]["once100"]["wait"] = 96*r["paths"]["once100"]["requests"]
    bad = summarise(rows)
    assert not bad["passed"] and not bad["confidence_pass"]
    assert not bad["scenarios"]["100"]["rider_pass"] and not bad["scenarios"]["100"]["placement_pass"]
