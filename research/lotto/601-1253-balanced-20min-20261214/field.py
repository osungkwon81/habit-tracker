from compare import IDS, SLICES
from screen import HERE, WORK, OUT, evaluate, counts, write_json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import gzip, subprocess, sys, hashlib, json, time
import numpy as np

others=[i for i in range(1,385) if i not in IDS]
def prepare():
    source=(HERE/'balanced.cpp').read_text()
    start=source.index('            int32_t numerator=')
    stop=source.index('            out.write(reinterpret_cast<const char*>(games.data()),80);')
    text=source[:start]+'            int32_t numerator=0;\n'+source[stop:]
    (WORK/'remaining.cpp').write_text(text)
    subprocess.run(['clang++','-O3','-std=c++17','-I',HERE,WORK/'remaining.cpp','-o',WORK/'remaining'],check=True)
def fill(p):
    out=WORK/f'missing-{p}.out'
    assert not out.exists()
    subprocess.run([WORK/'remaining',WORK,str(p),'1001','1253',','.join(map(str,others)),out],check=True)
    rows=np.fromfile(out,OUT).reshape(253,len(others))
    return rows['games']
def evaluate_panel(tag):
    panels,a,b=SLICES[tag]
    assert a==1001 and b==1253
    start=time.monotonic()
    selected=np.load(HERE/f'{tag}.npz')
    assert selected['methods'].tolist()==IDS and selected['panels'].tolist()==panels
    observed=np.empty((4,253,389,10),dtype='u1')
    observed[:,:,IDS]=selected['grades']
    hashes=[]
    with ThreadPoolExecutor(max_workers=2) as e:
        for i,other in enumerate(e.map(fill,panels)):
            games=np.empty((253,389,10),dtype='u8')
            games[:,IDS]=selected['games'][i]
            games[:,others]=other
            observed[i]=evaluate(games[None,...],a,b)[0]
            assert np.array_equal(observed[i][:,IDS],selected['grades'][i])
            by_id=np.sort(games,axis=2).transpose((1,0,2))
            hashes.append([hashlib.sha256(row.tobytes()).hexdigest() for row in by_id])
    result=HERE/f'{tag}-field.npz'
    np.savez_compressed(result,grades=observed,hashes=np.array(hashes,dtype='S64'),panels=panels)
    print(tag, 'remaining',len(others),'rules',len(panels)*253,'batches each',round(time.monotonic()-start,1),flush=True)

def report():
    records=[np.load(HERE/f'fresh{k}-field.npz') for k in (1,2,3)]
    g=np.concatenate([r['grades'] for r in records])
    outputs=np.concatenate([r['hashes'] for r in records])
    distinct=len({outputs[:,i].tobytes() for i in range(385)})
    h=(g>0).any(axis=-1).astype(np.int16)
    by_seed=h.sum(axis=1)
    grades=counts(g).sum(axis=(0,1))
    totals=h.sum(axis=(0,1))
    ranking=sorted(range(1,385),key=lambda i:(-int(totals[i]),-int(grades[i,:4].sum()),i))
    lead=ranking[0]
    d=(h[:,:,1:385]-h[:,:,[0]]).mean(axis=0)
    rng=np.random.default_rng(2026121409)
    sign=rng.choice([-1.,1.],size=(20000,253))
    null=(sign@d).max(axis=1)/253
    maximum=(totals[lead]-totals[0])/3036
    sensitivity=(int((null>=maximum-1e-12).sum())+1)/(1+len(null))
    def stats(i):
        return dict(id=i,hits=int(totals[i]),pct=float(100*totals[i]/3036),grade1to5=grades[i].tolist(),
            seedHits=by_seed[:,i].tolist(),seedWins=int((by_seed[:,i]>by_seed[:,0]).sum()),
            seedLosses=int((by_seed[:,i]<by_seed[:,0]).sum()),
            byWindow=[int(h[:,lo:hi,i].sum()) for lo,hi in [(0,100),(100,200),(200,253)]])
    summary=dict(empirical=lead,baseline=stats(0),distinctIncludingBaseline=distinct,
                nBetter=int((totals[1:385]>totals[0]).sum()),ties=int((totals[1:385]==totals[0]).sum()),
                gainPp=maximum*100,signFlipMaxP=sensitivity,permutation95Pp=float(np.quantile(null,.95))*100,
                top=[stats(i) for i in ranking[:10]],independentDraws=253)
    write_json('field-summary.json',summary)
    payload=json.dumps([stats(i) for i in ranking]+[stats(i) for i in [0,385,386,387,388]],separators=(',',':')).encode()
    (HERE/'field-results.json.gz').write_bytes(gzip.compress(payload,mtime=0))
    print('Field:',lead,stats(lead),summary['nBetter'],sensitivity,flush=True)
if __name__=='__main__':
    if sys.argv[2]=='fresh1': prepare()
    if sys.argv[2]=='report':report()
    else:evaluate_panel(sys.argv[2])
