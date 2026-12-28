"""Regenerate the judgment figure using the eight paired Friday totals."""
import csv
import statistics
from pathlib import Path

source = Path(__file__).resolve().parents[1]/"evidence/judgment-totals.csv"
with source.open() as f:
    rows=list(csv.DictReader(f))
stay={r["date"]:int(r["wait"]) for r in rows if r["policy"]=="stay"}
if len(stay)!=8 or not all("2024-09" <= d[:7] <= "2024-10" for d in stay):
    raise ValueError("judgment dates required")
print('<svg xmlns="http://www.w3.org/2000/svg" width="820" height="398" viewBox="0 0 820 398" role="img" aria-label="Eight September and October Fridays. The simple rule saved 51 more rider-hours for 461 more empty car-hours than GPU replanning.">')
print('<rect width="820" height="398" fill="#fafaf7"/><g font-family="Arial,sans-serif" font-size="16" fill="#1e3449">')
def label(x,y,text,other=""):
    print(f'<text x="{x}" y="{y}" {other}>{text}</text>')
label(24,30,"Rider-hours saved per evening against Stay",'font-size="21" font-weight="bold"')
label(24,54,"September–October 2024  ·  Eight Fridays  ·  7,000 starting cars")
for y in range(0,251,50):
    v=323-y*.9
    print(f'<path d="M68 {v}h704" stroke="#d9dedd"/>')
    label(54,v+5,y,'text-anchor="end"')
for x in range(0,801,200):
    label(68+x*.88,348,x,'text-anchor="middle"')
label(412,381,"Empty car-hours per evening",'text-anchor="middle"')
for k,name,dx,dy in [("stay","Stay",13,-9),("once100","One plan",14,-6),("replan100","GPU replanning",13,-10),("simple","Simple rule",-96,-13)]:
    group=[r for r in rows if r["policy"]==k]
    if len(group)!=8 or {r["date"] for r in group}!=set(stay):
        raise ValueError(k)
    x=68+.88*statistics.mean(int(r["seconds"])/3600 for r in group)
    y=323-.9*statistics.mean((stay[r["date"]]-int(r["wait"]))/3600 for r in group)
    color="#006b63" if k=="replan100" else "#a84724" if k=="simple" else "#476583"
    print(f'<circle cx="{x}" cy="{y}" r="7" fill="{color}"/>')
    label(x+dx,y+dy,name,f'fill="{color}" font-weight="bold"')
print("</g></svg>")
