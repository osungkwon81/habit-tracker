from makepools import *
with contextlib.chdir(wsdir):
    import engine as eng
    import contest as last
from types import SimpleNamespace
import csv
write,shift,roll,take,levels=ws.write,eng.shift,eng.roll,eng.take,eng.levels
metric=eng.metric
trials=[0,1,2,3,4]
hold=list(range(11,17))
prev=read(wsdir/'검증기록.json')['files']
floors=[0,900,2400,3600,6200,8400,12000,24000,48000,90000]
arms=last.rawnames+['S'+str(f) for f in floors]+['F57','F']
def rank(c,t):
    mm=np.bitwise_count(c&t[None,:,0,None,None])
    bonus=(c&t[None,:,1,None,None])>0
    return np.where(mm<3,0,np.where(mm==6,5,np.where(mm==5,3+bonus,mm-2))).astype('u1')
def confirm(g):
    assert g.shape[-1]==10 and np.all(np.bitwise_count(g)==6) and np.all(g<1<<45)
    for j in range(1,10):assert np.all(np.bitwise_count(g[...,j,None]&g[...,:j])<=1)
def inherited(k,b):
    tag=f'basis/{k}-{b.n}-150-{b.seed[0]}'
    file=wsdir/(tag+'.npz')
    assert sha(file)==prev[tag+'.npz']==read(wsdir/(tag+'.json'))['archive']
    assert read(wsdir/(tag+'.json'))['settings']['deck']==eng.fingerprint(b.g)
    with np.load(file) as z:return z['cards']
def makeup(b):
    main=[b.wcard,b.scard,b.fcard];extra=[]
    with contextlib.chdir(wsdir):
        for j in [3,4,5]:
            d=read(ws.path(j)/'설정.json')
            pick=read(ws.path(j)/'점검.json')['best']
            a,f=eng.getphase(j).build(b,d,[pick] if j==3 else None)
            _,p,q,g=d['rules'][pick]
            opts=np.stack([a[p],a[q]],2)
            state=rank(opts,b.win).max(3)
            h,choice=eng.router(b,state,np.array([[0,1,g]]),f)
            main.append(take(opts,choice[:,:,0]))
            for l in last.ids4 if j==4 else last.ids5 if j==5 else []:extra.append(a[l].copy())
            del a
    return np.stack(main+extra,axis=2)
def withF(cards,t):
    ids=[6,8,4,3]
    h=rank(cards[:,:,ids],t).max(-1)
    w=(h>0).astype('i4')
    score=-3*w-2*w*shift(w)+(h>=2)
    win=np.argmax(roll(score,64),axis=-1)
    x=take(cards[:,:,ids],win)
    q=np.stack([x,cards[:,:,13]],2)
    outcome,sel=eng.router(SimpleNamespace(shape=w.shape[:2]),rank(q,t).max(-1),np.array([[0,1,5]]),{})
    return np.stack([x,take(q,sel[:,:,0])],2)
def part(b,deck):
    assert np.array_equal(deck[:,:,1],b.scard)
    alts=[b.cards(b.select(0,244,0,f)) for f in floors]
    g=np.concatenate([deck,np.stack(alts,axis=2),withF(deck,b.win)],axis=2)
    confirm(g)
    raw=np.sort(b.g.reshape(-1,2440),axis=1)
    sub=g.reshape(len(raw),-1)
    for full,ticket in zip(raw,sub):
        loc=np.searchsorted(full,ticket)
        assert np.all(full[loc]==ticket)
    return dict(cards=g,ref=np.stack([b.refcards[0],g[:,:,-1],g[:,:,1],g[:,:,5],b.refcards[3]],2),fixed=b.anchor,other=b.fixed,noise=b.salt)
def cache(k):
    source={}
    if k in hold:
        i=k-10
        with contextlib.chdir(wsdir):
            a=eng.Bank(i,True)
            y=part(a,inherited(i,a));del a
            loc=[j for j in range(71) if j not in ws.probe]
            z=eng.Bank(i+10,True,loc)
            v=part(z,inherited(i+10,z));del z
        idx=np.argsort(ws.probe+loc)
        data={t:np.concatenate([y[t],v[t]])[idx] for t in y}
        source['prior']=sha(wsdir/'검증기록.json')
    elif k==0:
        with contextlib.chdir(wsdir):
            b=eng.Bank(0,True)
            data=part(b,inherited(0,b))
        with np.load(wsdir/'결과/최종선택.npz') as z:
            assert np.array_equal(z['card'][:,:,[0,8,2,7,9]],data['ref'])
        source['prior']=sha(wsdir/'결과/최종선택.npz')
    else:
        assert k in trials
        b=eng.Bank(k,True,list(range(71)))
        data=part(b,makeup(b))
        source['new']=sha(ws.path(k)/'원본완료.json')
    file=Path(f'cache/store{k}.npz')
    with file.open('xb') as out:np.savez_compressed(out,**data)
    save(file.with_suffix('.json'),dict(created=stamp(),k=k,labels=arms,hash=sha(file),creator=sha('sources.py'),source=source,shape=data['cards'].shape,ref=eng.fingerprint(data['ref'])))
    print('loaded',k,data['cards'].shape,stamp(),flush=True)
def panel(k,full=False):
    if full:assert Path('고정.json').is_file()
    else:assert k in trials
    f=Path(f'cache/store{k}.npz')
    meta=read(f.with_suffix('.json'))
    assert meta['labels']==arms and meta['hash']==sha(f) and meta['creator']==sha('sources.py')
    with np.load(f) as data:
        a={p:data[p][:,:] if full else data[p][:71,:100].copy() for p in data.files}
    n,T=a['ref'].shape[:2]
    t=eng.originals()[1][:T]
    b=SimpleNamespace(**a,n=n,length=T,shape=(n,T),win=t,k=k)
    b.anchorwin=(np.bitwise_count(b.fixed&t[None,:,0,None])>=3).any(2)
    b.h=rank(b.cards,t).max(-1)
    b.r=rank(b.ref,t).max(-1)
    return b
def check_old():
    assert read(wsdir/'part6/설정.json')['hands'][57]==[1,64,3]
    for f in ['engine.py','ws.py','bank.py','phase3.py','phase4.py','phase5.py','phase6.py','contest.py','spectrum','restore','splice','결과/최종선택.npz']:
        assert prev[f]==sha(wsdir/f)
    cache(0)
    b=panel(0)
    oldresult=read(wsdir/'결과/기본성적.json')['details']
    for j,name in enumerate(refs):
        assert eng.cells(b.r[:,:,j]).sum((0,1)).tolist()==oldresult[name]['선발100']['totals']
    print('기준 재현 확인',stamp(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='base':check_old()
    elif sys.argv[1]=='other':
        for k in hold:cache(k)
    else:
        for k in trials[1:]:
            while not (ws.path(k)/'원본완료.json').exists():
                if time.time()>end:raise TimeoutError(k)
                time.sleep(3)
            cache(k)
