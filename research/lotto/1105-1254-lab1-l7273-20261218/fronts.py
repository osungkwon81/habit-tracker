from menus import *
def frontierRules():
    # P/K use the L72 floor, D/T prefer the coordinatewise maximum with L73.
    specs=[];labels0=[]
    for i,k in enumerate('PKDT'):
        for r in [9,8,7,6,5]:
            for f,low in enumerate([0,1,80,815]):
                for mode in range(1,13):
                    specs.append([i,r,low,mode]);labels0.append(f'Z-{k}{r}-{f}{mode:02d}')
    return labels0,specs
def pastRules():
    ids=[];cfg=[]
    for g,level in enumerate('PD'):
        for r in [9,8,7]:
            for n in [16,50,150]:
                for b,letter in enumerate('MH'):
                    for m in range(1,9):
                        ids.append(f'Y-{level}{r}-{n}{letter}{m}')
                        cfg.append([g,r,n,b,m])
    return ids,cfg
def frontier(tag,part,method):
    start=time.time();pre=str(prefix_for(method,part));par=pre+'.params';out=pre+'.pick'
    keys,spec=frontierRules() if method=='Z' else pastRules();grid=str(prefix_for(tag,part))+'.grid'
    with open(par,'x') as f:
        for r in spec:print(*r,file=f)
    subprocess.run(['./frontier' if method=='Z' else './past',par,grid,out],check=True)
    with open(grid,'rb') as f:
        n,k=np.fromfile(f,'i4',2)
        opt=np.empty((n,150,k,5),'i4')
        for i in range(n):
            opt[i]=np.fromfile(f,'i4',150*k*5).reshape(150,k,5)
            assert len(np.fromfile(f,'i4',150))==150
    picks=np.fromfile(out,'u1').reshape(n,150,len(keys))
    z=opt[np.arange(n)[:,None,None],np.arange(150)[None,:,None],picks]
    assert (z[:,:,:,:2]>=opt[:,:,3:4,:2]).all()
    rmin=z[:,:,:,2].min((0,1));umin=z[:,:,:,3].min((0,1));p=np.array(spec)
    assert (umin>=p[:,1]).all() and (rmin[p[:,1]>=7]>=7).all()
    v=z[:,:,:,:2]
    change=np.diff(v,axis=1)
    inc=(change>0).all(-1)
    hold=inc[:,:-1]&(v[:,2:]>v[:,:-2]).all(-1)
    tri=v.reshape(n,3,50,-1,2).mean((0,2))
    trend=(np.diff(tri,axis=0)>0).all((0,2))
    avg=z.mean((0,1));counts=inc.sum((0,1));kept=hold.sum((0,1))
    stats={}
    for j,code in enumerate(keys):
        stats[code]=dict(eligible=bool(spec[j][1]>=7),trend=bool(trend[j]),up=counts[j],held=kept[j],
            joint=avg[j,1],own=avg[j,0],k=avg[j,2],u=avg[j,3])
    files=[par,out,grid,'frontier','frontier.cpp','fronts.py','보완선발.md','past.cpp','past','past.md']
    save(pre+'.json',dict(tag=tag,elapsed=time.time()-start,time=time.time(),hashes={f:sha(f) for f in files},data=stats))
    print(part,len(keys),int(trend.sum()),int(counts.max()),time.time(),flush=True)
if __name__=='__main__':
    for method in ['Z','Y']:
        Path('runs/'+method).mkdir()
        for part in ['main','extra']:frontier(sys.argv[1],part,method)
