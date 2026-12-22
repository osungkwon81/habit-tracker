from protocol import *
from direct import dtype as dtype_direct, evaluate as evaluate_direct,store as store_direct
import sys,subprocess
def choices():
    hits=np.zeros(K,dtype=int);games=hits.copy();jackpots=np.zeros((1254,K),bool)
    for p in range(1,49):
        data=readscore(p)
        f=data['last'][:,:K]
        jackpots[data['round']]|=f[:,:,4].astype(bool)
        if p>8:
            hits+=(f.sum(-1)>0).sum(0)
            games+=f.sum((0,2),dtype=int)
    n=jackpots.sum(0);m=jackpots[1001:].sum(0)
    key=lambda i:(-hits[i],-games[i],i)
    ids=fixed()
    chosen={'Q':min(range(1,K),key=key),'S':min(ids[2:],key=key)}
    if n[1:].max():chosen['J']=min(range(1,K),key=lambda i:(-n[i],*key(i)))
    if m[1:].max():chosen['H']=min([i for i in range(1,K) if m[i]],key=key)
    return chosen,list(dict.fromkeys(ids+list(chosen.values())))
def freeze(work):
    while not Path('results/p48.npz').is_file() or len(Path('score.log').read_text().splitlines())<48:
        if time.time()-int(Path('start.utc').read_text())>1600:raise TimeoutError('score')
        time.sleep(2)
    special,ids=choices()
    save('special-lock.json',dict(utc=utc(),special=special,ids=ids,labels=[case(i) for i in ids],
        sources={str(k):digest(k) for k in ['fixed.json','추가설계.md','special.py','supplement.cpp','direct.cpp','select.cpp','extra-freeze.sha256',work/'supplement',*[f'results/p{p:02d}.npz' for p in range(1,49)]]}))
    print('lock',utc(),special,flush=True)
    return ids
def additional(p,work,ids):
    one=np.dtype([('first','<u2',(160,)),('mid','<u2',(48,)),('last','<u2',(10,)),('area','<i4')])
    fmt=np.dtype([('fixed',one,(len(ids),)),('direct',dtype_direct)])
    lo,hi=(313,600) if p<65 else (1001,1253)
    results=[];direct=[];logs=[]
    for a in range(lo,hi+1,50):
        b=min(a+49,hi)
        block=f'{p}-{a}-{b}'
        path=work/f'raw-{block}.dat'
        while not path.is_file():
            if time.time()-int(Path('start.utc').read_text())>1730:return False
            time.sleep(2)
        file=work/f'extra-{block}.dat'
        subprocess.run([work/'supplement',path,file,str(p),str(a),str(b),*map(str,ids)],check=True)
        logs.append(dict(block=block,source=digest(path),out=digest(file),selected=utc()))
        raw=np.fromfile(path,dtype=rawtype);data=np.fromfile(file,dtype=fmt)
        assert len(raw)==len(data)==b+1-a
        sel=data['fixed'];r=raw['r'];n=len(r)
        assert np.array_equal(r,np.arange(a,b+1))
        for k in ('first','mid','last'):
            arr=sel[k]
            assert np.array_equal(arr[:,0],raw['app_'+dict(first='a',mid='b',last='c')[k]])
            assert np.all(np.diff(np.sort(arr[:,[i for i in range(len(ids)) if i!=1]].astype('i4'),axis=-1),axis=-1)>0)
        g=grades(raw['m'],r)
        y=np.arange(n)[:,None,None]
        first=metric(g[y,sel['first']]);mid=metric(g[y,sel['mid']])
        first[:,1]=0;mid[:,1]=0
        tickets=sel['last']
        f10=metric(g[y,tickets])
        masks=raw['m'][y,tickets]
        span=np.bitwise_count(np.bitwise_or.reduce(masks,axis=2))
        check=[0,*range(2,len(ids))]
        assert np.all(first[:,check]>=mid[:,check]) and np.all(mid[:,check]>=f10[:,check])
        results.append((r,raw['seed'],metric(g),first,mid,f10,tickets,sel['area'],span))
        direct.append(evaluate_direct(raw,data['direct'],sel['first'][:,[0,0,2,2,0,0]],sel['mid'][:,[0,0,2,2,0,0]],tickets[:,0],tickets[:,2]))
    save(f'results/extra-{p}.json',dict(logs=logs,lock=digest('special-lock.json')))
    fields={k:np.concatenate(v) for k,v in zip(('round','seed','raw','first','mid','last','picks','area','span'),zip(*results))}
    store_direct(p,direct)
    with Path(f'results/extra-{p}.npz').open('xb') as f:np.savez_compressed(f,**fields)
    print(utc(),p,hi+1-lo,flush=True)
    return True
if __name__=='__main__':
    work=Path(sys.argv[1])
    ids=freeze(work) if not Path('special-lock.json').exists() else obj('special-lock.json')['ids']
    for i in range(16):
        for p in (49+i,65+i):
            if not Path(f'results/extra-{p}.npz').exists():
                if not additional(p,work,ids):sys.exit(0)
