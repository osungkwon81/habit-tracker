from bridge import *
sys.path.insert(0,str(h))
with contextlib.chdir(h):
    import kernel as kn
eng=kn.eng
meta=read(out/'input.json')
assert sha(c/'draws.tsv')==meta['draws'] and sha(h/'part8/설정.json')==meta['plan']
rows=np.loadtxt(c/'draws.tsv',dtype='i4')
assert rows.shape==(1254,8) and np.array_equal(rows[:,0],np.arange(1,1255))
balls=np.uint64(1)<<(rows[:,1:].astype('u8')-1)
past=balls[:,:6].sum(1,dtype='u8')
truth=np.column_stack([past[1104:],balls[1104:,6]])
# Empty slot at t, for vectorized routines that read results only up to t-1.
def makebank():
    b=object.__new__(eng.Bank)
    b.regime=0;b.length=151;b.indices=[0];b.seed=[2101];b.n=1;b.shape=(1,151)
    data=np.loadtxt(tmp(c)/'fixed/2101.tsv',dtype='u8',usecols=range(33))[None]
    assert data[0,-1,:3].tolist()==[1255,2101,meta['seed']]
    b.anchor=data[:,:,3:23];b.salt=data[:,:,2];b.fixed=np.load(tmp(c)/'anchor.npy')[None]
    b.win=np.pad(truth,((0,1),(0,0)))
    raw=np.fromfile(tmp(s)/'work/united/2101.bin',kn.o.dataTypeFor(244))
    assert len(raw)==151 and (raw['basis']['qty']==12000).all()
    b.g=raw['options']['g'][None];b.v=raw['options']['v'][None]
    b.a=b.v[...,0];b.j=b.v[...,1]
    b.fw=b.select(100,148,30,-9999999);b.sa=b.select(0,244,0,4800)
    b.fcard=b.cards(b.fw);b.scard=b.cards(b.sa)
    b.fgrade=eng.levels(b.fcard,b.win).max(-1);b.sgrade=eng.levels(b.scard,b.win).max(-1)
    toggle=np.zeros_like(b.fgrade,dtype=bool)
    for i in range(1,b.length):
        toggle[:,i]=np.where(toggle[:,i-1],b.sgrade[:,i-1],b.fgrade[:,i-1])>0
    b.wid=np.where(toggle,b.sa,b.fw);b.wcard=b.cards(b.wid)
    initial=np.fromfile(tmp(s)/'state/2101.ref',typ).reshape(1,151,5)[:,:,0]['g']
    fair=np.fromfile(tmp(s)/'work/ref/2101.bin',typ).reshape(1,151,2)[:,:,1]['g']
    b.refcards=[initial,b.wcard,b.scard,fair]
    b.ref=np.stack([eng.levels(m,b.win).max(-1) for m in b.refcards],axis=-1)
    b.anchorwin=(np.bitwise_count(b.anchor&b.win[None,:,0,None])>=3).any(2)
    b.taxis=np.broadcast_to(np.arange(b.length)[None,:],b.shape)
    return b
def parents(b):
    with contextlib.chdir(f):
        info=kn.src.part(b,kn.src.makeup(b))
        with np.load(f/'cache/store0.npz') as cached:
            for key,arr in info.items():
                assert np.array_equal(cached[key][0],arr[0,:150]),key
        println('verified 150 W/S FSE')
        p=types.SimpleNamespace(**info,shape=b.shape,n=1,length=151,win=b.win,k=0)
        p.h=kn.rank(p.cards,b.win).max(-1)
        p.r=kn.rank(p.ref,b.win).max(-1)
        p.anchorwin=b.anchorwin
        hh,_=kn.last.repeat(2,p);jj,_=kn.last.repeat(4,p)
    base=np.stack([p.ref[:,:,0],hh,jj,p.ref[:,:,4]],2)
    return dict(base=base,noise=p.noise,fixed=p.fixed,limit=p.other)
def latest(b):
    data=parents(b)
    rec=read(h/'cache/p0.json')
    assert sha(h/'cache/p0.npz')==rec['archive']
    for name,code in rec['proof'].items():assert sha(h/name)==code
    with np.load(h/'cache/p0.npz') as cached:
        for key,arr in data.items():assert np.array_equal(cached[key][0],arr[0,:150]),key
        history=cached['menu'][:1]
    println('verified 150 H/J')
    pool=np.fromfile(tmp(s)/'latest.bin','u8')
    assert len(np.unique(pool))==len(pool)==12000
    dt=np.dtype([('salt','u8'),('parents','u8',(2,10)),('fixed','u8',20),('prior','u8',100),('pool','u8',12000)])
    xrow=np.empty(1,dt)
    xrow['salt']=data['noise'][0,-1]^np.uint64(0x12CF77B157AEC680)
    xrow['parents']=data['base'][0,-1,1:3]
    xrow['fixed']=data['fixed'][0,-1];xrow['prior']=past[-100:][::-1];xrow['pool']=pool
    y=np.frombuffer(subprocess.check_output([str(h/'scan')],input=xrow.tobytes()),'u8').reshape(1,1,32,24)
    assert np.all(np.diff(np.sort(y,axis=3),axis=3)!=0) and np.isin(y,pool).all()
    assert not np.isin(y,xrow['parents']).any() and np.isin(xrow['parents'],pool).all()
    menu=np.concatenate([history,y],axis=1)
    p=types.SimpleNamespace(**data,menu=menu,shape=b.shape,n=1,length=151,k=0,win=b.win,anchorwin=b.anchorwin)
    p.ref=kn.rank(p.base,p.win).max(-1)
    return p,pool
def main():
    assert kn.seeds[0]==2101
    b=makebank()
    p,pool=latest(b)
    spec,winner=kn.chosen(8)
    assert winner['name']==meta['code']=='K-040-203-10'
    g,_=kn.replay(8,p)
    fresh=kn.detail(p,g)
    i=3+read(h/'고정.json')['labels'].index(winner['name'])
    with np.load(h/'결과/기본게임.npz') as archive:
        assert np.array_equal(g[0,:150],archive['deck'][0,:,i])
    println('verified 150 K-040-203-10')
    final=g[0,-1]
    assert len(np.unique(final))==10 and np.isin(final,pool).all()
    games=[[n for n in range(1,46) if int(mask)&(1<<(n-1))] for mask in final]
    assert all(len(row)==6 for row in games)
    report=dict(case=winner['name'],rule=winner['rule'],target=1255,history=[1,1254],excluded=[1255],seed=2101,bank=0,original=len(pool),new=int(fresh[0,-1].sum()),matched=[1105,1254],proof=dict(input=sha(out/'input.json'),pool=sha(tmp(s)/'latest.bin'),settings=meta['plan'],draws=meta['draws'],games=eng.fingerprint(final)),sets=[games[:5],games[5:]])
    save(out/'추천번호.json',report)
    println(report)
if __name__=='__main__':
    with contextlib.chdir(h):main()
