from rank import *
from source import freeze as original
from screen import BONUS
from itertools import product
EXT={'learn':(2,601,1000,'train'),'early':(2,321,600,'-'),**{f'x{p}':(p,1001,1253,f'panel{p}') for p in P}}
D=8145060
AREAK=1875065
REC=np.dtype([('idx','<u2',260),('q','<i4'),('area','<i4')])
GT=np.dtype([('raw','<u8',12000),('rec',REC,4)])
assert GT.itemsize==(96000+4*528)
def num(g):return np.stack([(g==i).sum(-1) for i in [5,4,3,2,1]],-1)
def identify(k):return f'P{k//4}T{k%4}'
def worker(job):
    tag,i=job
    p,a,b,old=EXT[tag]
    t=time.monotonic()
    assert not any((WORK/f'{tag}x{k}-{i}.in').exists() for k in range(32))
    n=b-a+1
    rounds=np.arange(a,b+1)
    raw=np.empty((n,8,5),'u2')
    stage=np.empty((n,32,5),'u2')
    q=np.full((n,32),-1,'i4')
    area=np.zeros((n,32),'i4')
    games=np.zeros((n,32,10),'u8')
    digest=hashlib.sha256();memo=[hashlib.sha256() for _ in range(32)]
    with subprocess.Popen([WORK/'extended',WORK,str(i),str(a),str(b),tag,old],stdout=subprocess.PIPE) as proc:
        for l in range(0,n,8):
            h=min(l+8,n)
            buf=proc.stdout.read(GT.itemsize*8*(h-l))
            if len(buf)!=GT.itemsize*8*(h-l):raise RuntimeError((tag,i,l,len(buf),proc.wait()))
            digest.update(buf)
            r=np.frombuffer(buf,dtype=GT).reshape(-1,8)
            deck=r['raw'];assert ((np.bitwise_count(deck)==6)&(deck<(1<<45))).all()
            raw[l:h]=num(results(deck,rounds[l:h]))
            ix=r['rec']['idx'];assert (ix<12000).all()
            short=deck[np.arange(h-l)[:,None,None,None],np.arange(8)[None,:,None,None],ix].reshape(h-l,32,260)
            stage[l:h]=num(results(short,rounds[l:h]))
            for z in range(32):memo[z].update(short[:,z].tobytes())
            q[l:h]=r['rec']['q'].reshape(h-l,32)
            area[l:h]=r['rec']['area'].reshape(h-l,32)
            games[l:h]=short.reshape(-1,32,26,10)[np.arange(h-l)[:,None],np.arange(32)[None,:],q[l:h]]
        assert proc.stdout.read(1)==b'' and proc.wait()==0
    assert np.all(q.reshape(n,8,4)[:,:,:2]==-1)
    assert np.all((0<=q.reshape(n,8,4)[:,:,2:])&(q.reshape(n,8,4)[:,:,2:]<26))
    games[q==-1]=0
    assert np.all(area.reshape(n,8,4)[:,4:,2:]==AREAK)
    assert np.all(np.bitwise_or.reduce(games.reshape(n,8,4,10)[:,4:,2:],axis=-1)==(1<<45)-1)
    expected=np.array([seed_for(i,r) for r in range(a,b+1)])
    codes=[]
    for z in range(32):
        path=WORK/f'{tag}x{z}-{i}.in'
        v=np.fromfile(path,RECS)
        assert len(v)==n and np.array_equal(v['seed'],expected)
        assert memo[z].hexdigest()==checked(v['balls'].tobytes())
        codes.append(checked(v.tobytes()))
    print(tag,'generated',i,'s',round(time.monotonic()-t,1),time.strftime('%H:%M:%S'),flush=True)
    return dict(raw=raw,stage=stage,rounds=rounds,q=q,area=area,games=games),[digest.hexdigest(),codes]
def pools(tag,threads):
    p,a,b,old=EXT[tag]
    if tag=='early':
        wait(p,a,b)
        verify(p,tag,a,b)
    with ThreadPoolExecutor(max_workers=threads) as ex:
        buf=list(ex.map(worker,[(tag,i) for i in range(p,p+4)]))
    values={k:np.concatenate([v[0][k] for v in buf]) for k in buf[0][0]}
    if old!='-':
        prev=np.load(HERE/(old+'.npz'))
        assert np.array_equal(prev['raw'][:,[0,4,15]],values['raw'][:,:3])
    ok=values['q']>=0
    assert np.array_equal(count(values['games'][ok],tag+'-q'),values['area'][ok])
    values['qgrades']=results(values['games'],values['rounds'])
    if p==2:
        matches=np.load(HERE/'공정추첨_원본편차.npz')
        joint=matches['pairs']
        hist=np.fromfile(WORK/f'{tag}.hist','<i8').reshape(b-a+1,8,7)
        if tag=='x2':assert np.array_equal(hist[:,:3],matches['freq'][:,[0,4,15]])
        mean=12000*194130/D
        values['var']=mean+2*(hist@joint)/D-mean**2
    with (HERE/f'{tag}-proofs.json').open('x') as f:json.dump([v[1] for v in buf],f)
    save(tag+'-pools',**values)
    print(tag,'pools ready',time.strftime('%H:%M:%S'),flush=True)
if __name__=='__main__':
    for tag in sys.argv[3:]:pools(tag,int(sys.argv[2]))
