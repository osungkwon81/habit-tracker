from hz_pick import *
import tempfile
def one(item):
    t,seed=item;folder=Path('runs')/t
    q=read(folder/f'{seed}.json')
    kind=read(folder/'plan.json')['kind']
    with tempfile.TemporaryDirectory(dir='runs') as name:
        file=root/name/f'{seed}.bin'
        b=subprocess.check_output([str(root/'mix'),str(seed),str(file),str(kind),'96'],cwd=prev)
        assert sha(file)==q['data'] and hashlib.sha256(b).hexdigest()==q['raw']
        z=np.fromfile(file,dataType(96))
        raw=np.frombuffer(b,'u8').reshape(150,12000)
        for j,r in enumerate(raw):assert np.isin(z['options']['g'][j],r).all()
        tr=old.truth()
        n=np.bitwise_count(raw&tr[:,0,None]);bonus=(raw&tr[:,1,None])>0
        actual=np.stack([m.sum(1) for m in (n==3,n==4,(n==5)&~bonus,(n==5)&bonus,n==6)],axis=1)
        assert np.array_equal(actual,np.fromfile(folder/f'{seed}.raw','i4').reshape(150,5))
    print(t,seed,int(time.time()),flush=True)
    return dict(tag=t,seed=seed,hash=q['raw'])
with ThreadPoolExecutor(max_workers=2) as w:proof=list(w.map(one,[(t,k) for t in 'ABC' for k in [2101,3001]]))
save(out/'원본검산.json',dict(when=time.time(),proof=proof,total=len(proof)*150*12000,code=sha('hz_replay.py')))
