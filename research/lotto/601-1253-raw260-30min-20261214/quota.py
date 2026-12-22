from extcalc import *
from report import saveCsv
RATES=[5,20,35,50,65,80,90,100]
def cut(size,quota,u):
    a=(quota*160+130)//260
    b=(quota*60+130)//260
    split=max(size//10,a+b)
    assert quota<=size and a+b<=quota and split<=size
    def band(start,end,count):
        if count==0:return []
        lo=(end-start)*np.arange(count)//count
        width=(end-start)*(np.arange(count)+1)//count-lo
        return (start+lo+np.floor(u[:count]*width).astype(int)).tolist()
    return list(range(a))+band(a,split,b)+band(split,size,quota-a-b)
def quotas(rate):
    x=rate*260//100
    y=(260-x+1)//3
    return x,y,260-x-y
def create(tag):
    p,a,b,_=EXT[tag];group='h'+tag
    n=b-a+1;rows=np.tile(np.arange(a,b+1),4)
    raw=np.empty((4,n),'u2');stage=np.empty((4,n,8,5),'u2')
    proofs=[];start=time.monotonic()
    ref='train' if tag=='learn' else tag if tag=='early' else 'ref'+str(p)
    with gzip.open(HERE/(ref+'-hashes.json.gz')) as f:checks=json.load(f)
    for j,i in enumerate(range(p,p+4)):
        select=np.empty((8,n),RECS)
        for k,r in enumerate(range(a,b+1)):
            seed=seed_for(i,r);blob=(WORK/f'{i}-{r}.bin').read_bytes()
            assert [i,r,seed]==checks[j*n+k][:3] and checked(blob)==checks[j*n+k][4]
            sample=np.frombuffer(blob,POOL)[0]
            feature=sample['features'];m=feature['mask']
            groups=np.bitwise_count(m&sample['focus'])
            ids=[np.flatnonzero(groups==z) for z in (2,4,5)]
            assert sum(map(len,ids))==12000
            uniform=np.random.Generator(np.random.PCG64(seed^0x48514f54413931)).random((3,260))
            chosen=[]
            for index,rate in enumerate(RATES):
                subset=np.sort(np.concatenate([x[cut(len(x),length,u)] for x,length,u in zip(ids,quotas(rate),uniform) if length]))
                assert len(subset)==260 and np.all(np.diff(subset)>0)
                chosen.append(subset)
            feat=feature[np.array(chosen)]
            select['seed'][:,k]=seed;select['balls'][:,k]=feat['mask'];select['score'][:,k]=feat['scores'][:,:,:4]
            raw[j,k]=(np.bitwise_count(m&WIN[r-1])>=3).sum()
        stage[j]=num(results(select['balls'].transpose(1,0,2),np.arange(a,b+1)))
        row=[]
        for z in range(8):
            record=WORK/f'{group}z{z}-{i}.in'
            with record.open('xb') as out:select[z].tofile(out)
            row.append(checked(select[z].tobytes()))
        proofs.append(row)
    assert np.array_equal(raw.reshape(-1),np.load(HERE/(tag+'-pools.npz'))['raw'][:,0].sum(-1))
    save(group+'-inputs',raw=raw.reshape(-1),stage=stage.reshape(-1,8,5),rounds=rows,checks=np.asarray(proofs))
    print('quota inputs',tag,round(time.monotonic()-start,1),time.strftime('%H:%M:%S'),flush=True)
def apply(tag,threads):
    t=time.monotonic()
    p,a,b,_=EXT[tag];group='h'+tag
    inp=np.load(HERE/(group+'-inputs.npz'))
    r=inp['rounds'];n=len(r)
    metrics=np.empty((n,8,2,10),'u8')
    area=np.empty((n,8,2),'i4')
    jobs=[(group+'z'+str(z),i,a,b) for z in range(8) for i in range(p,p+4)]
    def run_one(job):
        name,i,_,_=job
        z=int(name.split('z')[1])
        assert checked((WORK/f'{name}-{i}.in').read_bytes())==inp['checks'][i-p,z]
        assert not (WORK/f'{name}-{i}.out').exists()
        return deep(job)
    with ThreadPoolExecutor(max_workers=threads) as ex:
        out=np.stack(list(ex.map(run_one,jobs))).reshape(8,n,2)
    for z in range(8):
        src=np.concatenate([np.fromfile(WORK/f'{group}z{z}-{i}.in',RECS) for i in range(p,p+4)])
        pick=out[z]['ix']
        assert np.all(pick<260) and np.all(np.diff(np.sort(pick),axis=-1)>0)
        metrics[:,z]=src['balls'][np.arange(n)[:,None,None],pick]
        area[:,z]=out[z]['area']
    assert np.array_equal(count(metrics,group+'-check'),area)
    grades=results(metrics,r)
    assert np.all(num(grades)<=inp['stage'][:,:,None])
    save(group+'-out',rounds=r,grades=grades,fair=area,games=metrics)
    print('quota scores',tag,n*8,round(time.monotonic()-t,1),time.strftime('%H:%M:%S'),flush=True)
    if tag=='learn':
        h=(grades>0).any(-1)
        leaders=[]
        for m in range(2):
            def performance(j,sel):return (-float(h[sel,j,m].mean()),-float(area[sel,j,m].mean()),j)
            tops=sorted(range(8),key=lambda j:performance(j,r<=900))[:2]
            leaders.append(min(tops,key=lambda j:performance(j,r>900)))
        with (HERE/'quota-lock.json').open('x') as f:json.dump({'chosen':leaders,'rates':[RATES[j] for j in leaders],
            'time':time.strftime('%Y-%m-%d %H:%M:%S %z'),'sources':{v:checked((HERE/v).read_bytes()) for v in ['quota.py','원본고정계획.md','hlearn-out.npz']}},f,ensure_ascii=False,indent=1)
        print('quota leaders',[RATES[j] for j in leaders],flush=True)
if __name__=='__main__':
    tags=['learn',*[f'x{p}' for p in P],'early']
    for tag in tags:
        if sys.argv[2]=='pools':create(tag)
        else:apply(tag,int(sys.argv[2]))
