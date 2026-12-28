"""Every sixth job of the real queue through fast.so (already matched to the original) and memo.so. python plans.py date fleet"""
import os; from compare import *
d,f=sys.argv[1],int(sys.argv[2]); e=run2.Evening(n,d); jobs=[j for s in ('add','arrivals','move') for j in run2.plan(s,d)[::6]]; M=ct.CDLL(X+'memo.so'); M.replay.restype=None; M.replay.argtypes=fast.replay.argtypes
o=[]; T=[]
for lib in (fast,M):
    class G: replay=staticmethod(lambda *a:lib.replay(*a,ct.byref(NEAR)))
    run2.lib=G; t=time.perf_counter(); o.append(run2.replay(n,e,f,jobs)); T.append(time.perf_counter()-t)
assert all(x.tobytes()==y.tobytes() for x,y in zip(*o)),'DIFFERENT'
print('plan',d,f,len(jobs),'real jobs identical; seconds each',[round(t/len(jobs),3) for t in T],flush=True)
