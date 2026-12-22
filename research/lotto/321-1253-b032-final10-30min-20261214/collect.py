from pathlib import Path
import sys,json,hashlib,time,gzip,os
import numpy as np
HERE=Path(__file__).resolve().parent
PREV=HERE.parent/'601-1253-balanced-20min-20261214'
WORK=Path(sys.argv[1])
sys.path.insert(0,str(PREV))
from screen import POOL,DRAWS,WIN,BONUS
from stages import shortlist
from compare import seed_for
PANELS={'build':(2,321,800),'choose':(2,801,1000),**{f'p{i}':(i,1001,1253) for i in range(2,31,4)}}
RECS=np.dtype([('seed','<u8'),('balls','<u8',260),('score','<f8',(260,4))])
def results(games,rounds):
    shape=(len(rounds),)+(1,)*(games.ndim-1)
    rr=rounds.astype(int)-1
    hits=np.bitwise_count(games&WIN[rr].reshape(shape))
    bonus=(games&BONUS[rr].reshape(shape))!=0
    g=np.array([0,0,0,5,4,3,1],dtype=np.uint8)[hits]
    g[(hits==5)&bonus]=2
    return g
def writej(path,obj):
    with (HERE/path).open('x') as f:json.dump(obj,f,indent=2,ensure_ascii=False)
def gather(tag):
    start,lo,hi=PANELS[tag]
    first=time.time()
    panels=np.repeat(np.arange(start,start+4),hi-lo+1)
    rounds=np.tile(np.arange(lo,hi+1),4)
    n=len(rounds)
    path=WORK/f'{tag}.in'
    inp=np.empty(n,RECS)
    app=np.empty((n,10),dtype='u8')
    auto=np.empty_like(app)
    original=np.empty((n,10),dtype='u8')
    old=None
    if start<=14 and lo==1001:
        prior={2:'fresh1',6:'fresh2',10:'fresh3',14:'stress1'}[start]
        old=np.load(PREV/f'{prior}.npz')
        original=old['games'][:,:,old['methods'].tolist().index(32)].reshape(n,10)
        hashes=json.loads(gzip.decompress((PREV/f'{prior}-inputs.json.gz').read_bytes()))
        oldsha={(p,r):s for p,r,_,_,s in hashes}
    histories=[f'{i}:{",".join(map(str,row[1:7]))}:{row[7]}' for i,row in enumerate(DRAWS,1)]
    ref={r:hashlib.sha256('|'.join(reversed(histories[:r-1])).encode()).hexdigest() for r in range(lo,hi+1)}
    records=[]
    ranks=np.empty((n,260),dtype='u2')
    sel=np.arange(12000)
    for j,(pp,rr) in enumerate(zip(panels,rounds)):
        p,r=int(pp),int(rr)
        f=WORK/f'{p}-{r}.bin'
        if not f.is_file():raise FileNotFoundError(f)
        payload=f.read_bytes()
        assert len(payload)==POOL.itemsize
        row=np.frombuffer(payload,POOL)[0]
        sha=hashlib.sha256(payload).hexdigest()
        sd=int(row['seed'])
        assert sd==seed_for(p,r) and ref[r]==row['hash'].decode()
        if old is not None: assert sha==oldsha[p,r],(p,r,'pool changed')
        app[j]=row['app'][:10]
        auto[j]=row['auto']
        ix=shortlist(sel,sd)
        assert len(np.unique(ix))==260 and np.all(np.diff(ix)>0)
        ranks[j]=ix+1
        group=row['features'][ix]
        inp[j]=(sd,group['mask'],group['scores'][:,:4])
        assert len(np.unique(inp[j]['balls']))==260
        records.append([p,r,sd,ref[r],sha,hashlib.sha256(inp[j].tobytes()).hexdigest()])
    if old is not None:
        assert np.array_equal(app,old['games'][:,:,0].reshape(n,10))
        assert np.array_equal(auto,old['games'][:,:,-1].reshape(n,10))
    with path.open('xb') as f: inp.tofile(f)
    with (HERE/f'{tag}-hashes.json.gz').open('xb') as f:f.write(gzip.compress(json.dumps(records,separators=(',',':')).encode(),mtime=0))
    payload=dict(panels=panels,rounds=rounds,app=app,auto=auto,group=inp['balls'],ranks=ranks,seed=inp['seed'])
    if old is not None:payload.update(previous=original)
    with (HERE/f'{tag}-pool.npz').open('xb') as f:np.savez_compressed(f,**payload)
    print('260 fixed',tag,'rows',n,'prior hash match',n if old is not None else 'new',round(time.time()-first,2),flush=True)
def ready(tag):
    p,a,b=PANELS[tag]
    return all((WORK/f'{q}-{b}.bin').is_file() for q in range(p,p+4))
if __name__=='__main__':
    for tag in sys.argv[2:]:
        if (HERE/f'{tag}-pool.npz').exists():raise FileExistsError(tag)
        started=time.time()
        while not ready(tag):
            if time.time()-started>540:raise TimeoutError(tag)
            time.sleep(2)
        gather(tag)
