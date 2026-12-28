"""Time variants in turn, best of 3, checking that replays match. python bench.py date fleet base.so a.so b.so"""
import sys,os; from compare import *
d,fleet=sys.argv[1],int(sys.argv[2]); e=run2.Evening(n,d); J=[('add',None,z,10,1) for z in (163,88)]; best={}; first=None
for rep in range(3):
    for name in sys.argv[3:]:
        L=ct.CDLL(X+name); a=getattr(base,'replay').argtypes; b=name=='base.so'; L.replay.restype=None; L.replay.argtypes=a if b else a+[ct.c_void_p]
        if b and rep: continue
        class G: replay=staticmethod((lambda *q:L.replay(*q)) if b else (lambda *q:L.replay(*q,ct.byref(NEAR))))
        run2.lib=G; t=time.perf_counter(); run2.replay(n,e,fleet,[]); m=time.perf_counter(); o=run2.replay(n,e,fleet,J); u=time.perf_counter()
        first=first or o; assert all(x.tobytes()==y.tobytes() for x,y in zip(o,first)),name
        best[name]=min(best.get(name,9e9),((u-m)-(m-t))/2)
print(d,fleet,{k:round(v,3) for k,v in best.items()},'speedup',{k:round(best['base.so']/v,1) for k,v in best.items()},flush=True)
