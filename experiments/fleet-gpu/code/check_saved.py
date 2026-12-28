"""Reconcile the corrected search, rebuilt diagnostic and saved short list without a GPU."""
import ast, csv, json
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parent.parent / 'out'
def read(k):
    return json.loads((root / k).read_text())

proof = read('proof.json')
rows = [ast.literal_eval(line) for line in (root/'rebuild.log').read_text().splitlines() if line.startswith("{'date':")]
rows = [r for r in rows if "round" in r]
assert rows == proof['rebuild']['rows'] and len(rows)==21
assert all(row['layouts']==row['equal_to_first_run']==4096 for row in rows)
assert proof['repeat']['different']==0 and proof['repeat']['compared']==49152
assert all(row['riders_different']==0 and row['scalar']==row['fixed']!=row['first'] for row in proof['scalar']['layouts'])
audited = list(csv.DictReader((root/'search_audit.csv').open()))
assert len(audited)==19 and all(row['scalar']==row['fixed'] for row in audited)
s = read('shortlist.json')
with np.load(root/'search_raw.npz') as raw:
    raw_data = dict(raw)
    loss, requests, dates = raw['loss'], raw['requests'], raw['dates'].tolist()
assert loss.shape == (16384,12) and dates==s['dates'] and np.isfinite(loss).all()
target = []
for file in ('first-run/search_scores.csv','search_scores.csv'):
    a = list(csv.DictReader((root/file).open()))
    assert [int(v['id']) for v in a]==list(range(len(loss)))
    x = np.array([[float(v['loss_'+d]) for d in dates] for v in a])
    changed = np.rint(x*requests)!=np.rint(loss*requests)
    print(file, 'different wait totals', changed.sum())
    for k in ['served','moved']:
        changed |= np.array([[int(v[k+'_'+d]) for d in dates] for v in a]) != raw_data[k]
    if file.startswith('first'):
        assert changed.sum()==113128 and (changed[:4096].sum(0)==0).sum()==8
    else:
        assert not changed.any()
        target = [v['target'] for v in a]
by_target = {}
for i in sorted(range(len(loss)),key=lambda j: (loss[j].mean(),j)):
    by_target.setdefault(target[i],i)
order = list(by_target.values())
rest = order[32:]
assert s['top']==order[:32] and s['control']==[rest[(2*j+1)*len(rest)//64] for j in range(32)]
print('Reconciled 21 recovered rows, 19 scalar checks, 196608 scores, 32 top maps and 32 controls')
