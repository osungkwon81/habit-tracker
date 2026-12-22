from pathlib import Path
import contextlib,sys,hashlib,time,json,csv,subprocess
import numpy as np
wd=Path(__file__).resolve().parent
ep=wd.parent/'1105-1254-lab1-ep7-20261218'
sys.path.insert(0,str(ep))
import decision as prior
from decision import sha,read,save,write,N,groups,orig,cov,grade,ci,bands,longest,typ
from concurrent.futures import ThreadPoolExecutor
ref=['기존','E-P7-21','W-F7-A01','W-F7-S10']
result=wd/'결과'
inp=np.dtype([('seed','<u8'),('anchor','<u8',20),('fixed','<i4'),('r','<i4'),('refs',typ,4)])
def original(part):
    check=read('state/'+part+'.json')
    assert check['seq']==groups[int(part=='extra')]
    for file,h in check['files'].items():assert sha(file)==h
    return np.stack([np.fromfile('state/'+str(p)+'.in',inp) for p in check['seq']])
def truth():
    with contextlib.chdir(ep):return prior.gettruth()
def freeze(part,seq):
    with contextlib.chdir(ep):
        keys,idx,stats,proof=prior.compiled('OXW',part)
        s,v,g=prior.arrays('W',part)
    p=idx[:,:,[keys.index(k) for k in ref]]
    x=np.arange(len(seq))[:,None,None],np.arange(150)[None,:,None],p
    buf=np.empty((len(seq),150),inp)
    buf['refs']['g']=g[x];buf['refs']['v']=v[x]
    buf['anchor']=s['x'];buf['fixed']=s['fixed']
    z=read(ep/'결과/기준보존.json')
    for j,name in enumerate(ref):assert np.allclose(buf['refs']['v'][:,:,j].mean((0,1))*100/N,z['items'][name][part]['mean'],atol=1e-10,rtol=0)
    assert len(buf)==len(seq) and list(s['seq'])==seq and inp.itemsize==528
    sources={}
    for i,u in enumerate(seq):
        src=cov/('' if part=='main' else 'extra')/'fixed'/f'{u}.tsv'
        q=np.loadtxt(src,dtype='u8')
        assert np.array_equal(q[:,0],np.arange(1105,1255)) and (q[:,1]==u).all()
        assert np.array_equal(q[:,3:23],buf[i]['anchor']) and np.array_equal(q[:,23:33],buf[i]['refs']['g'][:,0])
        buf[i]['seed']=q[:,2];buf[i]['r']=q[:,0]
        sources[str(src)]=sha(src)
        out=f'state/{u}.in'
        with open(out,'xb') as f:buf[i].tofile(f)
        sources[out]=sha(out)
    save('state/'+part+'.json',dict(seq=seq,files=sources,when=time.time()))
    print(part,len(seq),time.time(),flush=True)
if __name__=='__main__':
    for folder in ['state','runs','결과']:Path(folder).mkdir()
    assert sha(ep/'검증기록.json')==read(ep/'종료기록.json')['archive']
    manifest=read(ep/'검증기록.json')['files']
    for name,h in manifest.items():
        if name.startswith(('state/','runs/','결과/기준보존')) or name.endswith(('.py','.cpp')):assert sha(ep/name)==h,name
    specs=['실험계획.md','source_pool.py',ep/'검증기록.json',ep/'결과/기준보존.json',cov/'draws.tsv']
    save('등록.json',dict(start=1797594396,end=1797596196,reference=ref,groups=groups,hashes={str(f):sha(f) for f in specs}))
    for part,seq in zip(['main','extra'],groups):freeze(part,seq)
