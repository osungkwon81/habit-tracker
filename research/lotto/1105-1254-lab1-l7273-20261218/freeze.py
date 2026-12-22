import os, sys, json, time, hashlib, contextlib
from pathlib import Path
import numpy as np
work=Path(__file__).resolve().parent
prefix=work.parent/'1105-1254-lab1-lb-20261217'
sys.path.insert(0,str(prefix))
import design as lb
from prepare import cov,orig,sha,save,read,write,groups
sf=lb.old
codes=['기존','R32','L2','L72','L73']
names=codes+[k for k in lb.pool if k not in codes]
N=8145060
def mkpath(part):return work/'state'/(part+'.npz')
def state(part):
    assert sha(mkpath(part))==read(work/'state'/(part+'.json'))['sha']
    with np.load(mkpath(part)) as f:return dict(f)
def run(part,seq):
    with contextlib.chdir(prefix):
        checks=read('inputs.json')['hashes']
        checks.update(read('results.json')['hashes'])
        for f,h in checks.items(): assert sha(f)==h,f
        p,x,v,g,same=lb.inputs(part)
        assert seq==p
        info=read(part+'.json')
        assert sha(part+'.npz')==info['hash']
        with np.load(part+'.npz') as f:
            pick=f['pick'];count=f['area']
        assert info['names']==lb.names
    n=len(seq)
    ii=np.arange(n)[:,None]
    jj=np.arange(150)[None,:]
    q=np.empty((n,150,len(names)),np.int32)
    for j,k in enumerate(names):
        if k in ('L72','L73'):
            old=info['names'].index(k)
            b=q[:,:,j]=pick[:,:,old]
            assert np.array_equal(v[ii,jj,b],count[:,:,old])
            for t in range(150):
                a=v[:,t,:,0];u=v[:,t,:,1];h=same[:,t]
                ok=(a>=a[:,3:4])&(u>=u[:,3:4])&(h>=7)
                if t:
                    r=v[ii[:,0],t-1,b[:,t-1]]
                    d=np.minimum(a-r[:,0,None],u-r[:,1,None])
                    stage=(d>0).astype(int)+(d>=0).astype(int)
                else:stage=np.zeros_like(a)
                w=stage*12+(h if k=='L72' else 0)
                best=np.where(ok, w*10**14+u*10**7+a,-1).argmax(axis=1)
                assert np.array_equal(b[:,t],best)
        else:q[:,:,j]=lb.pool.index(k)
    val=v[ii[:,:,None],jj[:,:,None],q].astype('i4')
    gg=g[ii[:,:,None],jj[:,:,None],q]
    assert (val[:,:,3:5]>=val[:,:,2:3]).all()
    anchor=[]
    hashes={}
    for i,k in enumerate(p):
        frozen=(cov if k<3000 else cov/'extra')/f'fixed/{k}.tsv'
        fixed=np.loadtxt(frozen,dtype='u8',usecols=range(33))
        assert np.array_equal(fixed[:,0],np.arange(1105,1255))
        assert (fixed[:,1]==k).all()
        assert np.array_equal(fixed[:,2],(0x4449524543543235+k*0x1D2BA63)^(fixed[:,0]*1000003))
        assert np.array_equal(fixed[:,3:23],x[i]) and np.array_equal(fixed[:,23:33],gg[i,:,0])
        for suffix,field in [('in','source'),('dat','output')]:
            path=sf/f'runs/{k}.{suffix}'
            assert sha(path)==read(sf/f'runs/{k}.json')[field]
            hashes[str(path)]=sha(path)
        with np.load(orig/f'runs/{k}.npz') as f:
            anchor.append(f['anchor'].astype(np.int32))
        for path in [frozen,sf/f'runs/{k}.alt',prefix/f'runs/{k}.bin',orig/f'runs/{k}.npz']:
            hashes[str(path)]=sha(path)
        with (work/f'state/{k}.ref').open('xb') as f:
            rec=np.empty(150,np.dtype([('g','<u8',(3,10)),('v','<i4',(3,2))]))
            rec['g']=gg[i,:,2:5];rec['v']=val[i,:,2:5]
            rec.tofile(f)
        hashes[f'state/{k}.ref']=sha(f'state/{k}.ref')
    fixed=np.stack(anchor)
    assert fixed.shape==(n,150)
    allg=np.concatenate((np.broadcast_to(x[:,:,None],(*gg.shape[:3],20)),gg),axis=3)
    assert (np.bitwise_count(allg)==6).all() and (allg<1<<45).all()
    assert (np.diff(np.sort(allg,axis=-1).astype('i8'),axis=-1)>0).all()
    with mkpath(part).open('xb') as f:
        np.savez_compressed(f,x=x,v=val,g=gg,fixed=fixed,seq=p)
    save(work/f'state/{part}.json',dict(names=names,checks=checks,hashes=hashes,sha=sha(mkpath(part)),time=time.time()))
    print(part,n,len(names),fixed.mean()*100/N,val[:,:,:5].mean((0,1))*100/N,flush=True)
if __name__=='__main__':
    Path('state').mkdir();Path('결과').mkdir();Path('runs').mkdir()
    save('실험등록.json',dict(start=1797587825,stop=1797591425,groups=groups,target=[1105,1254],inputs={str(f):sha(f) for f in ['실험계획.md','freeze.py',cov/'draws.tsv',cov/'Freeze.kt',prefix/'design.py',prefix/'선발.md',prefix/'main.json',prefix/'extra.json']}))
    for part,seq in zip(['main','extra'],groups):run(part,seq)
