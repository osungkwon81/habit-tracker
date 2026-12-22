from prepare import read,save,digest,N
import numpy as np
from math import comb,prod
from pathlib import Path
from collections import Counter
d=np.loadtxt('draws.tsv',dtype=int)
assert np.all(d[:,0]==np.arange(1,1256))
cells=[(u,v,6-u-v) for u in range(7) for v in range(7-u)]
sizes=[prod(comb(15,x) for x in row) for row in cells]
def before(t):
    h=d[:t-1,1:7]
    a=np.bincount(h[-16:].flatten(),minlength=46)
    b=np.bincount(h[-52:-16].flatten(),minlength=46)
    tie=np.random.Generator(np.random.PCG64(0x54494533000000+t-1)).random(90)[45:]
    order=sorted(range(1,46),key=lambda i:(4*b[i]-9*a[i],tie[i-1]))
    return [sum(1<<(i-1) for i in order[j:j+15]) for j in [0,15]]
def comp(s,m):
    return cells.index((sum((s[0]>>(int(v)-1))&1 for v in m),sum((s[1]>>(int(v)-1))&1 for v in m),6-sum(((s[0]|s[1])>>(int(v)-1))&1 for v in m)))
groups={i:before(i) for i in range(343,1256)}

from itertools import product
obs=[0]*1255
for j in range(343,1255):obs[j]=comp(groups[j],d[j-1,1:7])
rates=np.zeros((4,28,28))
for i,candidate in enumerate(cells):
    for j,draw in enumerate(cells):
        sums=[0]*7
        for k in product(*(range(min(a,b)+1) for a,b in zip(candidate,draw))):
            sums[sum(k)]+=prod(comb(a,x)*comb(15-a,b-x) for a,b,x in zip(candidate,draw,k))
        assert sum(sums)==sizes[j]
        for q in range(3,7):rates[q-3,i,j]=sum(sums[q:])/sizes[j]
assert np.allclose(rates@np.array(sizes),np.array([194130,11350,235,1])[:,None])
prior=np.array(sizes)/N
rankings=np.zeros((601,4,4,28),dtype='<i4')
with open('base/groups.tsv') as f:
    for t in range(655,1256):
        index,u,v,*expected=map(int,f.readline().split())
        assert t==index and groups[t]==[u,v]
        for wi,w in enumerate((24,52,104,312)):
            distribution=(np.bincount(obs[t-w:t],minlength=28)+prior*w)/(2*w)
            for qi,scores in enumerate(rates@distribution):
                order=np.argsort(-np.rint(scores*1e14),kind='stable')
                rankings[t-655,wi,qi,order]=np.arange(28)
        assert np.argsort(rankings[t-655,1,3]).tolist()==expected,t
path='data/priority.bin'
with open(path,'xb') as f:rankings.tofile(f)
save('base/inputs.json',{**read('base/sources.json'),'ranks.py':digest('ranks.py'),path:digest(path)})
print('F52-6A',len(rankings),'draws reproduce 28 ranks')
