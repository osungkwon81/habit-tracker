from protocol import *
import sys,subprocess
work=Path(sys.argv[1])
start=int(Path('start.utc').read_text())
while not Path('special-lock.json').exists():
    if time.time()>start+1600:raise TimeoutError('case lock')
    time.sleep(3)
lock=obj('special-lock.json')
chosen=list(dict.fromkeys([0,fixed()[2],lock['special']['J']]))
fixedpos=[lock['ids'].index(k) for k in chosen]
outtype=np.dtype([('picks','<u2',(10,)),('before','<i4'),('after','<i4'),('slot','<i4')])
save('swap-lock.json',dict(utc=utc(),labels=[case(i) for i in chosen],ids=chosen,sources={k:digest(k) for k in ['swap-plan.sha256','special-lock.json','swap.py']}))
def run(p):
    if p>=49:
        path=Path(f'results/extra-{p}.npz')
        with np.load(path) as z:
            base=z['picks'][:,fixedpos]
            cover=z['area'][:,fixedpos]
            ref=z['last'][:,fixedpos]
        info=[e['block'] for e in obj(f'results/extra-{p}.json')['logs']]
    else:
        info=[f"{p}-{e['a']}-{e['b']}" for e in ready(p)]
        ref=readscore(p)['last'][:,chosen]
    offset=0;all=[]
    for block in info:
        raw=work/f'raw-{block}.dat';data=np.fromfile(raw,dtype=rawtype)
        n=len(data)
        ix=np.fromfile(work/f'idx-{block}.dat',dtype=idtype)['c'][:,chosen] if p<=48 else base[offset:offset+n]
        file=work/f'start-{block}.dat';out=work/f'one-{block}.dat'
        ix.tofile(file)
        subprocess.run([work/'swap',raw,file,out,str(n),str(len(chosen))],check=True)
        z=np.fromfile(out,dtype=outtype).reshape(n,len(chosen))
        if p>=49:assert np.array_equal(z['before'],cover[offset:offset+n])
        assert np.array_equal((ix!=z['picks']).sum(-1),(z['slot']>=0).astype(int))
        assert np.all(z['after']>=z['before']) and (np.diff(np.sort(z['picks'].astype(int),axis=-1),axis=-1)>0).all()
        g=grades(data['m'],data['r']);r=np.arange(n)[:,None,None]
        assert np.array_equal(metric(g[r,ix]),ref[offset:offset+n])
        now=g[r,z['picks']]
        all.append((z['picks'],z['before'],z['after'],z['slot'],now))
        offset+=n
    out={k:np.concatenate(v) for k,v in zip(('picks','before','after','slot','grade'),zip(*all))}
    assert len(ref)==offset
    with Path(f'results/swap-{p:02d}.npz').open('xb') as f:np.savez_compressed(f,**out)
    print(utc(),p,flush=True)
pending=[n for i in range(16) for n in (49+i,65+i)]
base=list(range(9,49))+list(range(1,9))
while (pending or base) and time.time()<start+1770:
    if pending and Path(f'results/extra-{pending[0]}.npz').exists():p=pending.pop(0)
    elif base:p=base.pop(0)
    else:
        time.sleep(3);continue
    if not Path(f'results/swap-{p:02d}.npz').exists():run(p)
