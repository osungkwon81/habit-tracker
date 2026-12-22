from score import *
dtype=np.dtype([('membership','<u4',(12000,)),('line','<u2',(32,2,10))])
def loadup(p):
    with np.load(f'results/upper-{p:02d}.npz') as o:return {k:o[k] for k in o.files}
def exposure(pp):
    return np.mean([loadup(p)['share'] for p in pp],axis=0)
def choose():
    a,b=[exposure(x).mean(0) for x in [range(1,7),range(7,13)]]
    panel=[min(range(32),key=lambda s:(-min(a[k,s],b[k,s]),-a[k,s]-b[k,s],s)) for k in range(2)]
    freeze('signal-lock.json',dict(selected=panel,discovery=a,tuning=b),['upper-lock.json',*[f'results/upper-{p:02d}.npz' for p in range(1,13)]])
def create(work,p,blocks):
    rows=[]
    for e in blocks:
        src,ix=rawidx(work,e);block=e['block'];path=work/f'plus-{block}.dat'
        pp,a,b=block.split('-')
        if not path.exists():
            tmp=path.with_suffix('.partial')
            subprocess.run([work/'upper',work/f'raw-{block}.dat',tmp,pp,a,b],check=True)
            tmp.rename(path)
        z=np.fromfile(path,dtype=dtype)
        assert len(z)==len(src)
        day=src['r'];n=len(day)
        bits=z['membership'].copy().view('u1').reshape(n,12000,4)
        group=np.unpackbits(bits,axis=2,bitorder='little')
        assert (group.sum(1,dtype=int)==1200).all()
        g=grade(src['m'],day)
        def capture(t):
            flags=g>=t
            total=flags.sum(-1)
            assert np.all(total>0)
            return (group*flags[:,:,None]).sum(1)/total[:,None]
        rate=np.stack((capture(1),capture(2)),axis=1)
        line=z['line'].reshape(n,64,10)
        picks=src['m'][np.arange(n)[:,None,None],line]
        u,v=np.triu_indices(10,1)
        assert np.all(np.bitwise_count(picks[:,:,u]&picks[:,:,v])<=1)
        span=np.bitwise_count(np.bitwise_or.reduce(picks,-1))
        grades=counts(g[np.arange(n)[:,None,None],line])
        assert np.all(grades[:,:,1:].sum(-1)<=1)
        rows.append((day,rate,line,span,grades))
    obj={k:np.concatenate(vals) for k,vals in zip(('round','share','ix','span','grades'),zip(*rows))}
    with Path(f'results/upper-{p:02d}.npz').open('xb') as out:np.savez_compressed(out,**obj)
    print(now(),p,flush=True)
if __name__=='__main__':
    work=Path(sys.argv[1])
    freeze('upper-lock.json',{},['상위설계.md','score.py','upper.cpp','upper.py','tourney.cpp',work/'upper'])
    done=0
    for p in range(1,73):
        blocks=getblocks(p)
        if not blocks:break
        create(work,p,blocks)
        if p==12:choose()
        done=p
    save('upper-done.json',dict(last=done,time=now()))
