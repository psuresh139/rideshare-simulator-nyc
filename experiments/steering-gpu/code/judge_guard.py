"""Release check for the two later sets. Computing the hash reads no new data."""
import calendar
import datetime as dt
import hashlib
import json
from pathlib import Path
from rules import SEALED, study
from store import HOME, HERE, OUT, sha
from study import SCIENCE

ROOT = HOME/"judge"
MONTHS = {"first":("2024-05","2024-06"),"judgment":("2024-09","2024-10")}
FILES = sorted(set(SCIENCE)|{"policy_run.py","policy_summary.py","rivals.py","judge.py","judge_guard.py","judge_build.py",
                            "judge.sh","env.sh","store.py","states.so","rollout_cpu.so","exactfast.so","rollout.so"})


def days(m):
    if m not in MONTHS["first"]+MONTHS["judgment"]:
        raise PermissionError(m)
    y,k = map(int,m.split("-"))
    return [str(d) for i in range(1,calendar.monthrange(y,k)[1]+1) if study(d:=dt.date(y,k,i))]


def dates(part):
    return [d for m in MONTHS[part] for d in days(m)]


def fingerprint():
    names = [HERE/f for f in FILES]+[HOME/f for f in ("PROTOCOL.md","POLICY_PROTOCOL.md","POLICY_JUDGE_PROTOCOL.md","RIVAL_PROTOCOL.md")]
    names += [OUT/"policy/freeze.json",OUT/"fit.npz",OUT/"plan.json"]
    return hashlib.sha256(json.dumps([(p.name,sha(p)) for p in names]).encode()).hexdigest()


def first_complete(code):
    path = ROOT/"first/report.json"
    if not path.is_file():
        return False
    report = json.loads(path.read_text())
    if report.get("code")!=code or report.get("part")!="first" or report.get("summary",{}).get("dates")!=len(dates("first")):
        return False
    return all(report["files"][d]==sha(ROOT/"first"/f"{d}.json") for d in dates("first"))


def allow(m):
    if m in SEALED or m not in MONTHS["first"]+MONTHS["judgment"]:
        raise PermissionError(f"forbidden month {m}")
    go = ROOT/"GO"
    if not go.is_file():
        raise PermissionError("reviewed GO is absent")
    code = fingerprint()
    if go.read_text().strip()!=code:
        raise PermissionError("reviewed hash differs")
    if m in MONTHS["judgment"] and not first_complete(code):
        raise PermissionError("May and June must be reported first")
    return code
