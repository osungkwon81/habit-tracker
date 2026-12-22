import sys,time,csv,json,hashlib,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
prev=Path('../1105-1254-lab1-hybrid-20261217')
cov=Path('../1105-1254-lab1-coverage-20261217')
sys.path.insert(0,str(prev.resolve()))
def dtype(n,k):return np.dtype([('games','<u8',(n,10)),('wins','<i4',(n,2)),('meta','u1',k)])
P,D,R=dtype(29,64),dtype(8,16),dtype(10,32)
N=8145060
out=Path('결과')
group1=list(range(2101,2172));group2=list(range(3001,3011))
def sha(f):
    with open(f,'rb') as x:return hashlib.file_digest(x,'sha256').hexdigest()
def info(p):
    src=cov if p<3000 else cov/'extra'
    return [src/f'fixed/{p}.tsv',prev/f'runs/{p}.dat',prev/f'refined/{p}.dat',Path(f'runs/{p}.dat')]
def get(p):
    a,b,c,d=info(p)
    return np.loadtxt(a,dtype='u8')[:,:23],np.fromfile(b,P),np.fromfile(c,R),np.fromfile(d,D)
def save(p,item):
    with open(p,'x') as f:json.dump(item,f,ensure_ascii=False,indent=1,default=lambda x:x.tolist())
def write(name,table):
    with (out/(name+'.csv')).open('x',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(table)
def run(p):
    t=time.time()
    if p!=2101:subprocess.run(['./joint',str(p)],check=True)
    fixed,base,old,m=get(p)
    assert len(m)==len(base)==len(old)==len(fixed)==150
    assert (fixed[:,0]==np.arange(1105,1255)).all()
    for label,file in zip(['runs','refined'],info(p)[1:3]):
        expected=json.loads((prev/f'{label}/{p}.json').read_text())['files'][f'{label}/{p}.dat']
        assert sha(file)==expected
    x=fixed[:,3:];a=m['wins'];g=m['games']
    assert (np.diff(a[:,5:,0],axis=0)>=0).all()
    assert ((np.bitwise_count(g)==6)&(g<(1<<45))).all()
    assert (np.bitwise_count(g[:,:,:,None]&x[:,None,None,:])<3).all()
    assert (a[:,:,0]<=1941300).all() and (a[:,:,1]<N).all()
    f=Path(f'scratch/{p}.tmp')
    raw=np.memmap(f,dtype='<u8',shape=(150,12000),mode='r')
    assert raw.nbytes==f.stat().st_size
    assert (np.bitwise_count(raw)==6).all() and raw.max()<1<<45
    for j in range(150):
        v=np.sort(raw[j])
        assert (np.diff(v)>0).all() and not np.isin(x[j],v).any()
        tickets=np.concatenate([base['games'][j,2:3],old['games'][j,:7],g[j]])
        assert (np.diff(np.sort(tickets,axis=-1),axis=-1)>0).all()
        assert np.array_equal(v[np.searchsorted(v,tickets)],tickets)
    del raw
    save(f'runs/{p}.json',dict(p=p,hashes={str(k):sha(k) for k in info(p)+[f]},end=time.time()))
    f.unlink()
    print(p,round(time.time()-t,2),int(time.time()),flush=True)
if __name__=='__main__':
    src=['설계.md','joint','joint.cpp','generate.py',prev/'scratch/search.inc',prev/'scratch/relabel.inc',prev/'hybrid.cpp',cov/'pool.hpp',cov/'common.hpp',cov/'exact.hpp',cov/'draws.tsv']
    save('inputs.json',dict(begin=1797513994,end=1797514594,files={str(k):sha(k) for k in src}))
    run(2101)
    with ThreadPoolExecutor(max_workers=2) as jobs:
        q=group1[1:]+group2
        for i in range(0,len(q),2):list(jobs.map(run,q[i:i+2]))
