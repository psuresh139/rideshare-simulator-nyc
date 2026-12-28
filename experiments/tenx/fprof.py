"""Cost of one extra replay, by part. python fprof.py date lib.so fleet..."""
import sys,os; os.environ['FAST']=sys.argv[2]; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from compare import *
K=20; c=(ct.c_ulonglong*16)(); run2.lib=Fast
def go(e,f,j):
    fast.counters(c); t=time.perf_counter(); run2.replay(n,e,f,j); t=time.perf_counter()-t; fast.counters(c); return np.r_[t,np.array(c[:8],float)/3.8e9,np.array(c[8:],float)]
for f in map(int,sys.argv[3:]):
    e=run2.Evening(n,sys.argv[1]); Z=run2.Z; a=go(e,f,[]); b=go(e,f,[('add',None,Z[(7*i)%61],10,1) for i in range(K)]); x=(b-a)/K
    print(f,'setup s',round(a[0],2),'replay ms',round(x[0]*1e3),dict(zip(('events','purge','newcars','newriders','match','apply','copy'),(x[1:8]*1e3).round(0).astype(int).tolist())),'pending',int(x[9]),'odd',int(x[10]),'of',int(x[11]),'edges',int(x[12]),'exact',int(x[13]),flush=True)
