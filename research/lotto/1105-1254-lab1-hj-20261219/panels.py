from launch import *
from types import SimpleNamespace
from functools import lru_cache
import csv
eng=src.eng
roll,shift,rank,confirm=src.roll,src.shift,src.rank,src.confirm
take=src.take
metric=src.metric
trials=list(range(11))
reserved=list(range(11,15))
tools=['panels.py','recover.cpp','recover','scan.cpp','scan']
labels=['균등','미포함 번호쌍','적은 노출','최대 중복 억제','고정 방식까지 분리','공백 번호','3개 겹침 억제','두 방식 대칭','H 근접','J 근접','양쪽에 근접','공통 지지','두 방식 각각 3개 공유','공유 번호쌍','부분 교체','고정 20장과 공유','고정 방식 중복 억제','고정 방식 번호쌍','중간 공유','합계·연번','원본 희소 쌍','원본 희소 번호','원본 다빈도 쌍','원본 다빈도 번호','최근 증가','최근 감소','과거 다빈도 쌍','과거 희소 쌍','누적 빈도','빈도 반대','직전 1개','직전 피하기']
stored=read(prior/'검증기록.json')['files']
@lru_cache(maxsize=1)
def past():
    table=np.loadtxt(o.cov/'draws.tsv',dtype='i4')
    assert np.array_equal(table[:1254,0],np.arange(1,1255))
    mask=np.left_shift(np.uint64(1),(table[:1254,1:7]-1).astype('u8')).sum(1,dtype='u8')
    assert np.array_equal(mask[1104:1254],eng.originals()[1][:,0])
    return mask[np.arange(1104,1254)[:,None]-np.arange(1,101)[None,:]]
def parents(k):
    if k==0 or k in reserved:
        key=0 if k==0 else k-10
        f=f'cache/store{key}.npz'
        assert sha(prior/f)==stored[f]
        with np.load(prior/f) as z:info=dict(z)
    else:
        b=eng.Bank(k,True,list(range(71)))
        info=src.part(b,src.makeup(b))
        del b
    n=len(info['cards'])
    t=eng.originals()[1]
    p=SimpleNamespace(**info,shape=(n,150),n=n,length=150,win=t,k=k)
    p.h=rank(p.cards,t).max(-1)
    p.r=rank(p.ref,t).max(-1)
    p.anchorwin=(np.bitwise_count(p.fixed&t[None,:,0,None])>=3).any(2)
    with contextlib.chdir(prior):
        h,_=last.repeat(2,p);j,_=last.repeat(4,p)
    g=np.stack([p.ref[:,:,0],h,j,p.ref[:,:,4]],2)
    if k==0:
        with np.load(prior/'결과/고정게임.npz') as z:
            assert np.array_equal(z['deck'][:,:,[0,5,7,8]],g)
    return dict(base=g,fixed=p.fixed,noise=p.noise,limit=p.other)
def folder(k):
    if not k:return ws.old/'work/united'
    return (here if k<=10 else prior)/'work'/f'w{k if k<=10 else k-10}united'
def digest(k,key):
    p=folder(k)
    d=read(p/f'{key}.json')
    expected,control=(d['source'],d['exact']) if k==0 else (d['united']['pool'],d['united']['hash'])
    assert sha(p/f'{key}.bin')==control
    return expected
def recover(k,seed):
    raw=subprocess.check_output([str(here/'recover'),str(seed),str(folder(k))],cwd=o.prev)
    assert len(raw)==14400000 and hashlib.sha256(raw).hexdigest()==digest(k,seed),(k,seed)
    return np.frombuffer(raw,'u8').reshape(150,12000)
def create(k):
    proof={f:sha(f) for f in tools}
    print('start',k,stamp(),flush=True)
    data=parents(k);n=len(data['base'])
    assert n==(81 if k==0 else 71)
    dt=np.dtype([('salt','u8'),('parents','u8',(2,10)),('fixed','u8',20),('prior','u8',100),('pool','u8',12000)])
    history=past()
    out=np.empty((n,150,32,24),'u8')
    def job(i):
        x=np.empty(150,dt)
        x['salt']=data['noise'][i]^np.uint64(0x12CF77B157AEC680)
        x['parents']=data['base'][i,:,1:3]
        x['fixed']=data['fixed'][i];x['prior']=history
        seed=ws.seeds[i]
        pool=recover(k,seed)
        x['pool']=pool
        raw=subprocess.check_output([str(here/'scan')],input=x.tobytes())
        y=np.frombuffer(raw,'u8').reshape(150,32,24)
        assert np.all(np.diff(np.sort(y,axis=2),axis=2)!=0)
        for q,r,g in zip(np.sort(pool,axis=1),y,x['parents']):
            z=np.concatenate([r.ravel(),g.ravel()])
            assert np.all(q[np.searchsorted(q,z)]==z)
            assert not np.isin(r.ravel(),g.ravel()).any()
        out[i]=y
        if i%15==0:print('seed',k,seed,stamp(),flush=True)
        return str(seed),eng.fingerprint(pool)
    with ThreadPoolExecutor(max_workers=3) as workers:hashes=dict(workers.map(job,range(n)))
    dest=Path(f'cache/p{k}.npz')
    with dest.open('xb') as fp:np.savez_compressed(fp,menu=out,**data)
    save(dest.with_suffix('.json'),dict(when=time.time(),stamp=stamp(),k=k,n=n,inputs=hashes,archive=sha(dest),proof=proof,deck=eng.fingerprint(data['base'])))
    print('stored',k,stamp(),flush=True)
def panel(k,full=False):
    if full:assert Path('고정.json').is_file()
    else:assert k in trials
    p=Path(f'cache/p{k}.npz');rec=read(p.with_suffix('.json'))
    assert rec['archive']==sha(p)
    for f,h in rec['proof'].items():assert sha(f)==h
    with np.load(p) as z:
        data={f:z[f] if full else z[f][:71,:100].copy() for f in z.files}
    n,t=data['base'].shape[:2]
    b=SimpleNamespace(**data,n=n,length=t,shape=(n,t),k=k,win=eng.originals()[1][:t])
    b.ref=rank(b.base,b.win).max(-1)
    b.anchorwin=(np.bitwise_count(b.fixed&b.win[None,:,0,None])>=3).any(2)
    return b
if __name__=='__main__':
    for k in [int(v) for v in sys.argv[1:]]:
        if k in range(1,11):
            while not (ws.path(k)/'원본완료.json').exists():
                if time.time()>end:raise TimeoutError(k)
                time.sleep(4)
        create(k)
