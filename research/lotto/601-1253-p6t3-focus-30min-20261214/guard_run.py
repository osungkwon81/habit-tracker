from evaluate import *
from concurrent.futures import ThreadPoolExecutor
EXTRA=['x94','x98']
for v in [94,98]:EXT[f'x{v}']=(v,1001,1253,None)
GDT=np.dtype([('raw',[('g','<u8',12000),('var','<f8')],3),('fair','<i4',27),('picks','<u2',(27,10)),('kept','<u2',27),('pad','<u2',3)])
assert GDT.itemsize==288732
labels=[f'고정 {i}장' for i in range(11)]+['Q']+[f'가중치 {w}·{i}장' for w in (500,1500,5000,9000) for i in (3,5,7)]+['절충 25%','절충 50%','절충 75%']
labels[5]='M021'
def run_guard(tag,threads):
    p,a,b,_=EXT[tag];t=time.monotonic()
    src=HERE/(tag+'.npz')
    while not src.exists():
        if time.monotonic()-t>800:raise TimeoutError(tag)
        time.sleep(3)
    time.sleep(.3)
    original=np.load(src)
    proofs=json.loads((HERE/(tag+'-inputs.json')).read_text())
    def job(pp):
        source=WORK/f'{tag}-{pp}.raw'
        assert digest(source)==proofs[str(pp)]
        dest=WORK/f'{tag}-{pp}.grd'
        with dest.open('xb') as f:subprocess.run([WORK/'guard',WORK/'draws.tsv',source,str(pp),str(a),str(b)],stdout=f,check=True)
        assert dest.stat().st_size==(b-a+1)*GDT.itemsize
        print('repaired',tag,pp,round(time.monotonic()-t,1),time.strftime('%H:%M:%S'),flush=True)
    with ThreadPoolExecutor(max_workers=threads) as ex:list(ex.map(job,range(p,p+4)))
    rr=original['rounds'];n=len(rr);out={}
    raw=np.empty((n,3,5),'u2');var=np.empty((n,3),'f8')
    games=np.empty((n,27,10),'u8');area=np.empty((n,27),'i4');kept=np.empty_like(area,'u1')
    hashes={}
    for pp,_,x in grouped(p,a,b,tag):
        path=WORK/f'{tag}-{pp}.grd'
        hashes[pp]=digest(path)
        seq=slice((pp-p)*(b-a+1),(pp-p+1)*(b-a+1))
        u=np.memmap(path,GDT,mode='r')
        ix=x[:,0]['options']['blocks'][:,0]
        raw[seq]=num(results(u['raw']['g'],rr[seq]))
        var[seq]=u['raw']['var']
        area[seq]=u['fair'];kept[seq]=u['kept']
        subset=x[:,0]['deck'].reshape(-1,1200,10)[np.arange(len(ix))[:,None],ix].reshape(-1,260)
        for j in range(3):
            replay=u['raw']['g'][:,j].reshape(-1,1200,10)[np.arange(len(ix))[:,None],ix].reshape(-1,260)
            assert np.array_equal(subset,replay)
        games[seq]=subset[np.arange(len(ix))[:,None,None],u['picks']]
    assert (np.diff(np.concatenate([original['var'][:,0,None],var],1),axis=1)<=0).all()
    assert np.all(np.diff(np.sort(games),axis=-1)>0)
    origin=original['games'][:,0,0]
    for i,j in [(3,1),(5,0),(7,2),(11,3)]:assert np.array_equal(games[:,i],origin[:,j])
    assert np.all(area[:,24:]>=area[:,5,None]+(area[:,11,None]-area[:,5,None])*np.array([.25,.5,.75]))
    assert np.array_equal(kept,(games[:,:,:,None]==games[:,None,5,None,:]).any(-1).sum(-1))
    grades=results(games,rr)
    assert np.all(num(grades)<=original['sub'][:,0,0,None])
    with (HERE/(tag+'-guard-proofs.json')).open('x') as f:json.dump(hashes,f,indent=1)
    save(tag+'-guard',raw=raw,var=var,games=games,grades=grades,rounds=rr,kept=kept,fair=area)
def lock_guard():
    z=np.load(HERE/'learn-guard.npz')
    g=(z['grades']>0).any(-1);r=z['rounds'];f=z['fair']
    def rank(j,mask):return (-float(g[mask,j].mean()),-float(f[mask,j].mean()),j)
    mask=r<=900
    eligible=[j for j in range(27) if j not in (3,5,7,11) and f[mask,j].mean()>=f[mask,5].mean()]
    top=sorted(eligible,key=lambda j:rank(j,mask))[:5];win=min(top,key=lambda j:rank(j,~mask))
    fixed={'top':top,'winner':win,'label':labels[win],'time':time.strftime('%Y-%m-%d %H:%M:%S %z'),
          'sources':{k:digest(HERE/k) for k in ['guard.cpp','compile_guard.py','guard_run.py','추가대조.md','learn-guard.npz','guard-build.json']}}
    with (HERE/'guard-lock.json').open('x') as h:json.dump(fixed,h,indent=1,ensure_ascii=False)
    print('guard locked',win,labels[win],np.sqrt(z['var'].mean(0)).round(4).tolist(),flush=True)
if __name__=='__main__':
    assert digest(WORK/'guard')==json.loads((HERE/'guard-build.json').read_text())['compiled']
    for tag in sys.argv[3:]:
        run_guard(tag,int(sys.argv[2]))
        if tag=='learn':lock_guard()
