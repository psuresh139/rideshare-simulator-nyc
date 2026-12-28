"""Produce a standalone SVG from the independent check."""
import json
import sys
from pathlib import Path

a = json.loads(Path(sys.argv[1]).read_text())
costs = a["by_date"]
scale = 535 / max(1.25, 1.06 * max(costs))
s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 370" width="840" height="370" role="img" aria-label="Exact cost of the GPU choice on six Fridays in 2023">',
     '<rect width="840" height="370" fill="#fafaf7"/>',
     '<g font-family="Arial, sans-serif" fill="#193247" font-size="16">']
def label(x,y,t,more=""):
    s.append(f'<text x="{x}" y="{y}" {more}>{t}</text>')
label(26,36,"Extra wait from the 18:00 choice", 'font-size="24" font-weight="bold"')
label(26,64,"Seconds per request above the best exact action on eight futures")
for j,(d,c) in enumerate(zip(["Sep 1","Sep 8","Sep 15","Sep 22","Sep 29","Oct 6","Mean"], costs+[a["cost"]])):
    y=91+34*j
    color="#155c54" if j==6 else "#507994"
    label(26,y+14,d)
    s.append(f'<rect x="110" y="{y}" width="{c*scale}" height="17" fill="{color}"/>')
    label(120+c*scale,y+14,f"{c:.3f}")
s.append(f'<path d="M{110+scale} 79v240" stroke="#b54925" stroke-width="2" stroke-dasharray="4 4"/>')
label(26,350,"The rule stops the study only if the six-date mean exceeds 1 second.",'fill="#993919"')
s.append('</g></svg>')
print("\n".join(s))
