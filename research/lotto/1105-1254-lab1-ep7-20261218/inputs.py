from pathlib import Path
import sys,time,contextlib,subprocess,hashlib,json
import numpy as np
here=Path(__file__).resolve().parent
old=here.parent/'1105-1254-lab1-l7273-20261218'
sys.path.insert(0,str(old))
import rank as prev
from rank import sha,save,read,write,groups,typ,N,cov,orig
from evaluate import grade,critical,ci,bands,longest
base=['기존','L72','L73','E-P7-02','E-P7-21']
dst=Path('결과')
def archived(part):
    with contextlib.chdir(old):
        keys0,sel,r,proof=prev.compiled('OABCDE',part)
        s,v,g=prev.stages('E',part)
    p=sel[:,:,[keys0.index(a) for a in base]]
    seq=s['seq'];x=s['x']
    coords=np.arange(len(seq))[:,None,None],np.arange(150)[None,:,None],p
    a=v[coords];b=g[coords]
    assert (a[:,:,3:5]>=a[:,:,1:2]).all()
    return seq,x,s['fixed'],np.concatenate([a,v[:,:,2:]],axis=2),np.concatenate([b,g[:,:,2:]],axis=2)
def register(part):
    seq,x,y,v,g=archived(part)
    src={}
    assert len(seq)*150==len(x)*150
    for i,k in enumerate(seq):
        r=np.empty(150,np.dtype([('g','<u8',(3,10)),('v','<i4',(3,2))]))
        r['g']=g[i][:,[5,4,3]]
        r['v']=v[i][:,[5,4,3]]
        f=f'state/{k}.ref'
        with open(f,'xb') as z:r.tofile(z)
        src[f]=sha(f)
    q=v[:,:,:5].mean((0,1))*100/N
    assert np.allclose(q[3:5],[read(old/'결과'/(('' if part=='main' else '추가')+'요약.json'))['data'][k]['mean'] for k in base[3:]],rtol=0,atol=1e-10)
    print(part,q,len(seq),time.time(),flush=True)
    save('state/'+part+'.json',dict(seq=seq,sources=src))
if __name__=='__main__':
    for f in ['state','runs','runs/X','runs/W','결과']:Path(f).mkdir()
    manifest=read(old/'검증기록.json')
    for key,h in manifest['files'].items():
        if key.startswith(('state/','runs/','결과/요약','결과/추가요약')) or key.endswith(('.py','.hpp','.cpp')):assert sha(old/key)==h,key
    save('등록.json',dict(start=1797591578,end=1797593378,groups=groups,inputs={str(f):sha(f) for f in ['실험계획.md','inputs.py',old/'검증기록.json',cov/'draws.tsv',old/'결과/선발확정.json']}))
    register('main');register('extra')
