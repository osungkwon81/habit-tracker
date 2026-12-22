from pathlib import Path
import numpy as np, time, json, hashlib,sys,os,subprocess
from io import BytesIO
from math import comb
import csv
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,"sha256").hexdigest()
def save(p,data):
    with Path(p).open('x') as f:json.dump(data,f,ensure_ascii=False,indent=2,default=lambda v:v.tolist())
def read(p):return json.loads(Path(p).read_text())
def csvout(file,rows):
    with Path(file).open('x',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(rows)
families="UPQWDHCK"
strategies="RSAXMLVZ"
names=['균형형','실험실2','기존']+[x+'-'+y for x in families for y in strategies]+['K-best','K-first','G-grow']
assert len(names)==70
bankids=[0,1,2]+[i+3 for i in range(8) for j in strategies]+[10,10,11]
draws=np.loadtxt('draws.tsv',dtype='i8')
assert np.array_equal(draws[:,0],np.arange(1,1255)) and (draws[:,1:]>=1).all() and (draws[:,1:]<=45).all()
assert all(len(set(row[1:]))==7 for row in draws)
ball=np.uint64(1)<<(draws[:,1:]-1).astype('u8')
truth=ball[:,:6].sum(axis=1)
bonus=ball[:,6]
def rate(g,targets,b):
    count=np.bitwise_count(g&targets[:,None,None])
    hit=(g&b[:,None,None])!=0
    return np.stack([z.sum(-1,dtype='u1') for z in [count==3,count==4,(count==5)&~hit,(count==5)&hit,count==6]],-1)
def fixed(p):
    x=np.loadtxt(f'fixed/{p}.tsv',dtype='u8')
    r0=955 if p<=2016 else 1105
    rounds=np.arange(r0,r0+150,dtype='u8')
    assert x.shape==(150,45) and np.array_equal(x[:,0],rounds) and (x[:,1]==p).all()
    assert np.array_equal(x[:,2],(0x4449524543543235+p*0x1D2BA63)^(rounds*1000003))
    return x
def selections(p):
    a=fixed(p)
    z=np.fromfile(f'chosen/{p}.bin','<u8').reshape(150,len(names)-3,10)
    return np.concatenate((a[:,3:33].reshape(150,3,10),z),axis=1)
def run(p):
    started=time.time()
    path=Path(f'chosen/{p}.bin');archive=Path(f'aggregate/{p}.npz')
    assert not archive.exists()
    if not path.exists():subprocess.run(['./propose',str(p)],check=True)
    before=sha(path)
    x=fixed(p)
    g=selections(p)
    assert g.max()<1<<45 and (np.bitwise_count(g)==6).all()
    assert (np.diff(np.sort(g,axis=-1),axis=-1)>0).all()
    for i in range(20):assert not (g[:,:,0:10][:,2:]==x[:,3+i,None,None]).any()
    r=x[:,0].astype(int)-1
    grades=rate(g,truth[r],bonus[r])
    rawfile=Path(f'scratch/{p}.tmp')
    assert rawfile.stat().st_size==150*9*12000*8
    ms=np.memmap(rawfile,mode='r',dtype='<u8',shape=(150,9,12000))
    raw=np.zeros((150,12,4),dtype='i4');raw[:,:3]=x[:,33:].reshape(150,3,4)
    for j in range(0,150,10):
        sl=slice(j,j+10)
        c=np.bitwise_count(ms[sl]&truth[r[sl],None,None])
        for k in range(3,7):raw[sl,3:,k-3]=(c==k).sum(-1)
    assert (raw[:,bankids,3]>=grades[:,:,4]).all()
    assert (raw[:,bankids,2]>=grades[:,:,2:4].sum(axis=-1)).all()
    assert (raw[:,bankids,:2]>=grades[:,:,:2]).all()
    assert (raw[:,:,3]<=1).all()
    del ms
    assert sha(path)==before
    with archive.open('xb') as f:np.savez_compressed(f,grades=grades,raw=raw)
    evidence=dict(num=p,started=started,completed=time.time(),fixed=sha(f'fixed/{p}.tsv'),picked=before,bank=sha(f'chosen/{p}.pool'),score=sha(archive))
    save(f'aggregate/{p}.json',evidence)
    rawfile.unlink()
    return round(time.time()-started,3)
def load(p):
    with np.load(f'aggregate/{p}.npz') as a:return a['grades'],a['raw']
if __name__=='__main__':
    start=time.time()
    deadline=int(sys.argv[1])
    save('schedule.json',dict(start=start,deadline=deadline,names=names,bankids=bankids,files={p:sha(p) for p in ['design.md','methods.md','common.hpp','pool.hpp','templates.cpp','propose.cpp','template-P.tsv','template-Q.tsv','panels.py','propose','draws.tsv','freeze.sha256']}))
    for p in [*range(2001,2017),*range(2101,2197)]:
        while not Path(f'fixed/{p}.tsv').is_file() and time.time()<deadline:
            if Path('freeze.done').exists():break
            time.sleep(2)
        if not Path(f'fixed/{p}.tsv').is_file() or time.time()>=deadline:break
        elapsed=run(p)
        print(p,elapsed,int(time.time()),flush=True)
    save('completed.json',dict(time=time.time(),last=p if Path(f'aggregate/{p}.json').exists() else p-1))
