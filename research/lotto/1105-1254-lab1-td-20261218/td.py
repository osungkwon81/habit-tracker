from pathlib import Path
import sys,contextlib
root=Path(__file__).resolve().parent
prev=root.parent/'1105-1254-lab1-xy-20261218'
sys.path.insert(0,str(prev))
with contextlib.chdir(prev):import extra_score as xy
from record import sha,read,save,groups,N,typ,cov,orig,grade,ci,bands,old,pool
from jobs import dataType,mu
import time,subprocess,hashlib,csv,os,math
import numpy as np
from concurrent.futures import ThreadPoolExecutor
baseline=['기존','X-SN01','T-P01-60-6','T-D06-60-6']
out=Path('결과')
start=1797600709
end=start+1800
def table(name,rows):
    with (out/(name+'.csv')).open('x',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(rows)
def init():
    for name in ['state','runs','logs','결과','selection']:Path(name).mkdir()
    doc=read(prev/'검증기록.json')
    assert read(prev/'종료기록.json')['archive']==sha(prev/'검증기록.json')
    assert doc['checks']==97200 and doc['seeds']==groups
    assert groups==[list(range(2101,2172)),list(range(3001,3011))]
    proof={str(f):sha(f) for f in [prev/'검증기록.json',prev/'종료기록.json',prev/'연장/후보확정.json',cov/'draws.tsv',cov/'Freeze.kt','td.py','실험계획.md']}
    save('등록.json',dict(start=start,end=end,when=time.time(),reference=baseline,seeds=groups,rounds=[1105,1254],fixed=['G6 I09-03','R5-F52-6A'],proof=proof))
    for i,seq in enumerate(groups):
        with contextlib.chdir(prev):
            keys=xy.finalists(xy.waitExt());s,x=xy.getnew(keys,i)
            z=x[:,:,[keys.index(k) for k in baseline]]
            y=xy.load('T',i)
            assert (y['basis']['qty']==12000).all()
            for j in (2,3):
                assert ((y['options']['v']==z['v'][:,:,j,None]).all(-1).any(-1)).all()
        refs={}
        for j,p in enumerate(seq):
            name=f'state/{p}.td'
            with open(name,'xb') as fp:z[j].tofile(fp)
            refs[name]=sha(name)
            refs[str(pool/f'state/{p}.in')]=sha(pool/f'state/{p}.in')
            for f in [f'state/{p}.ext',f'state/{p}.ref',f'runs/T/{p}.bin',f'runs/T/{p}.raw']:
                assert sha(prev/f)==doc['files'][f]
                refs[str(prev/f)]=doc['files'][f]
        save(f'state/{i}.json',dict(files=refs))
        print(i,z.shape,s.shape,s.dtype,typ,time.time(),flush=True)
def source(i):
    for f,h in read('등록.json')['proof'].items():assert sha(f)==h,f
    for f,h in read(f'state/{i}.json')['files'].items():assert sha(f)==h,f
    return np.stack([np.fromfile(pool/f'state/{p}.in',old.inp) for p in groups[i]]),np.stack([np.fromfile(f'state/{p}.td',typ).reshape(150,4) for p in groups[i]])
if __name__=='__main__':init()
