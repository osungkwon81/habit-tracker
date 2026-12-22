from source import HERE,WORK,PREV,ORIG
from build import BLEND
from collect import results,WIN,DRAWS,seed_for,shortlist,RECS
from screen import POOL
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import time,sys,hashlib,subprocess,gzip,json
P=[2,74,78,82,86,90]
OUTPUT=np.dtype([('ix','<u2',10),('area','<i4'),('pad','<u2',4)])
def save(name,**d):
    with (HERE/(name+'.npz')).open('xb') as f:np.savez_compressed(f,**d)
def checked(x):
    return hashlib.sha256(x).hexdigest()
def count(games,tag):
    f=WORK/(tag+'.masks')
    g=WORK/(tag+'.areas')
    games.astype('<u8').tofile(f)
    subprocess.run([WORK/'count',f,g,'7841','16'],check=True)
    return np.fromfile(g,'<i4').reshape(games.shape[:-1])
def ready(p,a=1001,b=1253):
    return all((WORK/f'{i}-{r}.bin').exists() for i in range(p,p+4) for r in range(a,b+1))
def wait(p,a=1001,b=1253):
    t=time.monotonic()
    while not ready(p,a,b):
        if time.monotonic()-t>650:raise TimeoutError(p)
        time.sleep(3)
def deep(args):
    name,pp,lo,hi=args
    prefix=WORK/f'{name}-{pp}'
    subprocess.run([WORK/'deep',WORK/'draws.tsv',str(prefix)+'.in',str(prefix)+'.out',str(lo),str(hi)],check=True)
    return np.fromfile(str(prefix)+'.out',OUTPUT).reshape(hi-lo+1,2)
def verify(p,tag,a,b):
    histories=[f'{i}:{",".join(map(str,row[1:7]))}:{row[7]}' for i,row in enumerate(DRAWS,1)]
    ref={r:checked('|'.join(reversed(histories[:r-1])).encode()) for r in range(a,b+1)}
    frozen=[]
    for i in range(p,p+4):
        for r in range(a,b+1):
            payload=(WORK/f'{i}-{r}.bin').read_bytes()
            row=np.frombuffer(payload,POOL)[0]
            assert row['seed']==seed_for(i,r) and ref[r]==row['hash'].decode()
            frozen.append((i,r,int(row['seed']),ref[r],checked(payload)))
    with gzip.open(HERE/f'{tag}-hashes.json.gz','xt') as f:json.dump(frozen,f)
    return frozen
def base(p):
    wait(p)
    start=time.monotonic()
    tag=f'ref{p}'
    checks=verify(p,tag,1001,1253)
    if p==2:
        with gzip.open(PREV/'p2-hashes.json.gz') as f:prior=json.load(f)
        assert [list(x) for x in checks]==[x[:5] for x in prior]
    batches=len(checks)
    raw=np.empty((batches,12000),dtype='u8')
    app=np.empty((batches,10),dtype='u8')
    auto=np.empty_like(app)
    pool=np.empty(batches,RECS)
    order=np.arange(12000)
    for j,(i,r,s,_,_) in enumerate(checks):
        f=WORK/f'{i}-{r}.bin'
        row=np.fromfile(f,POOL)[0]
        feature=row['features']
        raw[j]=feature['mask']
        app[j]=row['app'][:10]
        auto[j]=row['auto']
        ix=shortlist(order,s)
        group=feature[ix]
        pool[j]=(s,group['mask'],group['scores'][:,:4])
    rounds=np.tile(np.arange(1001,1254),4)
    if p==2:
        old=np.load(PREV/'p2-pool.npz')
        for k,v in [('app',app),('auto',auto),('group',pool['balls'])]:assert np.array_equal(v,old[k])
    for i,v in enumerate(np.split(pool,4)):v.tofile(WORK/f'{tag}-{p+i}.in')
    with ThreadPoolExecutor(max_workers=2) as ex:
        rec=np.concatenate(list(ex.map(deep,[(tag,i,1001,1253) for i in range(p,p+4)])))
    ix=rec['ix']
    assert (ix<260).all() and (np.diff(np.sort(ix.astype(int)),axis=-1)>0).all()
    if p==2:
        assert np.array_equal(ix[:,0],np.load(BLEND/'p2-blend.npz')['picks'][:,21])
        prev=np.load(BLEND/'p2-deep.npz')
        assert np.array_equal(ix[:,1],prev['picks'][:,0])
        assert np.array_equal(rec['area'][:,1],prev['cover'][:,0])
    games=np.concatenate([app[:,None],pool['balls'][np.arange(batches)[:,None,None],ix],auto[:,None]],axis=1)
    fair=count(games,tag)
    assert np.array_equal(fair[:,1:3],rec['area'])
    save(tag,rounds=rounds,seed=pool['seed'],games=games,ix=ix,fair=fair,grades=results(games,rounds),
         raw=(results(raw,rounds)>0).sum(1),stage=(results(np.stack([raw[:,:260],pool['balls']],1),rounds)>0).sum(2))
    print(tag,'verified',len(rounds),'elapsed',round(time.monotonic()-start,2),time.strftime('%H:%M:%S'),flush=True)
if __name__=='__main__':
    for p in sys.argv[2:]:base(int(p))
