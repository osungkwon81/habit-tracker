import sys,os,contextlib,json,hashlib,csv,time,subprocess,itertools,math
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
here=Path(__file__).resolve().parent
pool=here.parent/'1105-1254-lab1-pool-20261218'
sys.path.insert(0,str(pool))
import output_pool as old
from output_pool import sha,read,save,groups,N,typ,cov,orig,grade,ci,bands
base=['기존','W-F7-S10','X-SN10','X-SN01']
out=Path('결과')
def table(name,records):
    with (out/(name+'.csv')).open('x',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(records)
def freeze(i):
    suffix=['main','extra'][i];seq=groups[i]
    with contextlib.chdir(pool):
        plan=old.frozen();x,data,lut,_=old.combined(suffix)
        h=old.selected_h(suffix,lut,old.ref+['X-SN10','X-SN01','X-SN02'])
        ind=np.arange(len(seq))[:,None,None],np.arange(150)[None,:,None],h[:,:,[0,3,4,5,6]]
        old4=data[ind]
        assert np.array_equal(old4['g'][:,:,0],x['refs']['g'][:,:,0])
        assert np.array_equal(old4['g'][:,:,1],x['refs']['g'][:,:,3])
        for k,m in enumerate(base):
            assert np.allclose(old4['v'][:,:,k].mean((0,1))*100/N,old.summary(suffix)['details'][m]['mean'],rtol=0,atol=1e-9)
        del data
    keep={}
    for j,u in enumerate(seq):
        name=f'state/{u}.ref'
        with open(name,'xb') as f:old4[j].tofile(f)
        src=pool/f'state/{u}.in'
        assert sha(src)==manifest['files'][f'state/{u}.in']
        keep[name]=sha(name);keep[str(src)]=sha(src)
        for tag in old.order:
            key=f'runs/{tag}/{u}.bin'
            assert sha(pool/key)==manifest['files'][key]
        for src in [cov/('extra' if i else '')/f'fixed/{u}.tsv',here.parent/f'1105-1254-lab1-ep7-20261218/state/{u}.ref',here.parent/f'1105-1254-lab1-sf-20261217/runs/{u}.in',here.parent/f'1105-1254-lab1-sf-20261217/runs/{u}.dat']:keep[str(src)]=sha(src)
    save('state/'+suffix+'.json',dict(files=keep,seq=seq))
    print(suffix,len(seq),time.time(),flush=True)
def source(i):
    a=read('state/'+['main','extra'][i]+'.json')
    assert a['seq']==groups[i]
    for file,h in a['files'].items():assert sha(file)==h
    return np.stack([np.fromfile(pool/f'state/{k}.in',old.inp) for k in a['seq']]),np.stack([np.fromfile(f'state/{k}.ref',typ).reshape(150,5) for k in a['seq']])
if __name__=='__main__':
    for f in ['state','runs','logs','결과']:Path(f).mkdir()
    manifest=read(pool/'검증기록.json')
    assert read(pool/'종료기록.json')['archive']==sha(pool/'검증기록.json')
    files=['실험계획.md','record.py',pool/'검증기록.json',pool/'결과/후보보존.json',pool/'결과/선발확정.json',pool/'결과/원본편차점검.json',cov/'draws.tsv',cov/'Freeze.kt']
    save('등록.json',dict(start=1797596616,end=1797598416,base=base,seeds=groups,hashes={str(f):sha(f) for f in files}))
    for i in range(2):freeze(i)
