from math import comb
from metrics10 import *
def joint(s):
    return sum(comb(s,t)*comb(6-s,i)*comb(6-s,j)*comb(33+s,6-t-i-j)
          for t in range(s+1) for i in range(7-s) for j in range(7-s)
          if min(t+i,t+j)>=3 and 6-t-i-j>=0)
cost=np.array([joint(k) for k in range(7)],dtype='i4')
assert cost[0]==400 and cost[-1]==194130
def pack(group):
    b=len(group)
    sel=np.empty((b,3,10),dtype='u2')
    row=np.arange(b)
    overlap=cost[np.bitwise_count(group[:,:,None]&group[:,None,:])]
    sums=overlap.sum(axis=2)
    dec=np.argsort(-sums,axis=1,kind='stable')
    asc=np.argsort(sums,axis=1,kind='stable')
    dense=np.zeros((b,260),bool)
    scarce=np.zeros_like(dense)
    dense[row[:,None],dec[:,:52]]=True
    # Equal marginal scores at both boundaries are resolved disjointly.
    lo=np.argsort(np.where(dense,10**12,sums),axis=1,kind='stable')
    scarce[row[:,None],lo[:,:52]]=True
    assert not (dense&scarce).any()
    for stage in range(3):
        score=np.zeros((b,260),dtype='i4')
        for k in range(10):
            priority=np.where((dense if k%2==0 else scarce),score,200000000) if k<2*(stage+1) else score
            win=np.argmin(priority,axis=1)
            sel[:,stage,k]=win
            score+=overlap[row,win,:]
            score[row,win]=100000000
    return sel
def evaluate(tag):
    wait_for(tag)
    t=time.time()
    d=load_chunk(tag)
    idx=np.concatenate([pack(d['group'][j:j+64]) for j in range(0,len(d['group']),64)])
    assert (np.diff(np.sort(idx,axis=-1),axis=-1)>0).all()
    g=d['group'][np.arange(len(idx))[:,None,None],idx]
    grades=results(g,d['rounds'])
    from audit10 import independently_grade
    assert np.array_equal(independently_grade(g,d['rounds']),grades)
    fair=exact(g)
    with (HERE/f'{tag}-hybrid.npz').open('xb') as f:np.savez_compressed(f,idx=idx,grades=grades,fair=fair)
    print(tag,'hybrid evaluated',len(idx),round(time.time()-t,1),flush=True)
def merge(label,tags):
    d=read_many(tags)
    parts=[np.load(HERE/f'{t}-hybrid.npz') for t in tags]
    g=np.concatenate([p['grades'] for p in parts])
    f=np.concatenate([p['fair'] for p in parts])
    h=(g>0).any(axis=2)
    winners=(d['poolGrade']>0).sum(axis=1)
    d['grades']=np.concatenate([d['grades'],g],axis=1)
    summary={}
    for i in range(3):
        idx=264+i
        summary['H'+str(i+1)]=dict(n=len(h),hits=int(h[:,i].sum()),pct=100*h[:,i].mean(),
            conditional=100*h[:,i].sum()/(winners>0).sum(),grade5to1=[int((g[:,i]==k).sum()) for k in range(5,0,-1)],
            exactPct=pct(f[:,i]),seedHits=h[:,i].reshape(-1,253).sum(axis=1).tolist(),vs=vs(d,idx),
            ranges=[int(h[(winners>=lo)&(winners<=hi),i].sum()) for lo,hi in [(1,2),(3,5),(6,10),(11,20),(21,260)]])
    writej(label+'-hybrid.json',summary)
    print(label,[(v['hits'],round(v['exactPct'],3)) for v in summary.values()],flush=True)
if __name__=='__main__':
    for arg in sys.argv[2:]:
        if ':' in arg:
            name,*tags=arg.split(':')
            merge(name,tags)
        else:evaluate(arg)
