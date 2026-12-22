from stages import shortlist
from screen import HERE,WORK,POOL,write_json,WIN,BONUS
from metrics import merge
import numpy as np
import sys
stress=sys.argv[2]=='stress'
tags=['stress1'] if stress else ['fresh1','fresh2','fresh3']
d=merge(tags)
short=np.concatenate([np.load(HERE/f'{t}-stages.npz')['shortGrades'] for t in tags])
base=d['methods'].tolist().index(128)
if stress:
    i=d['methods'].tolist().index(133)
    games=d['games'][:,:,i]
    grades=d['grades'][:,:,i]
else:
    f=np.load(HERE/'leader.npz')
    games=f['games'];grades=f['grades']
positions=np.empty_like(games,dtype='u2')
for ip,p in enumerate(d['panels']):
    for ir,r in enumerate(d['rounds']):
        raw=np.fromfile(WORK/f'{p}-{r}.bin',POOL,count=1)[0]
        sc=raw['features']['scores'].astype('f8')
        order=np.argsort(-(sc[:,0]+(-.20*sc[:,1]+.20*sc[:,2])),kind='stable')
        mask=raw['features']['mask'][shortlist(order,int(raw['seed']))].astype('u8')
        match=mask[:,None]==games[ip,ir,None,:]
        assert (match.sum(axis=0)==1).all()
        positions[ip,ir]=match.argmax(axis=0)+1
        hitCount=np.bitwise_count(mask&WIN[r-1])
        assert (hitCount>=3).sum()==short[ip,ir,3].sum()
first=positions[:,:,0]
assert np.isin(first,[1,4,12,32]).all()
assert np.all(games[first==1]==d['games'][:,:,base][first==1])
lead=(grades>0).any(axis=-1)
orig=(d['grades'][:,:,base]>0).any(axis=-1)
qualified=short[:,:,3].sum(axis=-1)>0
assert (qualified|~(lead|orig)).all()
stat=dict(starts={k:dict(n=int((first==k).sum()),hits=int(lead[first==k].sum()),b128=int(orig[first==k].sum())) for k in [1,4,12,32]},
          bandCounts=[int((positions<=160).sum()),int(((positions>160)&(positions<=220)).sum()),int((positions>220).sum())],
          b133Only=int((lead&~orig).sum()),b128Only=int((orig&~lead).sum()),both=int((orig&lead).sum()),
          shortlistAny=int(qualified.sum()),cases=int(qualified.size))
write_json('trace-'+sys.argv[2]+'.json',stat)
print(stat)
