"""Same inputs through both engines: every output byte must match. python compare.py date fleet [time]"""
import ctypes as ct,sys,time,numpy as np,os
sys.path[:0]=['src/manhattan_matching/gates']; X=os.path.dirname(os.path.abspath(__file__))+'/'
sys.path.insert(0,X)
import run2,near
base,fast=ct.CDLL(X+'base.so'),ct.CDLL(X+os.environ.get('FAST','fast.so')); n=run2.network(); NEAR=near.load(n)
for f in('evening','replay'):
    a=getattr(run2.lib,f).argtypes; getattr(base,f).argtypes=a; getattr(base,f).restype=None
    getattr(fast,f).argtypes=a+[ct.c_void_p]; getattr(fast,f).restype=None
class Fast:
    evening=staticmethod(lambda *a: fast.evening(*a,ct.byref(NEAR))); replay=staticmethod(lambda *a: fast.replay(*a,ct.byref(NEAR)))
def both(fn,k=1):
    out=[]
    for lib in (base,Fast):
        run2.lib=lib; best=9e9
        for _ in range(k):
            t=time.perf_counter(); o=fn(); best=min(best,time.perf_counter()-t)
        out.append((o,best))
    (a,s),(b,f)=out
    a,b=(a if isinstance(a,tuple) else (a,)),(b if isinstance(b,tuple) else (b,))
    assert all(x.tobytes()==y.tobytes() for x,y in zip(a,b)),'DIFFERENT'
    return s,f
if __name__=='__main__':
    d,fleet=sys.argv[1],int(sys.argv[2]); e=run2.Evening(n,d); c=e.inputs(fleet); taste=np.random.default_rng(1).random(len(c)); r=[]
    assert n.table.dtype==np.float32 and np.array_equal(n.table[:50,:50].T,n.arrive[:50,:50])
    if len(sys.argv)>3:
        s,f=both(lambda:run2.replay(n,e,fleet,[]),1); S,F=both(lambda:run2.replay(n,e,fleet,[('add',None,z,10,1) for z in (163,88,42)]),1)
        print(d,fleet,'per replay: old',round((S-s)/3,3),'new',round((F-f)/3,3),'speedup',round((S-s)/(F-f),1),'| whole call',round(S/F,1),flush=True); sys.exit()
    for b,p in ((0.,0.),(1.1,0.),(.5,0.),(0.,.5),(.5,.75)): r.append(both(lambda:run2.whole(n,e,c,b,p,1200,taste)))
    r.append(both(lambda:run2.replay(n,e,fleet,[('add',None,163,10,1),('instant',88,163,10,1),('driven',42,161,10,2),('remove',236,None,10,1),('arrivals',1,None,10,3),('instant',79,79,10,1)])))
    print(d,fleet,'identical: 5 rules, 6 replays; speedups',[round(s/f,1) for s,f in r],flush=True)
