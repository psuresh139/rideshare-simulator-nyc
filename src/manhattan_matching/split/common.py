from pathlib import Path
import csv, json, shutil
import numpy as np
D=Path.home()/'uber-data/split-v1'
R=Path('reports/split')
cfg=json.loads(Path(__file__).with_name('freeze.json').read_text())
seed=cfg['seed']
zones={int(x['zone_id']):x for x in csv.DictReader(open('docs/geography/zones-v1.csv')) if x['eligible']=='True'}
areas=sorted(set(x['reporting_group'] for x in zones.values()))
group=np.full(266,-1,int)
for z in zones: group[z]=areas.index(zones[z]['reporting_group'])
dev=[i for i in range(8,32) if i%7 in (1,2,3)]
confirm=[i for i in range(36,60) if i%7 in (1,2,3)]
assert len(dev)==len(confirm)==12
def guard():
    assert shutil.disk_usage(D).free>5*2**30 and sum(p.stat().st_size for p in D.rglob('*') if p.is_file())<10**9
def trips(days,columns=None):
    import pyarrow.parquet as pq
    return pq.read_table(D/'trips.parquet',filters=[('dayid','in',days)],columns=columns,use_threads=False).to_pandas().sort_values(['dayid','t','id'],ignore_index=True)
def save(name,obj):
    (R/name).write_text(json.dumps(obj,indent=2,default=lambda x:x.item(),allow_nan=False))
