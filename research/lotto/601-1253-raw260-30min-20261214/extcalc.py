from runext import *
import os
MAIN=[3,7,10,11,15,19,23,26,27,31]
LABELS=['M021','Z1','Q']
def namex(k,m):return identify(k)+' + '+LABELS[m]
def wait_for_file(f,seconds=1200):
    t=time.monotonic()
    while not f.exists():
        if time.monotonic()-t>seconds:raise TimeoutError(f)
        time.sleep(5)
def process(tag,which,threads,stem):
    first=time.monotonic()
    path=HERE/(tag+'-pools.npz')
    wait_for_file(path)
    p,a,b,old=EXT[tag]
    numr=b-a+1;n=numr*4
    archive=np.load(path)
    rounds=archive['rounds']
    assert np.array_equal(rounds,np.tile(np.arange(a,b+1),4))
    batchCount=len(which)
    masks=np.empty((n,batchCount,3,10),'u8')
    grades=np.empty((n,batchCount,3,10),'u1')
    area=np.zeros((n,batchCount,3),'i4')
    jobs=[(f'{tag}x{k}',i,a,b) for k in which for i in range(p,p+4)]
    assert len(set(jobs))==len(jobs) and len(jobs)>0
    for ident,i,_,_ in jobs:
        if (WORK/f'{ident}-{i}.out').exists():raise FileExistsError((ident,i))
    history=json.loads((HERE/(tag+'-proofs.json')).read_text())
    tick=time.monotonic()
    def task(job):
        ident,i,a,b=job
        k=int(ident.split('x')[-1])
        h=checked((WORK/f'{ident}-{i}.in').read_bytes())
        assert h==history[i-p][1][k],(i,k)
        return deep(job)
    outputs=[]
    with ThreadPoolExecutor(max_workers=threads) as ex:
        for j,out in enumerate(ex.map(task,jobs),1):
            outputs.append(out)
            if j%16==0 or j==len(jobs):
                print('selecting',tag,j,'of',len(jobs),'elapsed',round(time.monotonic()-tick,1),time.strftime('%H:%M:%S'),flush=True)
    q=archive['q'];qgames=archive['games'];qarea=archive['area']
    exact=np.array(outputs).reshape(batchCount,n,2)
    stage=archive['stage']
    for j,k in enumerate(which):
        detail=np.concatenate([np.fromfile(WORK/f'{tag}x{k}-{i}.in',RECS) for i in range(p,p+4)])
        v=detail['balls']
        cut=exact[j]['ix']
        assert (cut<260).all() and np.all(np.diff(np.sort(cut),axis=-1)>0)
        masks[:,j,:2]=v[np.arange(n)[:,None,None],cut]
        masks[:,j,2]=qgames[:,k]
        area[:,j,:2]=exact[j]['area']
        area[:,j,2]=qarea[:,k]
        if k%4>=2:
            assert np.array_equal(v.reshape(n,26,10)[np.arange(n),q[:,k]],masks[:,j,2])
        grades[:,j]=results(masks[:,j],rounds)
        assert (num(grades[:,j])<=stage[:,k,None]).all()
        if (k%4>=2 and k//4>=4):
            assert (area[:,j,2]==AREAK).all()
    ok=area>0
    assert (np.bitwise_count(masks[ok])==6).all()
    assert np.all(np.diff(np.sort(masks[ok]),axis=-1)>0)
    independent=count(masks[:,:,:2],tag+stem+'-confirm')
    assert np.array_equal(area[:,:,:2],independent)
    save(tag+stem,cases=which,games=masks,grades=grades,fair=area,rounds=rounds)
    print('saved',tag,stem,len(jobs)*numr,round(time.monotonic()-tick,2),time.strftime('%H:%M:%S'),flush=True)
def choose():
    with np.load(HERE/'learn-results.npz') as d:
        assert np.array_equal(d['cases'],np.arange(32))
        g=d['grades'];r=d['rounds']
        primary=(g>0).any(-1);fair=d['fair']
        train,valid=r<=900,r>900
        best=[]
        allScores=[['조합','601~900 적중률%','901~1000 적중률%','601~900 이론범위%','901~1000 이론범위%','상위3개','선발']]
        for m in range(3):
            ids=[k for k in range(32) if m!=2 or k%4>=2]
            def score(k,z):return (primary[z,k,m].mean(),fair[z,k,m].mean()/D)
            a={k:score(k,train) for k in ids};b={k:score(k,valid) for k in ids}
            top=sorted(ids,key=lambda k:(-a[k][0],-a[k][1],k))[:3]
            leader=min(top,key=lambda k:(-b[k][0],-b[k][1],k))
            best.append(leader)
            for k in ids:allScores.append([namex(k,m),100*a[k][0],100*b[k][0],100*a[k][1],100*b[k][1],int(k in top),int(k==leader)])
    with (HERE/'추가선발.csv').open('x',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(allScores)
    freezeData={'best':best,'compare':sorted(set(MAIN+best)),'time':time.strftime('%Y-%m-%d %H:%M:%S %z'),
        'sources':{f:checked((HERE/f).read_bytes()) for f in ['추가계획.md','runext.py','extcalc.py','extbuild.py','extended.cpp','learn-results.npz','learn-pools.npz','추가선발.csv']}}
    with (HERE/'extended-lock.json').open('x') as f:json.dump(freezeData,f,indent=1,ensure_ascii=False)
    print('locked',freezeData['compare'],[namex(k,m) for m,k in enumerate(best)],flush=True)
def comparisons(mode):
    if mode=='all':return list(range(32))
    record=json.loads((HERE/'extended-lock.json').read_text())
    for f,digest in record['sources'].items():assert checked((HERE/f).read_bytes())==digest
    main=record['compare']
    if mode=='extra':return sorted(set(range(32))-set(main))
    assert mode=='main'
    return main
if __name__=='__main__':
    mode=sys.argv[2]
    which=comparisons(mode)
    for tag in sys.argv[4:]:
        process(tag,which,int(sys.argv[3]),'-results' if mode!='extra' else '-extra')
        if tag=='learn':choose()
