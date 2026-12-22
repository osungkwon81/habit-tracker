import sys,hashlib,zipfile,json,math,time,gzip,subprocess
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
WORK=Path(sys.argv[1])
OLD=HERE.parent/'601-1253-raw260-30min-20261214'
MAN=json.loads((OLD/'run-manifest.json').read_text())['files']
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verified(name):
    p=OLD/name;assert digest(p)==MAN[name],name
    return p
def prepare():
    info=json.loads(verified('inputs.json').read_text())
    folder=HERE.parents[2]/'app/src/main/java/com/habittracker/data/lotto'
    for f,x in info.items():
        if f.endswith('.kt') and f!='BalancedReplay.kt':assert digest(folder/f)==x,f
    with zipfile.ZipFile(verified('source.zip')) as z:
        with (WORK/'draws.tsv').open('xb') as f:f.write(z.read('draws.tsv'))
    assert digest(WORK/'draws.tsv')==info['draws.tsv']
    print('current Kotlin and draws match',time.strftime('%H:%M:%S'),flush=True)
if __name__=='__main__':prepare()
sys.path.insert(0,str(OLD))
from runext import EXT,P,results,WIN,DRAWS,seed_for,num,D,AREAK
from build import BLEND,OPT
def save(tag,**data):
    with (HERE/(tag+'.npz')).open('xb') as f:np.savez_compressed(f,**data)
def ref(tag):
    panel,a,b,_=EXT[tag];r=range(a,b+1)
    prev='early-ref.npz' if tag=='early' else f'ref{panel}.npz'
    return np.load(verified(prev))
if __name__=='__main__':
    for tag,(p,lo,hi,_) in EXT.items():
        v=np.load(verified(tag+'-results.npz'));q=np.load(verified(tag+'-pools.npz'))
        j=v['cases'].tolist().index(27)
        rr=v['rounds'];assert np.array_equal(rr,np.tile(np.arange(lo,hi+1),4))
        assert np.array_equal(results(v['games'][:,j],rr),v['grades'][:,j])
        assert (v['fair'][:,j,2]==AREAK).all()
        assert np.array_equal(v['games'][:,j,2],q['games'][:,27])
        if tag!='learn':
            z=ref(tag)
            assert np.array_equal(results(z['games'],rr),z['grades'])
            assert np.array_equal(q['raw'][:,0].sum(-1),z['raw'])
            assert np.array_equal(z['rounds'],rr)
        with gzip.open(verified(('train' if tag=='learn' else tag if tag=='early' else f'ref{p}')+'-hashes.json.gz')) as f:records=json.load(f)
        assert len(records)==len(rr)
        for i,(panel,r,s,h,_) in enumerate(records):
            assert s==seed_for(panel,r) and rr[i]==r and panel==p+i//(hi-lo+1)
        print('verified',tag,len(rr),flush=True)
