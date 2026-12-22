from decide import *
def truecheck(cards,truth):
    h=np.zeros(cards.shape[:2],'u1')
    levels_out=np.zeros((*cards.shape[:2],5),dtype='u1')
    for i,s in enumerate(cards.tolist()):
        for j,g in enumerate(s):
            x,y=map(int,truth[j]);assert len(set(g))==10
            for a in g:
                hit=(a&x).bit_count()
                if hit<3:continue
                q=5 if hit==6 else 3+int(bool(a&y)) if hit==5 else hit-2
                levels_out[i,j,q-1]+=1
                h[i,j]=max(q,h[i,j])
    return h,levels_out
def exact(s,cards,workers=4):
    n,t,k=cards.shape[:3]
    dt=np.dtype([('k','i4'),('v','i4'),('base','u8',(20,)),('chosen','u8',(k,10))])
    def task(i):
        x=np.empty(t,dtype=dt)
        x['k']=k;x['v']=s.fixed[i];x['base']=s.anchor[i];x['chosen']=cards[i]
        y=subprocess.check_output(['./check'],input=x.tobytes())
        if i%10==0:print('exact',s.regime,i,int(time.time()),flush=True)
        return np.frombuffer(y,'i4').reshape(t,k,2)
    with ThreadPoolExecutor(max_workers=workers) as pool:sc=np.stack(list(pool.map(task,range(n))))
    return sc
def leaveout(h,ref):
    def counts(x):
        good=x>0;adj=good[:,:-1]&good[:,1:]
        return np.array([adj.sum(),(x>=2).sum(),(adj&(x[:,1:]>x[:,:-1])).sum(),good.sum()],dtype='i4')
    baseline=counts(h)-counts(ref)
    worst=baseline.copy()
    for t in range(h.shape[1]):
        u=h.copy();v=ref.copy()
        u[:,t]=0;v[:,t]=0;worst=np.minimum(worst,counts(u)-counts(v))
    return baseline,worst
def check_replay(stage,fresh,run=True):
    d=path(stage);s=read(d/'점검.json');mod=getphase(stage)
    info=read(d/'설정.json')
    b=Bank(stage if fresh else 0)
    j=s['best']
    name='재생성' if fresh else '기본'
    q=trained(stage,name)
    card,h0=replay(b,mod,info,[j])
    actual=h0[:,:,0];hand=card[:,:,0]
    assert fingerprint(actual)==q['h'][j].tobytes().hex()
    h,ranks=truecheck(hand,b.win)
    assert np.array_equal(actual,h)
    for t in range(3):
        D,L=leaveout(actual,b.ref[:,:,t])
        assert np.array_equal(q['delta'][j,t],D) and np.array_equal(q['loo'][j,t],L)
    before=stamp()
    f=np.zeros(b.shape,dtype=bool)
    for v in range(10):
        # Verify that each actual game is available in the 244 sets inserted in the 12,000.
        f[:]=False
        for sub in range(0,244,32):
            idx=~f
            if not idx.any():break
            f[idx]=(b.g[:,:,sub:sub+32][idx]==hand[:,:,v][idx,None,None]).any((1,2))
        assert f.all()
    assert (ranks[:,:,1:].sum(2)<=1).all()
    if run:
        compare=np.stack([hand,b.wcard,b.scard],axis=2)
        v=exact(b,compare,4)
        assert np.array_equal(v[:,:,1],b.area(b.wid)) and np.array_equal(v[:,:,2],b.area(b.sa))
        data=dict(when=time.time(),start=before,phase=stage,kind=name,source=sha('proof.py'),checker=sha('check'),hash=sha(d/'점검.json'),replay=fingerprint(hand),n=b.n,mean=v.mean((0,1))*100/N,ranks=ranks.sum((0,1)),cert=fingerprint(v))
        save(d/(name+'검산.json'),data)
        print('confirmed',stage,name,data['mean'],stamp(),flush=True)
    return h
if __name__=='__main__':
    stage=int(sys.argv[1])
    for new in [False,True]:check_replay(stage,new)
