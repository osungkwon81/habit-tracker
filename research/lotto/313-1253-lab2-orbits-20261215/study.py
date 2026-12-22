from criteria import *
import time,subprocess,json,hashlib,queue
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
from math import sqrt
from pathlib import Path
P=['C','U',*[f'R{i}' for i in range(8)],'H']
S=['무작위','P21','V21','균등분산']+[f'{m}{w}-{k}{u}' for m in 'GFTW' for w in (52,260) for k in range(3,7) for u in 'AB']
cases=[f'{p}-{s}' for p in P for s in S]
assert len(cases)==748
def now():return datetime.now(timezone.utc).isoformat()
def read(name):return json.loads(Path(name).read_text())
def sha(name):return hashlib.sha256(Path(name).read_bytes()).hexdigest()
def save(file,z):
    with Path(file).open('x') as f:json.dump(z,f,default=lambda v:v.tolist(),ensure_ascii=False,indent=2)
def lock(name,obj,files):save(name,dict(**obj,sources={str(f):sha(f) for f in files},created=now()))
def load(p):
    with np.load(f'results/part-{p:02d}.npz') as f:return {k:f[k] for k in f.files}
def olddata(p):
    with np.load(src/f'results/score-{p:02d}.npz') as f:
        return {k:f[k] for k in ['raw','round','seed']}|{'games':f['final'][:,2048:]}
def totals(seq):
    hit=np.zeros(len(cases),int);upper=hit.copy();wins=hit.copy();first=hit.copy()
    n=base=high=0
    for p in seq:
        d=load(p);g=d['counts'].reshape(-1,len(cases),5);a=d['controls'][:,0]
        hit+=(g.sum(-1)>0).sum(0);upper+=g[...,1:].sum((0,2),dtype=int);wins+=g.sum((0,2),dtype=int);first+=g[:,:,4].sum(0,dtype=int)
        base+=int((a.sum(-1)>0).sum());high+=int(a[:,1:].sum());n+=len(a)
    z=((hit-base)/sqrt(.23*.77)+(upper-high)/sqrt(.01394))/n
    return dict(hit=hit,upper=upper,wins=wins,first=first,score=z,n=n)
def fixed():
    x,y=[totals(seq) for seq in (range(1,7),range(7,13))]
    ids=[i for i in range(len(cases)) if i%68>=4]
    score=lambda i:(-min(x['score'][i],y['score'][i]),cases[i])
    keep=[min((i for i in ids if S[i%68][0]==m),key=score) for m in 'GFTW']
    keep.append(min((i for i in ids if i not in keep),key=score))
    keep.append(min((i for i in ids if i not in keep),key=lambda i:(-min(x['upper'][i]/x['n'],y['upper'][i]/y['n']),cases[i])))
    keep.extend(cases.index(tag+'-균등분산') for tag in ('R3','R6'))
    lock('fixed.json',dict(ids=keep,codes=[cases[i] for i in keep]),['experiment.json',*[f'results/part-{i:02d}.npz' for i in range(1,13)]])
def best():
    x=totals(range(13,37))
    report={}
    for key in ('score','hit','upper','wins','first'):
        avail=[i for i in range(len(cases)) if i%68>=4 and (key!='first' or x['first'][i]>0)]
        if avail:report[key]=min(avail,key=lambda i:(-x[key][i],-x['score'][i],cases[i]))
    lock('best.json',dict(ids=report,codes={k:cases[i] for k,i in report.items()}),['fixed.json',*[f'results/part-{i:02d}.npz' for i in range(13,37)]])
if __name__=='__main__':
    work=Path(sys.argv[1])
    rawtype=np.dtype([('r','<i4'),('p','<i4'),('seed','<u8'),('m','<u8',(12000,)),('app','<u2',(218,)),('src','<u2',(6000,))])
    balls=((np.uint64(1)<<(db[:,1:]-1).astype('<u8')))
    win=balls[:,:6].sum(-1)
    end=int(Path('start.utc').read_text())+1660
    log=[json.loads(s) for s in (src/'selected.jsonl').read_text().splitlines()]
    def block(e):
        slot=slots.get()
        try:
            key=e['block'];p,a,b=map(int,key.split('-'));m=b-a+1
            actual=work.parent/f'raw-{key}.dat'
            assert sha(actual)==e['raw']
            bank=work/f'bank-{slot}.part';picks=work/f'select-{key}.part'
            assert not picks.exists()
            subgroup=subprocess.run([work/'select',work,key,str(slot)],check=True)
            assert picks.stat().st_size==m*748*10*2 and bank.stat().st_size==m*11*12000*8
            indexes=np.fromfile(picks,'<u2').reshape(m,11,68,10)
            assert indexes.max()<12000 and (np.diff(np.sort(indexes,axis=-1).astype('i4'),axis=-1)>0).all()
            data=np.fromfile(bank,'<u8').reshape(m,11,12000)
            evidence=dict(key=key,at=now(),input=e['raw'],selection=sha(picks),bank=hashlib.sha256(data).hexdigest())
            with Path(f'results/locked/{key}.json').open('x') as f:json.dump(evidence,f)
            old=np.fromfile(actual,dtype=rawtype)
            assert np.array_equal(data[:,0],old['m'])
            assert (np.bitwise_count(data[:,10])==6).all() and np.all(np.diff(np.sort(data[:,10],axis=1),axis=1)!=0)
            assert np.array_equal(data[:,10,:6000],np.take_along_axis(old['m'],old['src'],axis=1))
            mask=win[a-1:b,None,None];extra=balls[a-1:b,6,None,None]
            aligned=np.bitwise_count(data&mask)
            rawgrade=np.maximum(aligned,2)-2
            rawgrade[aligned==6]=5
            rawgrade[(aligned==5)&((data&extra)!=0)]=4
            rawcounts=np.stack([(rawgrade==i).sum(-1,dtype='u2') for i in range(1,6)],-1)
            grades=rawgrade[np.arange(m)[:,None,None,None],np.arange(11)[None,:,None,None],indexes]
            draws=np.stack([(grades==i).sum(-1,dtype='u1') for i in range(1,6)],-1)
            assert np.all(draws<=rawcounts[:,:,None,:])
            top=np.where(rawcounts[...,4]>0,np.argmax(aligned,axis=-1),-1)
            assert np.array_equal((indexes==top[:,:,None,None]).any(axis=-1),draws[:,:,:,4]>0)
            return (rawcounts,draws,indexes[:,0,1:3],top)
        finally:slots.put(slot)
    Path('results/locked').mkdir(parents=True)
    sources=[*sorted(Path('.').glob('*.sha256')),*[Path(f'R{i}.tsv') for i in range(8)],'study.py','criteria.py','criteria.npz','select.cpp','make.cpp','models.hpp','pool.hpp','선발.md','설계.md',src/'draws.tsv',src/'manifest.txt',src/'selected.jsonl',work/'select',work/'criteria.bin']
    lock('experiment.json',dict(pools=P,rules=S,start=end-1660),sources)
    slots=queue.Queue()
    for slot in range(4):slots.put(slot)
    with ThreadPoolExecutor(4) as pool:
        for p in range(1,73):
            if time.time()>end:break
            assert log[p-1]['panel']==p
            values=list(pool.map(block,log[p-1]['blocks']))
            raw,counts,p21,top=[np.concatenate(a) for a in zip(*values)]
            ref=olddata(p)
            assert np.array_equal(raw[:,0],ref['raw']) and np.array_equal(counts[:,0,0],ref['games'][:,2])
            with np.load(src/f'results/upper-{p:02d}.npz') as f:
                assert np.array_equal(p21,f['ix'][:,42:44]) and np.array_equal(counts[:,0,1:3],f['grades'][:,42:44])
            filename=f'results/part-{p:02d}.npz'
            with Path(filename).open('xb') as f:np.savez_compressed(f,draws=ref['round'],seed=ref['seed'],controls=ref['games'],raw=raw,counts=counts,top=top)
            if p==12:fixed()
            if p==36:best()
            print(now(),p,len(raw),sha(filename),flush=True);last=p
    save('complete.json',dict(last=last,time=now()))
