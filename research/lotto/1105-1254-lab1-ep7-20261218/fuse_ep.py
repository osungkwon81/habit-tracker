from decision import *
def more():
    ids=[];cfg=[]
    for (a,c),k,cap,(b,d),j in product(enumerate('DAJBP'),[9,8,7],range(5),enumerate('AHS'),[1,2,3,4,5,6,8,9,10,13]):
        if d=='S' and j==7:continue
        ids.append(f'D-{c}{k}-{cap+1}{d}{j:02}');cfg.append((10*a+cap,k,b,j))
    return ids,cfg
def load_more(part):
    fn=files('D',part)+'.checked.json';z=read(fn)
    for f,h in z['hashes'].items():assert sha(f)==h
    assert list(z['data'])==more()[0]
    n=len(groups[int(part=='extra')])
    h=np.fromfile(files('D',part)+'.pick','<u2').reshape(n,150,-1)
    return base+list(z['data']),np.concatenate([np.broadcast_to(np.arange(5,dtype='<u2'),(n,150,5)),h],axis=-1),z['data'],{fn:sha(fn)}
def run(part):
    prefix=files('D',part);args=prefix+'.params';grid=files('D',part)+'.grid';sel=prefix+'.pick'
    ids,cfg=more();m=len(ids)
    with open(args,'x') as f:
        for row in cfg:print(*row,file=f)
    path0=files('W',part)+'.grid'
    assert read(files('W',part)+'.checked.json')['hashes'][path0]==sha(path0)
    with open(path0,'rb') as f:
        n,width=map(int,np.fromfile(f,'i4',2))
        r=np.fromfile(f,'i4').reshape(n,150*width*5+150)
    z0=r[:,:-150].reshape(n,150,width,5)
    seq,x,fixed,v0,g=pack('W',part)
    assert np.array_equal(z0[:,:,:,:2],v0)
    for i in range(n):
        z0[i,:,:,4]=(g[i,:,:,:,None]==g[i,:,1,None,None,:]).any(-1).sum(-1)
    del g,v0
    with open(grid,'xb') as f:
        np.array([n,width],'i4').tofile(f)
        r.tofile(f)
    v=z0[:,:,:,:2];dist=z0[:,:,:,2:]
    start=time.time()
    subprocess.run(['./fuse',args,grid,sel],check=True)
    pick=np.fromfile(sel,'<u2').reshape(n,150,m)
    stats={}
    for ix in range(0,m,64):
        z=pick[:,:,ix:ix+64];coord=(np.arange(n)[:,None,None],np.arange(150)[None,:,None],z)
        a=v[coord];b=dist[coord]
        lim=np.array(cfg[ix:ix+64])[None,None,:,:]
        assert (a>=v[:,:,1:2]).all() and (b[:,:,:,0]>=lim[:,:,:,1]).all()
        delta=a-v[:,:,4:5]
        cash=delta.cumsum(1)-delta
        level=lim[:,:,:,0]%10;family=lim[:,:,:,0]//10
        assert (cash+delta*np.array([8,4,2,1,1])[level][...,None]>=0).all()
        assert ((level!=4)|(delta.min(-1)>=-815)).all()
        assert ((z==4)|((family!=1)&(family!=3))|(a[:,:,:,0]>=v[:,:,3:4,0])).all()
        assert ((z==4)|((family!=2)&(family!=3))|(a[:,:,:,1]>=v[:,:,3:4,1])).all()
        rise=(np.diff(a,axis=1)>0).all(-1)
        up=rise.sum((0,1));held=(rise[:,:-1]&(a[:,2:]>a[:,:-2]).all(-1)).sum((0,1))
        stable=(np.diff(a.reshape(n,3,50,-1,2).mean((0,2)),axis=0)>0).all((0,2))
        mean=a.mean((0,1));re=b.mean((0,1));big=(np.diff(a,axis=1)>=815).all(-1).sum((0,1))
        for j,k in enumerate(ids[ix:ix+64]):
            stats[k]=dict(eligible=bool(cfg[ix+j][1]>=7),trend=bool(stable[j]),up=up[j],held=held[j],own=mean[j,0],joint=mean[j,1],original=re[j,0],big=big[j])
    files0=[args,grid,sel,'fuse.cpp','fuse','fuse_ep.py','직접결합.md']
    save(prefix+'.checked.json',dict(part=part,hashes={f:sha(f) for f in files0},width=width,data=stats,time=time.time()))
    print(part,len(ids),time.time()-start,time.time(),flush=True)
def decide_more():
    keys,h,rows,proof=load_more('main')
    valid=[k for k in rows if rows[k]['eligible']]
    def rank(k):return tuple(rows[k][f] for f in ('trend','up','held','joint','own'))
    pick=dict(main=max(valid,key=rank))
    for stat in ['up','held','joint','own','big']:
        pick[stat]=max(valid,key=lambda k:(rows[k][stat],rank(k)))

    for t in 'DAJBP':pick[t]=max((k for k in valid if k[2]==t),key=rank)
    counts=dict(total=len(rows),qualified=len(valid),trend=sum(r['trend'] for r in rows.values()),trendEligible=sum(rows[k]['trend'] for k in valid),atTarget=sum(rows[k]['up']>=5347 for k in valid))
    save('결과/직결선발.json',dict(tags='W',time=time.time(),chosen=pick,counts=counts,source=proof,ref=5347))
    print(counts,pick,rows[pick['main']],time.time(),flush=True)
if __name__=='__main__':
    Path('runs/D').mkdir()
    run('main')
    decide_more()
    run('extra')
