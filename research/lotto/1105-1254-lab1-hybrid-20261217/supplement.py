from batch import *
extra=['A'+str(k) for k in [15,21,24,27,29,30,31,32,33,34,36]]+['A-Max','A-Up','A-D','A-G']
allnames=names+extra
dt2=np.dtype([('games','<u8',(15,10)),('wins','<i4',(15,2)),('choice','<i4',4),('fallback','<i4',4),('fp','<u8',2)])
def secondary(p):
    return np.fromfile(f'secondary/{p}.dat',dt2)
def one(p):
    start=time.time()
    fn=Path(f'secondary/{p}.dat');temp=Path(f'scratch/s{p}.tmp')
    assert Path(f'runs/{p}.json').exists()
    primary=load(p)
    if p!=2101:subprocess.run(['./anneal',str(p),str(fn),str(temp)],check=True,stdout=subprocess.DEVNULL)
    m=secondary(p);assert m.shape==(150,)
    x=fixed(p)[:,3:23];g=m['games'];a=m['wins']
    assert ((np.bitwise_count(g)==6)&(g<1<<45)).all()
    assert (np.diff(np.sort(g,axis=2),axis=2)>0).all()
    assert not np.any(g[:,:,:,None]==x[:,None,None,:])
    assert (np.bitwise_count(g[:,:11,:,None]&x[:,None,None,:])<3).all()
    assert np.all((a>0)&(a<8145060)) and np.all(a[:,:,0]<=1941300)
    assert (np.diff(a[:,[ *range(11),12,13,14],0],axis=0)>=0).all()
    assert (a[:,0,0]>=primary['wins'][:,1,0]).all()
    assert (a[:,11,1]>=a[:,:11,1].max(1)).all() and (a[:,11,1]>=primary['wins'][:,2,1]).all()
    opts=np.concatenate((g[:,:11],primary['games'][:,1:3]),axis=1)
    vals=np.concatenate((a[:,:11],primary['wins'][:,1:3]),axis=1)
    for j in range(4):
        assert np.array_equal(g[:,11+j],opts[np.arange(150),m['choice'][:,j]])
        assert np.array_equal(a[:,11+j],vals[np.arange(150),m['choice'][:,j]])
    with np.load(f'runs/{p}.npz') as main:
        fixedarea=main['anchor']
        assert ((a[:,:,1]>=fixedarea[:,None])&(a[:,:,1]-fixedarea[:,None]<=a[:,:,0])).all()
    gr=grade(g)
    bank=np.memmap(temp,dtype='<u8',mode='r',shape=(150,12000))
    assert temp.stat().st_size==bank.nbytes
    assert np.all(np.bitwise_count(bank)==6) and bank.max()<(1<<45)
    raw=np.zeros((150,5),'i4')
    for j in range(0,150,10):
        sl=slice(j,j+10);b=bank[sl];sort=np.sort(b,axis=-1)
        assert (np.diff(sort,axis=-1)>0).all()
        for r,pool in enumerate(sort):
            tickets=g[j+r]
            assert np.array_equal(pool[np.searchsorted(pool,tickets)],tickets)
            assert not np.isin(x[j+r],pool).any()
        count=np.bitwise_count(b&truth[sl,None])
        hit=(b&bonus[sl,None])!=0
        raw[sl]=np.stack([v.sum(-1) for v in (count==3,count==4,(count==5)&~hit,(count==5)&hit,count==6)],-1)
    del bank
    assert (raw[:,None]>=gr).all()
    with open(f'secondary/{p}.npz','xb') as file:np.savez_compressed(file,grade=gr,raw=raw)
    evidence={str(f):sha(f) for f in [fn,temp,f'secondary/{p}.npz',f'runs/{p}.dat']}
    save(f'secondary/{p}.json',dict(seed=p,files=evidence,end=time.time()))
    temp.unlink()
    print(p,round(time.time()-start,2),int(time.time()),flush=True)
if __name__=='__main__':
    paths=['extended.md','anneal.cpp','anneal','hybrid.cpp','inputs.json','supplement.py','batch.py']
    save('secondary/inputs.json',dict(start=time.time(),names=extra,files={str(k):sha(k) for k in paths}))
    for p in [*range(2101,2172),*range(3001,3011)]:
        while not Path(f'runs/{p}.json').exists() and time.time()<1797513320:time.sleep(1)
        one(p)
