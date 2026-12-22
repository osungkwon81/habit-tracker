from generate import *
import numpy as np
from math import sqrt
K=2048
APP,OLD,CTRL=K,K+1,K+2
N=K+3
def code(i):return ['현행','기존7+3','원본무작위'][i-K] if i>=K else f'D{i//64:02d}-{i//8%8}{i%8}'
rawtype=np.dtype([("r","<i4"),("p","<i4"),("seed","<u8"),("m","<u8",(12000,)),("app_a","<u2",(160,)),("app_b","<u2",(48,)),("app_c","<u2",(10,)),("src","<u2",(6000,))])
db=np.loadtxt('draws.tsv',dtype=np.uint64)
assert rawtype.itemsize==108452 and np.array_equal(db[:,0],np.arange(1,1254))
flags=1<<(db[:,1:]-np.uint64(1))
win=flags[:,:6].sum(1)
bonus=flags[:,6]
assert np.all(np.bitwise_count(win|bonus)==7)
def validate(lock):
    meta=read(lock)
    for name,h in meta['sources'].items():assert digest(name)==h
    return meta
def getblocks(p,wait=True):
    while True:
        if Path('selected.jsonl').exists():
            data=Path('selected.jsonl').read_text().splitlines()
            if len(data)>=p and data[p-1].endswith('}'):
                obj=json.loads(data[p-1]);assert obj['panel']==p
                return obj['blocks']
        if not wait or Path('selection-done.json').is_file() or time.time()>start()+1705:return None
        time.sleep(2)
def rawidx(work,block):
    tag=block['block']
    rawpath=work/f'raw-{tag}.dat';idxpath=work/f'ix-{tag}.dat'
    assert digest(rawpath)==block['raw'] and digest(idxpath)==block['ix']
    src=np.fromfile(rawpath,dtype=rawtype)
    idx=np.fromfile(idxpath,dtype='<u2').reshape(len(src),N,10)
    p,a,b=map(int,tag.split('-'))
    assert np.array_equal(src['r'],np.arange(a,b+1)) and np.all(src['p']==p)
    assert np.array_equal(src['app_c'],idx[:,APP]) and np.array_equal(idx[:,OLD,:7],idx[:,APP,:7])
    return src,idx
def grade(m,r):
    s=np.bitwise_count(m&win[r-1,None])
    return np.where(s==6,5,np.where(s==5,3+((m&bonus[r-1,None])!=0).astype('u1'),np.maximum(2,s)-2)).astype('u1')
def counts(g):
    dtype=np.uint16 if g.shape[-1]>255 else np.uint8
    return np.stack([(g==k).sum(axis=-1,dtype=dtype) for k in range(1,6)],axis=-1)
def score_panel(p,work,blocks):
    parts=[]
    for block in blocks:
        src,ix=rawidx(work,block)
        assert ix.max()<12000 and (np.diff(np.sort(ix,axis=-1).astype('i4'),axis=-1)>0).all()
        s=grade(src['m'],src['r'])
        rows=np.arange(len(s))[:,None]
        stages=[counts(s[rows,src[key]]) for key in ['app_a','app_b']]
        raw=counts(s)
        final=counts(s[rows[:,None],ix])
        assert np.all(final<=raw[:,None,:]) and np.all(final[:,APP]<=stages[-1])
        parts.append((src['r'],src['seed'],raw,*stages,final))
    g={k:np.concatenate(d) for k,d in zip(('round','seed','raw','c5','mid','final'),zip(*parts))}
    a,b=interval(p)
    assert np.array_equal(g['round'],np.arange(a,b+1))
    path=Path(f'results/score-{p:02d}.npz')
    with path.open('xb') as stream:np.savez_compressed(stream,**g)
    print(now(),p,len(g['round']),digest(path),flush=True)
def scored(p):
    with np.load(f'results/score-{p:02d}.npz') as f:return {k:f[k] for k in f.files}
def totals(pp):
    hit=np.zeros(N,int);wins=hit.copy();upper=hit.copy();top=hit.copy();n=0
    for p in pp:
        y=scored(p)['final']
        hit+=(y.sum(-1)>0).sum(0)
        upper+=y[:,:,1:].sum((0,2),dtype=int)
        wins+=y.sum((0,2),dtype=int)
        top+=y[:,:,4].sum(0,dtype=int)
        n+=len(y)
    comp=(hit-hit[APP])/sqrt(.23*.77)+(upper-upper[APP])/sqrt(.01394)
    return dict(hit=hit,games=wins,upper=upper,top=top,comp=comp/n,n=n)
def first():
    x=totals(range(1,7))
    rank=sorted(range(K),key=lambda k:(-x['comp'][k],-x['games'][k],k))
    ids=[next(i for i in rank if i//64==m) for m in range(32)]
    ids.extend([i for i in rank if i not in ids][:64])
    assert len(set(ids))==96
    freeze('short.json',dict(ids=ids),['score-lock.json',*[f'results/score-{p:02d}.npz' for p in range(1,7)]])
def fixed():
    x,y=totals(range(1,7)),totals(range(7,13))
    pool=read('short.json')['ids']
    extra=lambda i:(-x['games'][i]-y['games'][i],i)
    rank=sorted(pool,key=lambda i:(-min(x['comp'][i],y['comp'][i]),*extra(i)))
    ids=rank[:6]
    for key in ('hit','upper'):
        ids.append(min([i for i in pool if i not in ids],key=lambda i:(-min((z[key][i]-z[key][APP])/z['n'] for z in (x,y)),*extra(i))))
    assert len(set(ids))==8
    freeze('fixed.json',dict(ids=ids,codes=list(map(code,ids))),['score-lock.json','short.json',*[f'results/score-{p:02d}.npz' for p in range(7,13)]])
def special():
    x=totals(range(13,37))
    choose=lambda seq,k:min(seq,key=lambda i:(-x[k][i],-x['games'][i],i))
    picks={key:choose(range(K),key) for key in ('hit','upper')}
    both=[i for i in range(K) if x['hit'][i]>x['hit'][APP] and x['upper'][i]>x['upper'][APP]]
    if both:picks['both']=choose(both,'comp')
    jackpot=np.flatnonzero(x['top'][:K])
    if len(jackpot):picks['jackpot']=int(choose(jackpot,'comp'))
    ids=list(dict.fromkeys([APP,OLD,CTRL,*read('fixed.json')['ids'],*picks.values()]))
    freeze('candidates.json',dict(picks=picks,ids=ids,codes=list(map(code,ids))),['fixed.json',*[f'results/score-{p:02d}.npz' for p in range(13,37)]])
if __name__=='__main__':
    work=Path(sys.argv[1])
    validate('selection-lock.json')
    freeze('score-lock.json',{},['score.py','selection-lock.json','설계.md'])
    done=0
    for p in range(1,73):
        blocks=getblocks(p)
        if not blocks:break
        score_panel(p,work,blocks)
        if p==6:first()
        if p==12:fixed()
        if p==36:special()
        done=p
    save('score-done.json',dict(time=now(),last=done))
