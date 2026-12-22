import json,numpy as np,hashlib,sys,time,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from math import sqrt
prior=Path('../313-1253-lab2-orbits-20261215')
base=Path('../313-1253-lab2-direct-20261215')
start=int(Path('start.utc').read_text())
pools=['R5','R6','R9','R10'];signals=['5','6','56','456','L','G'];modes=['A','V','K2','K4','S','T']
labels=[p+'-'+s+m for p in pools for s in signals for m in modes]
def read(path):return json.loads(Path(path).read_text())
def save(path,v):
    with Path(path).open('x') as f:json.dump(v,f,indent=2,ensure_ascii=False,default=lambda x:x.tolist())
def sha(k):return hashlib.sha256(Path(k).read_bytes()).hexdigest()
def load(i):
    with np.load(f'results/p{i}.npz') as v:return {k:v[k] for k in v.files}
db=np.loadtxt(base/'draws.tsv',dtype=int)
assert np.array_equal(db[:,0],np.arange(1,1254))
balls=np.uint64(1)<<(db[:,1:]-1).astype('u8')
kind=np.dtype([('games','<u8',(10,)),('area','<i4'),('span','<i4')])
def trial(p):
    out=subprocess.run([work/'final',work,str(p)],stdout=subprocess.PIPE,check=True).stdout
    stamp=time.time()
    locked=hashlib.sha256(out).hexdigest()
    save(f'results/select-{p}.json',dict(p=p,at=stamp,digest=locked))
    v=np.frombuffer(out,dtype=kind).reshape(-1,144)
    a,b=(313,700) if p<=6 else (701,1000) if p<=12 else (1001,1253)
    assert len(v)==b-a+1
    if p in (1,13,37,73):
        with (work/f'check-{p}.bin').open('xb') as f:v['games'][0].tofile(f)
    y=v['games']
    assert (np.bitwise_count(y)==6).all() and y.max()<(1<<45)
    assert np.array_equal(v['span'],np.bitwise_count(np.bitwise_or.reduce(y,-1)))
    m=balls[a-1:b]
    n=np.bitwise_count(y&m[:,:6].sum(-1)[:,None,None])
    bonus=(y&m[:,6,None,None])!=0
    g=np.stack([x.sum(-1,dtype='u1') for x in (n==3,n==4,(n==5)&~bonus,(n==5)&bonus,n==6)],-1)
    assert (g[:,:,1:].sum(-1)<=1).all()
    rec=dict(grades=g,area=v['area'],span=v['span'])
    if p<=72:
        with np.load(prior/f'results/part-{p:02d}.npz') as old:
            assert np.array_equal(old['draws'],np.arange(a,b+1))
            z=old['counts'];v0=old['controls']
            assert np.array_equal(g[:,0],z[:,7,24]) and np.array_equal(g[:,42],z[:,8,26])
            assert np.array_equal(g[:,1],wide[p-1])
            rec['old']=v0
    path=Path(f'results/p{p}.npz')
    with path.open('xb') as f:np.savez_compressed(f,**rec)
    return p,time.time(),sha(path)
def select():
    def score(l,h):
        d=[load(i) for i in range(l,h+1)]
        a=np.concatenate([x['grades'] for x in d]);b=np.concatenate([x['old'][:,0] for x in d])
        hits=(a.sum(-1)>0).sum(0)-(b.sum(-1)>0).sum()
        high=a[:,:,1:].sum((0,2),dtype=int)-b[:,1:].sum(dtype=int)
        return (hits/sqrt(.23*.77)+high/sqrt(.01394))/len(b)
    quality=np.minimum(score(1,6),score(7,12))
    area=np.concatenate([load(i)['area'] for i in range(1,13)]).mean(0)/81450.6
    order=sorted(range(144),key=lambda j:(-quality[j],labels[j]))
    picks=[next(j for j in order if labels[j].split('-')[0]==p) for p in pools]
    picks.append(next(j for j in order if abs(area[j]-area[1])<=.01))
    picks=list(dict.fromkeys(picks))
    save('locked.json',dict(at=time.time(),ids=picks,names=[labels[i] for i in picks],scores=quality,fair=area))
def main():
    Path('results').mkdir()
    save('config.json',dict(at=time.time(),labels=labels,files={str(f):sha(f) for f in ['run.py','before.sha256','설계.md','선발.md',base/'draws.tsv',prior/'criteria.npz',*[p+'.tsv' for p in pools]]}))
    with ThreadPoolExecutor(4) as t,Path('trace.tsv').open('x') as log:
        def do(lo,hi):
            for p,stamp,h in t.map(trial,range(lo,hi+1)):print(p,stamp,h,file=log,flush=True)
            print(hi,round(time.time()-start,1),flush=True)
        do(1,12);select()
        for p in range(13,73,12):do(p,p+11)
        save('history.json',dict(at=time.time()))
        hi=72
        while time.time()<start+544:
            do(hi+1,hi+4);hi+=4
        save('done.json',dict(last=hi,at=time.time()))
if __name__=='__main__':
    work=Path(sys.argv[1])
    with np.load(prior/'results/spread.npz') as f:
        y=f['counts'][:,58]
        wide=np.split(y,np.cumsum([388]*6+[300]*6+[253]*59))
    main()
