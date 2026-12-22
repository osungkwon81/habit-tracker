from pathlib import Path
import numpy as np, time, json, hashlib, sys, subprocess
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
OLD=Path('../1105-1254-lab1-coverage-20261217')
base=['기존','G-fit','D-V']
names=base+[f'{c}{e}' for e in range(15,37,3) for c in ['C','V']]+['M1','M2','M4','MS','MG','E-Max','E-Sum','E-Up','E-D','E-G']
assert len(names)==29
dt=np.dtype([('games','<u8',(29,10)),('wins','<i4',(29,2)),('choice','<i4',5),('fallback','<i4',3),('fp','<u8',(2,2))])
def sha(file):
    with open(file,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(path,obj):
    with open(path,'x') as f:json.dump(obj,f,ensure_ascii=False,indent=1)
def load(p):
    return np.fromfile(f'runs/{p}.dat',dt)
def data_dir(p):return OLD if p<3000 else OLD/'extra'
def fixed(p):
    return np.loadtxt(data_dir(p)/f'fixed/{p}.tsv',dtype='u8')
draws=np.loadtxt(OLD/'draws.tsv',dtype='i4')
assert np.array_equal(draws[:,0],np.arange(1,1255)) and all(len(set(r[1:]))==7 and min(r[1:])>0 and max(r[1:])<46 for r in draws)
balls=np.uint64(1)<<(draws[1104:,1:].astype('u8')-1)
truth,bonus=balls[:,:6].sum(1),balls[:,6]
def grade(g):
    x=np.bitwise_count(g&truth[:,None,None])
    b=(g&bonus[:,None,None])!=0
    return np.stack([z.sum(-1,dtype='u1') for z in (x==3,x==4,(x==5)&~b,(x==5)&b,x==6)],-1)
def verify(p,fn,temp):
    path=data_dir(p)
    old=json.loads((path/f'aggregate/{p}.json').read_text())
    for group,part in [('fixed',f'fixed/{p}.tsv'),('picked',f'chosen/{p}.bin'),('bank',f'chosen/{p}.pool'),('score',f'aggregate/{p}.npz')]:
        assert sha(path/part)==old[group]
    m=load(p);assert m.shape==(150,)
    anchor=fixed(p);assert anchor.shape==(150,45) and np.array_equal(anchor[:,0],np.arange(1105,1255)) and np.all(anchor[:,1]==p)
    x=anchor[:,3:23];g=m['games'];a=m['wins']
    assert ((np.bitwise_count(g)==6)&(g<1<<45)).all()
    assert (np.diff(np.sort(g,axis=2),axis=2)>0).all()
    assert not np.any(g[:,:,:,None]==x[:,None,None,:])
    assert np.all((a>0)&(a<8145060)) and np.all(a[:,:,0]<=1941300)
    prev=np.fromfile(path/f'area/{p}.dat','<i4').reshape(150,-1)
    assert np.array_equal(prev[:,5:7] if p<3000 else prev[:,1:3],a[:,0])
    assert np.array_equal(prev[:,83:85] if p<3000 else prev[:,7:9],a[:,2])
    ft=np.fromfile(path/f'fit/{p}.bin',dtype=[('g','<u8',10),('v','<i4',2)]).reshape(150,2)
    assert np.array_equal(ft['v'][:,0],a[:,1]) and np.array_equal(ft['g'][:,0],g[:,1])
    assert (a[:,:,1]>=prev[:,0,None]).all() and (a[:,:,1]-prev[:,0,None]<=a[:,:,0]).all()
    assert (np.diff(a[:,[1,*range(3,19),26,27,28],0],axis=0)>=0).all()
    assert (a[:,24,1]>=a[:,1:24,1].max(1)).all()
    assert (a[:,25].sum(1)>=a[:,1:24].sum(2).max(1)).all()
    assert (a[:,22,0]>=a[:,2,0]).all()
    assert (a[:,3:5,0]>=a[:,1,None,0]).all()
    for j in range(5):assert np.array_equal(g[:,24+j],g[np.arange(150),m['choice'][:,j]])
    gg=np.concatenate([x.reshape(150,2,10),g],axis=1)
    gr=grade(gg)
    with np.load(path/f'aggregate/{p}.npz') as prevg:
        assert np.array_equal(gr[:,[0,1,2,4]],prevg['grades'][:,:,[0,1,2,3,4]][:,[0,1,2,41]])
    bank=np.memmap(temp,dtype='<u8',mode='r',shape=(150,2,12000))
    assert temp.stat().st_size==bank.nbytes
    assert np.all(np.bitwise_count(bank)==6) and bank.max()<(1<<45)
    raw=np.zeros((150,2,5),'i4')
    for j in range(0,150,10):
        sl=slice(j,j+10);b=bank[sl];sort=np.sort(b,axis=-1)
        assert (np.diff(sort,axis=-1)>0).all()
        for r in range(10):
            for k in range(2):
                pool=sort[r,k]
                tickets=g[j+r,3:19] if k==0 else g[j+r,1:]
                assert np.array_equal(pool[np.searchsorted(pool,tickets)],tickets)
                assert not np.isin(x[j+r],pool).any()
        count=np.bitwise_count(b&truth[sl,None,None])
        hit=(b&bonus[sl,None,None])!=0
        raw[sl]=np.stack([v.sum(-1) for v in (count==3,count==4,(count==5)&~hit,(count==5)&hit,count==6)],-1)
    del bank
    assert (raw[:,0,None]>=gr[:,5:21]).all() and (raw[:,1,None]>=gr[:,3:]).all()
    with open(f'runs/{p}.npz','xb') as file:np.savez_compressed(file,grade=gr,raw=raw,anchor=prev[:,0])
    evidence={str(f):sha(f) for f in [fn,temp,f'runs/{p}.npz',path/f'fixed/{p}.tsv',path/f'fit/{p}.bin',path/f'chosen/{p}.bin',path/f'area/{p}.dat']}
    save(f'runs/{p}.json',dict(seed=p,files=evidence,end=time.time()))
    temp.unlink()
def run(p):
    begin=time.time()
    fn=Path(f'runs/{p}.dat');temp=Path(f'scratch/{p}.tmp')
    if p!=2101:subprocess.run(['./hybrid',str(p),str(fn),str(temp)],check=True,stdout=subprocess.DEVNULL)
    verify(p,fn,temp)
    print(p,round(time.time()-begin,2),int(time.time()),flush=True)
if __name__=='__main__':
    paths=['plan.md','cases.md','hybrid.cpp','hybrid',OLD/'common.hpp',OLD/'pool.hpp',OLD/'exact.hpp',OLD/'draws.tsv']
    save('inputs.json',dict(start=1797511904,end=1797513704,fixed=names,files={str(k):sha(k) for k in paths}))
    run(2101)
    with ThreadPoolExecutor(max_workers=2) as ex:
        for k in range(2102,2172,2):list(ex.map(run,[k,k+1]))
        for k in range(3001,3011,2):list(ex.map(run,[k,k+1]))
