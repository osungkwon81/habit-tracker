from inputs import *
from itertools import product
stages='OXW'
def defs(tag):
    ids=[];cfg=[]
    for (a,c),k,(b,d),j in product(enumerate('FBPKCR'),[9,8,7,5],enumerate('AHSTGN'),range(1,17)):
        if c=='C' and j in (3,10):continue
        if d=='S' and j==7:continue
        ids.append(f'{tag}-{c}{k}-{d}{j:02}');cfg.append((a,k,b,j))
    return ids,cfg
def files(tag,part):return 'runs/'+tag+'/'+part
def pack(tag,part):
    seq,x,y,v,g=archived(part)
    for h in stages[1:stages.index(tag)+1]:
        folder=Path('runs')/h
        width=read(folder/'준비.json')['slots']
        additional=np.empty((len(seq),150,width),typ)
        for i,p in enumerate(seq):
            f=folder/f'{p}.bin'
            assert sha(f)==read(f.with_suffix('.json'))['sha']
            a=np.fromfile(f,typ).reshape(150,width)
            b=a['g']
            assert (a['v']>=v[i,:,4:5]).all()
            assert not (b[:,:,:,None]==x[i,:,None,None,:]).any()
            for j in range(1,10):assert np.bitwise_count(b[:,:,j,None]&b[:,:,:j]).max()<=1
            additional[i]=a
        v=np.concatenate([v,additional['v']],axis=2)
        g=np.concatenate([g,additional['g']],axis=2)
    return seq,x,y,v,g
def measure(g):
    fields=np.empty((*g.shape[:3],3),'i4')
    for i in range(len(g)):
        mask=lambda k:(g[i,:,:,:,None]==g[i,:,k,None,None,:]).any(-1)
        a=mask(4);b=mask(3)
        fields[i,:,:,0]=a.sum(-1);fields[i,:,:,1]=b.sum(-1);fields[i,:,:,2]=(a&b).sum(-1)
    return fields
def select(tag,part):
    start=time.time();seq,x,fixed,v,g=pack(tag,part)
    dist=measure(g);del g
    n=len(seq);width=v.shape[2]
    if tag!='O':assert (dist[:,:,214:250,0]>=7).all()
    if tag=='W':assert (dist[:,:,250:282,0]>=7).all()
    path=files(tag,part);ids,cfg=defs(tag);m=len(ids)
    args=path+'.params';grid=path+'.grid';sel=path+'.pick'
    with open(args,'x') as f:
        for row in cfg:print(*row,file=f)
    with open(grid,'xb') as f:
        np.array([n,width],'i4').tofile(f)
        for i in range(n):
            np.concatenate([v[i],dist[i]],axis=-1).astype('i4').tofile(f)
            fixed[i].astype('i4').tofile(f)
    subprocess.run(['./policy',args,grid,sel],check=True)
    pick=np.fromfile(sel,'<u2').reshape(n,150,m)
    stats={}
    for ix in range(0,m,75):
        z=pick[:,:,ix:ix+75];coord=(np.arange(n)[:,None,None],np.arange(150)[None,:,None],z)
        a=v[coord];b=dist[coord]
        assert (a>=v[:,:,4:5]).all() and (b[:,:,:,0]>=np.array(cfg[ix:ix+75])[None,None,:,1]).all()
        rise=(np.diff(a,axis=1)>0).all(-1)
        up=rise.sum((0,1));held=(rise[:,:-1]&(a[:,2:]>a[:,:-2]).all(-1)).sum((0,1))
        stable=(np.diff(a.reshape(n,3,50,-1,2).mean((0,2)),axis=0)>0).all((0,2))
        mean=a.mean((0,1));re=b.mean((0,1));big=(np.diff(a,axis=1)>=815).all(-1).sum((0,1))
        for j,k in enumerate(ids[ix:ix+75]):
            stats[k]=dict(eligible=bool(cfg[ix+j][1]>=7),trend=bool(stable[j]),up=up[j],held=held[j],own=mean[j,0],joint=mean[j,1],original=re[j,0],big=big[j])
    files0=[args,grid,sel,'policy.cpp','policy','select_cases.py','선발규칙.md']
    top=max([k for k in ids if stats[k]['eligible']],key=lambda k:stats[k]['up'])
    save(path+'.checked.json',dict(part=part,tag=tag,hashes={f:sha(f) for f in files0},width=width,data=stats,time=time.time()))
    print(tag,part,len(ids),round(time.time()-start,2),sum(i['trend'] for i in stats.values()),top,stats[top],flush=True)
if __name__=='__main__':
    Path('runs/O').mkdir()
    for tag in stages:
        for part in ['main','extra']:
            if tag!='O':
                while not Path(files(tag,part)+'.json').exists():
                    if time.time()>1797593140:raise TimeoutError(tag)
                    time.sleep(4)
            select(tag,part)
