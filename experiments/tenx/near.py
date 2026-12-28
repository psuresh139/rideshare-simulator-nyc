"""Renumber street corners into 64-corner neighbourhoods and store the travel table in that order."""
import ctypes as ct,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent
class Near(ct.Structure): _fields_=[(k,ct.c_void_p) for k in ('arrive','leave','arrive_low','leave_low','id')]+[('blocks',ct.c_int)]
def build(n):
    def split(i):
        if len(i)<=64: return [i]
        x=n.xy[i]; k=np.ptp(x,axis=0).argmax(); i=i[np.argsort(x[:,k],kind='stable')]; h=(len(i)//64+1)//2*64
        return split(i[:h])+split(i[h:])
    old=np.concatenate(split(np.arange(len(n.xy)))); new=np.empty(len(old),np.int32); new[old]=np.arange(len(old))
    leave=np.ascontiguousarray(np.asarray(n.table)[old][:,old]); at=np.arange(0,len(old),64)
    np.savez(H/'near.npz',id=new,arrive_low=np.ascontiguousarray(np.minimum.reduceat(leave.T,at,axis=1)),leave_low=np.ascontiguousarray(np.minimum.reduceat(leave,at,axis=1)))
    np.save(H/'near_leave.npy',leave); np.save(H/'near_arrive.npy',np.ascontiguousarray(leave.T))
def load(n):
    if not (H/'near_arrive.npy').exists(): build(n)
    z=dict(np.load(H/'near.npz')); a={k:np.load(H/f'near_{k}.npy',mmap_mode='r') for k in ('arrive','leave')}|z
    assert all(a[k].flags.c_contiguous and a[k].dtype==(np.int32 if k=='id' else np.float32) for k in a)
    s=Near(*(a[k].ctypes.data for k in ('arrive','leave','arrive_low','leave_low','id')),a['arrive_low'].shape[1]); s.keep=a; return s
