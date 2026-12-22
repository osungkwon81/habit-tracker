from wave import *
import itertools
def order(tag):return 'OABCDE'[:'OABCDE'.index(tag)+1]
def prefix_for(tag,part):return work/'runs'/tag/part
def stages(tag,part):
    s=state(part)
    waves=order(tag)[1:]
    sizes=[read(work/f'runs/{u}/등록.json')['cols'] for u in waves]
    n=len(s['seq']);m=len(names)+sum(sizes)
    v=np.empty((n,150,m,2),'i4')
    g=np.empty((n,150,m,10),'u8')
    v[:,:,:len(names)]=s['v'];g[:,:,:len(names)]=s['g']
    for i,p in enumerate(s['seq']):
        j=len(names)
        for u,k in zip(waves,sizes):
            path=file(u,p)
            assert sha(path)==read(path.with_suffix('.json'))['sha']
            a=items(u,p,k)
            v[i,:,j:j+k]=a['v']
            g[i,:,j:j+k]=a['g']
            j+=k
    return s,v,g
def measures(g):
    # Whole six-number games shared with L2, L72 and the L72 / L73 intersection.
    out=np.empty((*g.shape[:3],3),'i4')
    for i in range(len(g)):
        src=g[i]
        same=lambda k:(src[:,:,:,None]==src[:,k,None,None,:]).any(-1)
        x=same(3)
        out[i,:,:,0]=same(2).sum(-1)
        out[i,:,:,1]=x.sum(-1)
        out[i,:,:,2]=(x&same(4)).sum(-1)
    return out
def labels(tag):
    labels=[];cfg=[]
    for j,k in enumerate('LPD'):
        for d,m in enumerate('789XY'):
            for no in [*range(1,25),-3,-5,-10,-11,-12]:
                code=f'{tag}-{k}{m}-'+('' if no>0 else 'N')+str(abs(no)).zfill(2)
                labels.append(code);cfg.append((j,d+7,no))
    return labels,cfg
def select(tag,part):
    start=time.time()
    s,v,g=stages(tag,part);n=len(s['seq']);k=v.shape[2]
    u=measures(g)
    if k>29:
        assert (u[:,:,29:65,0]>=7).all()
        if k>=97:assert (u[:,:,65:97,0]>=7).all()
        for i in range(n):
            a=g[i,:,29:]
            assert not (a[:,:,:,None]==s['x'][i,:,None,None,:]).any()
            for j in range(1,10):
                assert (np.bitwise_count(a[:,:,j,None]&a[:,:,:j])<=1).all()
    del g
    f=str(prefix_for(tag,part))
    params=f+'.params';grid=f+'.grid';pick=f+'.pick';bound=f+'.ceiling'
    keys,cfg=labels(tag)
    with open(params,'x') as out:
        for c in cfg:print(k,*c,file=out)
    with open(grid,'xb') as out:
        np.array([n,k],'i4').tofile(out)
        for i in range(n):
            np.concatenate([v[i],u[i]],-1).tofile(out)
            s['fixed'][i].astype('i4').tofile(out)
    subprocess.run(['./selector',params,grid,pick,bound],check=True)
    h=np.fromfile(pick,'u1').reshape(n,150,len(keys))
    assert (h>=2).all() and h.max()<k
    xy=np.arange(n)[:,None,None],np.arange(150)[None,:,None]
    z=v[(*xy,h)]
    kept=u[(*xy,h)]
    assert (z>=v[:,:,2:3]).all() and (kept[:,:,:,0]>=7).all()
    if tag=='O':
        for no,x in [('O-L7-01',3),('O-L7-03',4)]:
            assert np.array_equal(z[:,:,keys.index(no)],v[:,:,x])
    safe=(z>=v[:,:,3:4]).all((0,1,3))
    for b in range(len(keys)):
        if cfg[b][0]:assert safe[b]
    d=np.diff(z,axis=1)
    rise=(d>0).all(3)
    held=rise[:,:-1]&(z[:,2:]>z[:,:-2]).all(-1)
    mean=z.mean((0,1))
    tr=z.reshape(n,3,50,-1,2).mean((0,2))
    up=np.diff(tr,axis=0)
    repeats=(up>0).all((0,2))
    results={}
    for j,key in enumerate(keys):
        results[key]=dict(eligible=bool(safe[j]),trend=bool(repeats[j]),up=int(rise[:,:,j].sum()),held=int(held[:,:,j].sum()),joint=mean[j,1],own=mean[j,0],k=kept[:,:,j,0].mean(),u=kept[:,:,j,1].mean())
    x=sorted((l for l in keys if results[l]['eligible']),key=lambda l:tuple(-results[l][k] for k in ['trend','up','held','joint','own']))
    paths=[params,grid,pick,bound,'선택기준.md','selector','selector.cpp','menus.py']
    save(f+'.json',dict(elapsed=time.time()-start,time=time.time(),hashes={p:sha(p) for p in paths},top=x[:3],data=results))
    print(tag,part,round(time.time()-start,2),sum(safe),sum(repeats),x[0],results[x[0]],flush=True)
if __name__=='__main__':
    for tag in sys.argv[1:]:
        if tag=='O':(work/'runs/O').mkdir()
        for seq,part in zip(groups,['main','extra']):
            if tag!='O':
                while not file(tag,seq[-1]).with_suffix('.json').exists():
                    if time.time()>1797591150:raise TimeoutError(tag)
                    time.sleep(4)
                for p in seq:assert file(tag,p).with_suffix('.json').exists()
            select(tag,part)
