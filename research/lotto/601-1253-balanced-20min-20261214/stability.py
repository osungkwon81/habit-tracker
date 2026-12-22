# Post-hoc stability check. No main candidate, seed, or evaluation interval is changed.
from screen import HERE,write_json
import gzip,json,numpy as np
field=np.concatenate([np.load(HERE/f'fresh{n}-field.npz')['grades'] for n in [1,2,3]])
h=(field>0).any(axis=-1)
higher=(field>0)&(field<5)
def by_period(a,b):
    hits=h[:,a:b].sum(axis=(0,1))
    good=higher[:,a:b].sum(axis=(0,1,3))
    ids=sorted(range(1,385),key=lambda i:(-int(hits[i]),-int(good[i]),i))
    return hits,ids
def period(a,b):
    past,past_order=by_period(0,a)
    follow,follow_order=by_period(a,b)
    first=past_order[0]
    app=int(follow[0])
    return dict(fromDraw=a+1001,toDraw=b+1000,nBatches=(b-a)*12,bestBefore=first,
                precedingHits=int(past[first]),precedingApp=int(past[0]),
                followLeader=int(follow[first]),followApp=app,rankAfter=follow_order.index(first)+1,
                followLeader133=int(follow[133]),rank133=follow_order.index(133)+1,followTop10Mean=float(follow[past_order[:10]].mean()),
                nHigherOf10=int(sum(follow[i]>app for i in past_order[:10])))
def details():
    rows=json.loads(gzip.decompress((HERE/'screening.json.gz').read_bytes()))
    return {i:rows[i] for i in [0,128,133,388]}
payload={'retrospective':True,'screening':details(),'forward':[period(100,200),period(200,253)]}
write_json('stability.json',payload)
print(payload)
