"""The only GO written here is under pytest's invented-town directory."""
import json
import pytest
from conftest import WINNER, town_file
import judge
import judge_guard as gate
import judge_build as builder
from store import sha,save_json
from rules import CALENDAR


def test_later(kit,tmp_path,monkeypatch):
    base = tmp_path/"judge"
    base.mkdir()
    monkeypatch.setattr(gate,"ROOT",base)
    monkeypatch.setattr(builder,"RAW",tmp_path/"raw")
    monkeypatch.setattr(gate,"fingerprint",lambda:"a"*64)
    assert len(gate.dates("first"))==9 and len(gate.dates("judgment"))==8
    for m in ("2024-03","2024-04","2024-05","2024-06","2024-09","2024-10"):
        with pytest.raises(PermissionError):
            builder.month(m)
        with pytest.raises(PermissionError):
            judge.load_month(m,kit.city)
    go = base/"GO"
    go.write_text("b"*64)
    with pytest.raises(PermissionError):
        builder.month("2024-05")
    go.write_text("a"*64)
    for m in ("2024-03","2024-04","2024-09","2024-10"):
        with pytest.raises(PermissionError):
            builder.month(m)
    monkeypatch.setattr(town_file,"FIT",gate.MONTHS["first"]+gate.MONTHS["judgment"])
    monkeypatch.setattr(town_file,"CALENDAR",gate.dates("first")+gate.dates("judgment"))
    town_file.write_raw(builder.RAW)
    for m in gate.MONTHS["first"]:
        builder.month(m)
    days,speed,source = judge.load_month("2024-05",kit.city)
    d = gate.dates("first")[0]
    h = judge.data.History(kit.rec,d)
    assert h.dates==CALENDAR and max(h.dates)<d
    ans = judge.evaluate(kit.city,kit.rec,days[d],speed,WINNER)
    assert len(ans["decisions"])==24 and len(ans["paths"])==6
    f = base/"first"
    f.mkdir()
    for day in gate.dates("first"):
        x = dict(date=day,code="a"*64,run="toy",source=sha(base/"extracts"/(day[:7]+".parquet")),**ans)
        save_json(f/(day+".json"),dict(**x,checksum=judge.digest(x)))
    judge.report("first","a"*64,"toy")
    builder.month("2024-09")
    assert len(judge.load_month("2024-09",kit.city)[0])==4
    (f/(d+".json")).write_text("{}")
    with pytest.raises(PermissionError):
        judge.load_month("2024-09",kit.city)
