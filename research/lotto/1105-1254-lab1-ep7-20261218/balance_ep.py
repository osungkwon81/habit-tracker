from decision import *
def more():
    ids=[];cfg=[]
    for (a,c),k,cap,(b,d),j in product(enumerate('MAJBP'),[9,8,7,5],range(5),enumerate('AHS'),[1,2,3,4,5,6,7,8,9,10,11,12,13,15,16]):
        if d=='S' and j==7:continue
        ids.append(f'M-{c}{k}-{cap+1}{d}{j:02}');cfg.append((10*a+cap,k,b,j))
    return ids,cfg
def load_more(part):
    fn=files('M',part)+'.checked.json';z=read(fn)
    for f,h in z['hashes'].items():assert sha(f)==h
    assert list(z['data'])==more()[0]
    n=len(groups[int(part=='extra')])
    h=np.fromfile(files('M',part)+'.pick','<u2').reshape(n,150,-1)
    return base+list(z['data']),np.concatenate([np.broadcast_to(np.arange(5,dtype='<u2'),(n,150,5)),h],axis=-1),z['data'],{fn:sha(fn)}
def run(part):
    prefix=files('M',part);args=prefix+'.params';grid=files('W',part)+'.grid';sel=prefix+'.pick'
    ids,cfg=more();m=len(ids)
    with open(args,'x') as f:
        for row in cfg:print(*row,file=f)
    while not Path(files('W',part)+'.checked.json').exists():
        if time.time()>1797593070:raise TimeoutError(part)
        time.sleep(3)
    assert read(files('W',part)+'.checked.json')['hashes'][grid]==sha(grid)
    with open(grid,'rb') as f:
        n,width=map(int,np.fromfile(f,'i4',2))
        r=np.fromfile(f,'i4').reshape(n,150*width*5+150)
    z0=r[:,:-150].reshape(n,150,width,5)
    v=z0[:,:,:,:2];dist=z0[:,:,:,2:]
    start=time.time()
    subprocess.run(['./balance',args,grid,sel],check=True)
    pick=np.fromfile(sel,'<u2').reshape(n,150,m)
    stats={}
    for ix in range(0,m,64):
        z=pick[:,:,ix:ix+64];coord=(np.arange(n)[:,None,None],np.arange(150)[None,:,None],z)
        a=v[coord];b=dist[coord]
        lim=np.array(cfg[ix:ix+64])[None,None,:,:]
        assert (a>=v[:,:,1:2]).all() and (b[:,:,:,0]>=lim[:,:,:,1]).all()
        delta=a-v[:,:,4:5]
        assert (delta.cumsum(1)>=0).all() and ((delta.min(-1)>=0)|(delta.max(-1)>0)).all()
        assert (delta.min(-1)>=-np.array([81,320,815,3300,10000000])[lim[:,:,:,0]%10]).all()
        assert ((lim[:,:,:,0]//10!=1)|(delta[:,:,:,0]>=0)).all() and ((lim[:,:,:,0]//10!=2)|(delta[:,:,:,1]>=0)).all()
        rise=(np.diff(a,axis=1)>0).all(-1)
        up=rise.sum((0,1));held=(rise[:,:-1]&(a[:,2:]>a[:,:-2]).all(-1)).sum((0,1))
        stable=(np.diff(a.reshape(n,3,50,-1,2).mean((0,2)),axis=0)>0).all((0,2))
        mean=a.mean((0,1));re=b.mean((0,1));big=(np.diff(a,axis=1)>=815).all(-1).sum((0,1))
        for j,k in enumerate(ids[ix:ix+64]):
            stats[k]=dict(eligible=bool(cfg[ix+j][1]>=7),trend=bool(stable[j]),up=up[j],held=held[j],own=mean[j,0],joint=mean[j,1],original=re[j,0],big=big[j])
    files0=[args,grid,sel,'balance.cpp','balance','balance_ep.py','누적비교.md']
    save(prefix+'.checked.json',dict(part=part,hashes={f:sha(f) for f in files0},width=width,data=stats,time=time.time()))
    print(part,len(ids),time.time()-start,time.time(),flush=True)
def decide_more():
    keys,h,rows,proof=load_more('main')
    valid=[k for k in rows if rows[k]['eligible']]
    def rank(k):return tuple(rows[k][f] for f in ('trend','up','held','joint','own'))
    pick=dict(main=max(valid,key=rank))
    for stat in ['up','held','joint','own','big']:
        pick[stat]=max(valid,key=lambda k:(rows[k][stat],rank(k)))
    pick['relaxed']=max((k for k in rows if not rows[k]['eligible']),key=rank)
    for t in 'MAJBP':pick[t]=max((k for k in valid if k[2]==t),key=rank)
    counts=dict(total=len(rows),qualified=len(valid),trend=sum(r['trend'] for r in rows.values()),trendEligible=sum(rows[k]['trend'] for k in valid),atTarget=sum(rows[k]['up']>=5347 for k in valid))
    save('결과/보조선발.json',dict(tags='W',time=time.time(),chosen=pick,counts=counts,source=proof,ref=5347))
    print(counts,pick,rows[pick['main']],time.time(),flush=True)
if __name__=='__main__':
    Path('runs/M').mkdir()
    run('main')
    decide_more()
    run('extra')
