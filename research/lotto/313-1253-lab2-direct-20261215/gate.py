from upper import *
def gname(i):return ('간격','희소쌍','합집합','교집합')[i//12]+'-'+str((1,3,6,10)[i//3%4])+'-'+'UVH'[i%3]
def gated(p):
    with np.load(f'results/gate-{p:02d}.npz') as z:return {k:z[k] for k in z.files}
def decide():
    pp=range(13,37)
    grades=np.concatenate([gated(p)['grades'] for p in pp])
    h=(grades.sum(-1)>0).sum(0)
    u=grades[:,:,1:].sum((0,2),dtype=int)
    n=grades.sum((0,2),dtype=int)
    ref=totals(pp);hits=ref['hit'][APP];upper=ref['upper'][APP]
    cost=(h-hits)/sqrt(.23*.77)+(u-upper)/sqrt(.01394)
    good=[i for i in range(48) if h[i]>hits and u[i]>upper]
    choose=min(good or list(range(48)),key=lambda i:(-cost[i],-n[i],i))
    freeze('gate-pick.json',dict(selected=choose,label=gname(choose),both=len(good)),['gate-lock.json',*[f'results/gate-{p:02d}.npz' for p in pp]])
if __name__=='__main__':
    work=Path(sys.argv[1]);assert validate('signal-lock.json')['selected']==[24,17]
    freeze('gate-lock.json',{},['gate.cpp','gate.py','보조선발.md','gateplan.sha256','signal-lock.json',work/'gate'])
    last=0
    for p in range(13,73):
        while not Path(f'results/upper-{p:02d}.npz').exists():
            if Path('upper-done.json').exists():break
            if time.time()>start()+1730:raise TimeoutError(p)
            time.sleep(2)
        if not Path(f'results/upper-{p:02d}.npz').exists():break
        rows=[]
        for e in getblocks(p):
            tag=e['block'];path=work/f'gate-{tag}.dat'
            raw,_=rawidx(work,e)
            src=work/f'plus-{tag}.dat'
            subprocess.run([work/'gate',work/f'raw-{tag}.dat',src,path],check=True)
            ix=np.fromfile(path,dtype=np.uint16).reshape(len(raw),48,10)
            assert (np.diff(np.sort(ix,axis=-1).astype(int),axis=-1)>0).all()
            membership=np.fromfile(src,dtype=dtype)['membership']
            rr=np.arange(len(raw))[:,None]
            for i in range(48):
                size=(1,3,6,10)[i//3%4];startat=(10-size if i%3==2 else 0)
                assert np.array_equal(raw['app_c'][:,:startat],ix[:,i,:startat])
                sel=membership[rr,ix[:,i,startat:startat+size]]
                a=(sel&(1<<17))!=0;b=(sel&(1<<24))!=0
                assert [a,b,a|b,a&b][i//12].all()
            grades=counts(grade(raw['m'],raw['r'])[rr[:,None],ix])
            rows.append((ix,grades))
        ix,grades=(np.concatenate(v) for v in zip(*rows))
        with Path(f'results/gate-{p:02d}.npz').open('xb') as f:np.savez_compressed(f,ix=ix,grades=grades)
        if p==36:decide()
        last=p;print(now(),p,flush=True)
    save('gate-done.json',dict(last=last,time=now()))
