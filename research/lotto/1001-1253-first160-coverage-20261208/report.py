import gzip, hashlib, json, math, subprocess
import numpy as np
from run import here, work, previous, names, records

def totals(x):
    return x.sum(axis=(0,1))

frozen=json.loads((here/'selection.json').read_text())
lead=names.index(frozen['primary'])
previous_ids=json.loads((previous/'summary.json').read_text())['finalists']
with gzip.open(previous/'finalist-rounds.jsonl.gz','rt') as f:
    history={(r['panel'],r['round']):r for r in map(json.loads,f)}
data=np.stack([records(p) for p in range(10)])
g=data['grades']
assert np.all(g[:,:,:,:-1]>=g[:,:,:,1:])
raw=np.zeros((10,253,5),dtype=int)
coverage_lines=[];raw_first=[]
draws=np.loadtxt(work/'draws.tsv',dtype=int)
assert np.array_equal(draws[:,0],np.arange(1,1254))
new_salts=[0x46313630434F5631,0x46313630434F5632]
for p in range(10):
    for i,r in enumerate(range(1001,1254)):
        buf=(work/f'{p}-{r}.bin').read_bytes()
        seed=int.from_bytes(buf[:8],'big')
        masks=np.frombuffer(buf,'>u8',12000,8).astype(np.uint64)
        main=np.uint64(sum(1<<(int(n)-1) for n in draws[r-1,1:7]))
        bonus=np.uint64(1<<(int(draws[r-1,7])-1))
        hits=np.bitwise_count(masks&main)
        grades=np.select([hits==6,(hits==5)&((masks&bonus)>0),hits==5,hits==4,hits==3],[1,2,3,4,5],default=0)
        raw[p,i]=np.bincount(grades,minlength=6)[1:]
        picked=data[p,i]['positions']
        if p<8:
            ref=history[p,r]
            assert seed==ref['seed'] and ref['raw1to5']==raw[p,i].tolist()
            for col,old in [(6,818),(7,1001)]:
                j=previous_ids.index(old)
                assert ref['stages'][j]==g[p,i,col].tolist()
                assert masks[picked[col]].tolist()==ref['finalMasks'][j]
        else:
            assert seed==(0x145b2+r*1000003)^new_salts[p-8]
        for j,idx in enumerate(picked):
            assert len(set(idx))==10 and g[p,i,j,-1].tolist()==np.bincount(grades[idx],minlength=6)[1:].tolist()
            if p>=8:
                exhaustive=1001 if (p,r,j) in [(8,1001,lead),(9,1253,6)] else 0
                coverage_lines.append(str(exhaustive)+' '+' '.join(map(str,masks[idx].tolist())))
        if raw[p,i,0]:
            raw_first.append(dict(panel=p,round=r,rank=(np.flatnonzero(grades==1)+1).tolist(),stages=g[p,i,:,:,0].tolist()))
proc=subprocess.run([work/'exact'],input='\n'.join(coverage_lines)+'\n',capture_output=True,text=True,check=True)
fair=np.array(list(map(int,proc.stdout.split()))).reshape(2,253,len(names))
assert np.all((fair>0)&(fair<=math.comb(45,6)))
def describe(panels,start,stop=253):
    stage=g[panels,start:stop]
    h=(stage.sum(axis=-1)>0)
    upper=(stage[:,:,:,:,:4].sum(axis=-1)>0)
    hits=totals(h)
    count=h.shape[0]*h.shape[1]
    results={}
    for j,name in enumerate(names):
        stages=totals(stage[:,:,j])
        results[name]=dict(hitBatches=hits[j].tolist(),hitPct=(100*hits[j]/count).tolist(),
                           meanGames=stages.sum(axis=-1).__truediv__(count).tolist(),grade1to5=stages.tolist(),
                           upper4HitBatches=totals(upper[:,:,j]).tolist(),panelStageHits=h[:,:,j].sum(axis=1).tolist(),
                           conditional10pct=100*hits[j,2]/hits[j,0],
                           ticketsRetainedPct=100*stages[2].sum()/stages[0].sum())
    rng=np.random.default_rng(16020261208)
    weights=rng.multinomial(stop-start,np.full(stop-start,1/(stop-start)),size=30000)
    comparison={}
    for j in [6,7,8]:
        diffs=(h[:,:,lead].astype(int)-h[:,:,j].astype(int)).mean(axis=0)
        ci=np.quantile(100*(weights@diffs)/(stop-start),[.025,.975],axis=0).T
        gain=h[:,:,lead,0]&~h[:,:,j,0];loss=h[:,:,j,0]&~h[:,:,lead,0]
        comparison[names[j]]=dict(pp=(100*diffs.mean(axis=0)).tolist(),ci95=ci.tolist(),
                                  gain160=int(gain.sum()),gain160Also10=int((gain&h[:,:,lead,2]).sum()),
                                  lost160=int(loss.sum()),lost160Also10=int((loss&h[:,:,j,2]).sum()))
    rawcut=raw[panels,start:stop]
    return dict(n=count,rounds=stop-start,raw1to5=totals(rawcut).tolist(),rawMean=rawcut.sum(axis=-1).mean(),
                models=results,primaryComparisons=comparison)

sections=dict(selection=describe(slice(0,4),0,170),later=describe(slice(0,4),170),
              otherOld=describe(slice(4,8),0),old=describe(slice(0,8),0),
              new=describe(slice(8,10),0),newLater=describe(slice(8,10),170))
for j,name in enumerate(names):
    sections['new']['models'][name]['fairFinalPct']=fair[:,:,j].mean()*100/math.comb(45,6)
for r in raw_first: r['stageOrder']=names
with gzip.GzipFile(filename=str(here/'rounds.bin.gz'),mode='wb',mtime=0) as f:
    f.write(data.tobytes())
sources=[here/k for k in ('plan.md','freeze_inputs.py','first160.cpp','run.py','report.py','selection.json','rounds.bin.gz')]
sources.extend([previous/'family.cpp',previous/'summary.json',previous/'finalist-rounds.jsonl.gz',
    here.parent/'1001-1253-overlap50-tail1000-20261208'/'compare.cpp',
    here.parent/'1001-1253-overlap50-tail1000-20261208'/'Freeze.java',
    here.parent/'1001-1253-raw-overlap-20261208'/'RawCases.java',
    here.parent/'1001-1253-current-ten-20261207'/'source.zip',
    here.parent/'1001-1253-current-ten-20261207'/'coverage.cpp',
    here.parent/'1001-1250-case10-exact-swap-20261207'/'optimizer.cpp'])
out=dict(primary=names[lead],models=names,sections=sections,rawFirstEvents=raw_first,
         archiveFormat='10 panels x rounds 1001-1253 x 9 model order. Per record 3 x 5 uint8 for stages 160,48,10 and grades 1..5; then ten little-endian uint16 rank offsets.',
         sources={str(f.relative_to(here.parent)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sources})
(here/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
for section,s in sections.items():
    print(section,s['n'],[(k,v['hitBatches']) for k,v in s['models'].items()])
print('New seed comparison',sections['new']['primaryComparisons'])
