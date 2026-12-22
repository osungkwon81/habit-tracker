from pathlib import Path
import numpy as np
import json,time,hashlib
from datetime import datetime,timezone
A,B,C=32,8,10
K=A*B*C
BASE=0
CONTROL=K
N=K+1
db=np.loadtxt("draws.tsv",dtype=np.uint64)
assert np.array_equal(db[:,0],np.arange(1,1254))
draws=np.left_shift(np.uint64(1),db[:,1:]-np.uint64(1))
win=draws[:,:6].sum(1)
bonus=draws[:,6]
assert np.all(np.bitwise_count(win|bonus)==7)
rawtype=np.dtype([("r","<i4"),("p","<i4"),("seed","<u8"),("m","<u8",(12000,)),("app_a","<u2",(160,)),("app_b","<u2",(48,)),("app_c","<u2",(10,)),("src","<u2",(6000,))])
idtype=np.dtype([("a","<u2",(A,160)),("b","<u2",(A*B,48)),("c","<u2",(N,10))])
assert rawtype.itemsize==108452 and idtype.itemsize==86036
def utc():
    return datetime.now(timezone.utc).isoformat()
def digest(x):return hashlib.sha256(Path(x).read_bytes()).hexdigest()
def obj(file):return json.loads(Path(file).read_text())
def save(file,data):
    with Path(file).open('x') as stream:json.dump(data,stream,ensure_ascii=False,indent=2,default=lambda v:v.tolist())
def panel(p):return (601,900) if p<=4 else (901,1000) if p<=8 else (1001,1253)
def case(i):
    if i==K:return '무작위'
    return f'A{i//80:02d}-B{i//10%8}-C{i%10}'
def ready(p):
    a,b=panel(p)
    meta=[json.loads(line) for line in Path('stages.jsonl').read_text().splitlines() if line.endswith('}')]
    info=[e for e in meta if e['p']==p]
    if not info or info[-1]['b']!=b:return None
    assert sum(e['b']-e['a']+1 for e in info)==b-a+1 and info[0]['a']==a
    return info
def read(work,e):
    p,a,b=e['p'],e['a'],e['b']
    u=work/f'raw-{p}-{a}-{b}.dat'
    v=work/f'idx-{p}-{a}-{b}.dat'
    assert digest(u)==e['raw'] and digest(v)==e['ix']
    raw=np.fromfile(u,dtype=rawtype);idx=np.fromfile(v,dtype=idtype)
    assert len(raw)==len(idx)==b-a+1 and np.all(raw['p']==p) and np.all(raw['r']==np.arange(a,b+1))
    for key in 'abc':assert np.array_equal(raw['app_'+key],idx[key][:,0])
    return raw,idx
def metric(g):
    return np.stack([(g==k).sum(-1,dtype=np.uint16 if g.shape[-1]>255 else np.uint8) for k in range(1,6)],-1)
def grades(numbers,r):
    h=np.bitwise_count(numbers&win[r-1,None])
    return ((h>=3).astype('u1')+(h>=4)+(h>=5)+((h==5)&((numbers&bonus[r-1,None])!=0))+2*(h==6)).astype('u1')
def score(work,p,info):
    rows=[]
    for e in info:
        raw,ix=read(work,e)
        g=grades(raw['m'],raw['r'])
        assert g.max()<=5 and np.all(np.diff(np.sort(ix['c'],axis=-1).astype('i4'),axis=-1)>0)
        r=np.arange(len(raw))[:,None,None]
        rawgrade=metric(g);aa,bb,cc=[metric(g[r,ix[k]]) for k in 'abc']
        assert (aa<=rawgrade[:,None]).all() and (bb<=np.repeat(aa,B,axis=1)).all()
        assert (cc[:,:K]<=np.repeat(bb,C,axis=1)).all()
        rows.append((raw['r'],raw['seed'],rawgrade,aa,bb,cc))
    path=Path(f'results/p{p:02d}.npz')
    merged={key:np.concatenate(col) for key,col in zip(('round','seed','raw','first','mid','last'),zip(*rows))}
    assert np.array_equal(merged['round'],np.arange(panel(p)[0],panel(p)[1]+1))
    with path.open('xb') as f:np.savez_compressed(f,**merged)
    return merged
def readscore(p):
    with np.load(f'results/p{p:02d}.npz') as z:return {k:z[k] for k in z.files}
def rates(panels):
    vals=[]
    for p in panels:
        last=readscore(p)['last'].sum(-1)
        vals.append(np.stack([(last>0).mean(0),last.mean(0)/10],0))
    return np.mean(vals,axis=0)
def short(learn):
    pool=sorted(range(1,K),key=lambda i:(-learn[0,i],-learn[1,i],i))
    chosen=[next(i for i in pool if i//80==j) for j in range(A)]
    chosen+= [i for i in pool if i not in chosen][:64-len(chosen)]
    assert len(set(chosen))==64
    return chosen
def select(learn,valid,ids):
    l=learn-learn[:,0,None];v=valid-valid[:,0,None]
    order=sorted(ids,key=lambda i:(-min(l[0,i],v[0,i]),-round(l[0,i]+v[0,i],12),-round(l[1,i]+v[1,i],12),i))
    fixed=[]
    for i in order:
        if sum(i//80==j//80 for j in fixed)<2:fixed.append(i)
        if len(fixed)==8:break
    return fixed
def fixed():
    x=obj('fixed.json')
    for k,v in x['sources'].items():assert digest(k)==v
    return [BASE,CONTROL,*x['ids']]
