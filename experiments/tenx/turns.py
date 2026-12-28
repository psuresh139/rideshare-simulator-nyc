"""base.so, fast.so and memo.so in turn on real jobs. python turns.py date fleet"""
from compare import *
d,f=sys.argv[1],int(sys.argv[2]); e=run2.Evening(n,d); L={}
for k in ('base','fast','memo'):
    q=ct.CDLL(X+k+'.so'); q.replay.restype=None; b=k=='base'; q.replay.argtypes=(base if b else fast).replay.argtypes; L[k]=type(k,(),dict(replay=staticmethod((lambda *a,q=q:q.replay(*a)) if b else (lambda *a,q=q:q.replay(*a,ct.byref(NEAR))))))
J=run2.plan('add',d)[::37]+run2.plan('arrivals',d)[::25]+run2.plan('move',d)[::50]; T={k:[] for k in L}; S={}
for r in range(3):
    for k in L:
        if k=='base' and r: continue
        run2.lib=L[k]; t=time.perf_counter(); run2.replay(n,e,f,[]); m=time.perf_counter(); run2.replay(n,e,f,J[:3] if k=='base' else J); u=time.perf_counter()
        T[k].append(((u-m)-(m-t))/(3 if k=='base' else len(J))); S[k]=m-t
print(d,f,len(J),'jobs',{k:[round(x,3) for x in v] for k,v in T.items()},'setup',{k:round(v,1) for k,v in S.items()},flush=True)
