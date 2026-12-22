from upper import *
from labels import ucode
def ranges(last):
    return [g for g in [list(range(13,min(last,36)+1)),list(range(37,min(last,60)+1)),list(range(61,last+1))] if g]
def choose_by_past(panels):
    fixed=read('signal-lock.json')['selected']
    # The row scored at round t is excluded from its own window.
    whole=np.concatenate([exposure(range(1,7)),exposure(range(7,13)),exposure(panels)])
    assert whole.shape==(941,2,32)
    z=np.concatenate((np.zeros_like(whole[:1]),whole.cumsum(axis=0)))
    target=np.arange(1001,1254)-313
    signals={f'고정-{rank}등':np.full(253,i,dtype='i4') for rank,i in zip((5,4),fixed)}
    for a in [26,104,260]:
        aggregate=z[target]-z[target-a]
        for k in (0,1):signals[f'직전{a}회-{5-k}등']=np.argmax(aggregate[:,k],axis=-1)
    names=[];idx=[]
    for method,line in signals.items():
        for j,c in enumerate('PV'):
            names.append(method+'-'+c);idx.append(2*line+j)
    return names,np.stack(idx,axis=-1)
def run(pp):
    names,idx=choose_by_past(pp)
    assert idx.min()>=0 and idx.max()<64
    results=[]
    for p in pp:
        obs=loadup(p)
        r=np.arange(253)[:,None]
        assert np.array_equal(obs['round'],np.arange(1001,1254))
        results.append(obs['grades'][r,idx])
    return dict(names=names,ids=idx,panel=np.array(pp),grades=np.stack(results))
if __name__=='__main__':
    completed=0
    for a,b in ((13,36),(37,60),(61,72)):
        while not Path(f'results/upper-{b:02d}.npz').exists():
            if Path('upper-done.json').exists():break
            if time.time()>start()+1735:raise TimeoutError(b)
            time.sleep(3)
        last=min(read('upper-done.json')['last'],b) if Path('upper-done.json').exists() else b
        if last<a:break
        block=run(range(a,last+1))
        with Path(f'results/rolling-{a}.npz').open('xb') as f:np.savez_compressed(f,**block)
        print(now(),a,last,flush=True)
        completed=last
    save('rolling-done.json',dict(time=now(),last=completed))
