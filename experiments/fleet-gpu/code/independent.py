"""From daily quarter-hour totals only. Run after verdict.py with the result directory."""
from collections import defaultdict
from datetime import date
from pathlib import Path
import json, sys
import numpy as np

root = Path(sys.argv[1])
read = lambda name: json.loads((root / name).read_text())
dates = read('calendar.json')['judge']
assert len(set(dates)) == len(dates) == 27
ref = read('verdict.json')
baseline = read('frozen.json')['h3_baseline']
weeks = defaultdict(list)
daily = []
for i, day in enumerate(dates):
    weeks[date.fromisoformat(day).isocalendar()[:2]].append(i)
    with np.load(root / f'judge-{day}-7000.npz') as src:
        cells = defaultdict(dict)
        for d, size, arm, mode, kind, quarter, n, seconds, served in json.loads(str(src['sums'])):
            assert d == day and size == 7000
            if kind == 'quarter':
                cells[arm, mode][quarter] = (n, seconds, served)
        assert len(cells) == 7
        def metrics(arm, mode):
            a = cells[arm, 'none' if arm == 'stay' else mode]
            x = np.array([a[k] for k in range(8)])
            n, total, got = x.sum(axis=0)
            return np.array([total / n, -100 * got / n, x[4:, 1].sum() / x[4:, 0].sum()])
        v = {}
        for mode in ('instant','driven'):
            for arm in ('stay','demand','greedy'):
                v[mode,arm] = metrics(arm,mode) - metrics('winner',mode)
        daily.append(v)
groups = list(weeks.values())
ids = np.random.default_rng(271224).choice(len(groups), (20000,len(groups)))
den = np.array(list(map(len, groups)))[ids].sum(1)
errors = []
passes = {'H2':True,'H4':True}
for mode,arm in daily[0]:
    x = np.stack([v[mode,arm] for v in daily])
    sums = np.stack([x[g].sum(0) for g in groups])
    low = np.quantile(sums[ids].sum(1)/den[:,None], .05, axis=0)
    avg = x.mean(0)
    h = 'H2' if mode == 'instant' else 'H4'
    passes[h] &= bool(low[0]>0 and low[1]>-.10 and (h=='H4' or avg[0]>=2))
    r = ref[h]['contrasts'][arm]
    errors.extend(abs(np.array([r['gain'],r['service'],r['lower'],r['service_lower']])-np.r_[avg[:2],low[:2]]))
    if h == 'H2' and arm == baseline:
        r = ref['H3']['contrast']
        assert r['against'] == arm
        passes['H3'] = bool(low[2]>0)
        errors.extend([abs(r['gain']-avg[2]),abs(r['lower']-low[2])])
    print(mode,arm,'mean',avg,'lower',low,'worst',dates[x[:,0].argmin()],x[:,0].min())
assert max(errors)<1e-10 and all(ref[h]['passed']==p for h,p in passes.items())
print('Verified',len(errors),'estimates and bounds',passes,'max difference',max(errors))
