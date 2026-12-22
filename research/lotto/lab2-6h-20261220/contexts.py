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
obs=[0]*1255
for t in range(343,1255):obs[t]=comp(groups[t],d[t-1,1:7])
with open('base/groups.tsv','x') as f:
    for t in range(655,1256):
        h=Counter(obs[t-52:t])
        ranks=sorted(range(28),key=lambda i:-round(((h[i]+52.0*sizes[i]/8145060)/104)*(1.0/sizes[i])*1e14))
        print(t,*groups[t],*ranks,file=f)
print(len(groups))
