from pathlib import Path
import numpy as np
from math import comb
import sys
from itertools import product
src=Path('../313-1253-lab2-direct-20261215')
db=np.loadtxt(src/'draws.tsv',dtype=int)
assert np.array_equal(db[:,0],np.arange(1,1254))
seen=np.zeros((1253,45),dtype='i4')
seen[np.arange(1253)[:,None],db[:,1:7]-1]=1
assert (seen.sum(1)==6).all()
cells=[(i,j,6-i-j) for i in range(7) for j in range(7-i)]
def kernel():
    weights=np.array([comb(15,i)*comb(15,j)*comb(15,k) for i,j,k in cells])
    assert weights.sum()==comb(45,6)
    ways=np.zeros((4,28,28),dtype='i8')
    for b,ticket in enumerate(cells):
        for j,draw in enumerate(cells):
            d=[1]
            for a,z in zip(ticket,draw):
                d=np.convolve(d,[comb(a,r)*comb(15-a,z-r) for r in range(z+1)])
            assert sum(d)==weights[j] and len(d)==7
            ways[:,j,b]=np.cumsum(d[::-1])[:4][::-1]
    assert (ways.sum(axis=1)==np.array([194130,11350,235,1])[:,None]).all()
    return weights,ways/weights[None,:,None]
def ranks(t):
    earlier=seen[max(0,t-312):t][::-1]
    gap=np.where(earlier.any(0),np.minimum(30,np.argmax(earlier,axis=0)+1),0)
    trend=9*earlier[:16].sum(0)-4*earlier[16:52].sum(0)
    match=(earlier[1:]@earlier[0])
    transition=(5*match-4)@earlier[:-1]
    elapsed=np.where(earlier.any(0),np.argmax(earlier,axis=0)+1,len(earlier)+1)
    signals=np.stack((-abs(gap-7),trend,transition,elapsed))
    tie=np.random.Generator(np.random.PCG64(0x54494533000000+t)).random((4,45))
    ids=np.argsort(np.argsort(-signals+tie,axis=1),axis=1)//15
    return ids,gap
def prepare(folder):
    weights,prob=kernel()
    exposed=np.zeros((1253,4,28),dtype='i4')
    maps=np.zeros((1253,4,2),dtype='<u8')
    gap=np.zeros((1253,45),dtype='u1')
    priority=np.zeros((1253,4,2,4,28),dtype='u1')
    for t in range(52,1253):
        groups,gap[t]=ranks(t)
        for j in range(4):
            for k in range(2):maps[t,j,k]=sum(1<<int(b) for b in np.flatnonzero(groups[j]==k))
        if t>=312:
            for n,w in enumerate([52,260]):
                h=exposed[t-w:t].sum(0);assert (h.sum(-1)==w).all()
                mix=(h+52*weights/weights.sum())/(w+52)
                score=np.einsum('ij,kjb->ikb',mix,prob)
                priority[t,:,n]=np.argsort(-score.round(14),kind='stable',axis=-1)
        for j in range(4):
            real=groups[j,seen[t].astype(bool)]
            c=tuple(np.bincount(real,minlength=3))
            exposed[t,j,cells.index(c)]=1
    with Path('criteria.npz').open('xb') as f:np.savez_compressed(f,cells=cells,weights=weights,maps=maps,gap=gap,priority=priority,prob=prob)
    with (folder/'criteria.bin').open('xb') as f:
        for z in [maps,gap,priority]:z.tofile(f)
    print('profiles',priority[312:].shape,'first',priority[312,0,0,:,0],flush=True)
if __name__=='__main__':prepare(Path(sys.argv[1]))
