"""The study's own run2.py with the faster engine. Same jobs, same columns, separate output folder.
From the gates folder: python experiments/tenx/run2fast.py OUTDIR WORKERS study fleet [date ...]"""
import ctypes as ct,os,sys
from pathlib import Path
X=Path(__file__).resolve().parent; sys.path[:0]=['src/manhattan_matching/gates',str(X)]
import run2,near
slow=run2.lib; memo=ct.CDLL(str(X/'memo.so')); memo.replay.restype=None; memo.replay.argtypes=slow.replay.argtypes+[ct.c_void_p]; table=None
class Lib:
    evening=slow.evening
    @staticmethod
    def replay(*a): return memo.replay(*a,ct.byref(table))
def work(task):
    global table
    if table is None: table=near.load(run2.network())
    run2.lib=Lib
    return run2_work(task)
run2_work=run2.work
if __name__=='__main__':
    out,workers,study,fleet,*dates=sys.argv[1:]; out=Path(out).expanduser(); out.mkdir(parents=True,exist_ok=True)
    assert out.resolve()!=run2.H.resolve(),'choose a folder other than the study folder'
    run2.H=out; run2.work=work; run2.campaign(study,[int(fleet)],dates or run2.evenings(),workers=int(workers))
