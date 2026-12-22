from pathlib import Path
import gzip, hashlib, json, subprocess
import numpy as np
from select_cases import HERE, WORK, read, save

old=HERE.parent/'1001-1253-overlap50-tail1000-20261208'
old_ids=json.loads((old/'summary.json').read_text())['finalists']
with gzip.open(old/'finalist-rounds.jsonl.gz','rt') as f:
    prior={(r['panel'],r['round']):r for r in map(json.loads,f)}
frozen=json.loads((HERE/'finalists.json').read_text())
ids=frozen['ids']; primary=frozen['primary']
controls=[(ids.index(i),old_ids.index(j)) for i,j in [(0,394),(1001,221),(1002,0)]]
salts=[0,0x37e4ac51,0x6e6f76656c413031,0x6e6f76656c423032,
       0x5441494c41303031,0x5441494c42303032,0x513339344e455741,0x513339344e455742]
draws=np.loadtxt(WORK/'draws.tsv',dtype=int)
assert draws.shape==(1253,8) and np.array_equal(draws[:,0],np.arange(1,1254))
grades=np.empty((8,253,len(ids),3,5),dtype=np.uint8)
raw=np.empty((8,253,5),dtype=np.uint16)
rare_by_stage=np.zeros((6,253,1000,3,3),dtype=bool)
coverage_lines=[];rows=[];firsts=[]
for p in range(8):
    archive=read(p) if p<6 else read(p,len(ids))
    if p<6:
        rare_by_stage[p]=archive['grades'][:,1:1001,:,:3]>0
    for i,r in enumerate(range(1001,1254)):
        data=(WORK/f'{p}-{r}.bin').read_bytes()
        seed=int.from_bytes(data[:8],'big')
        assert seed==(0x145b2+r*1000003)^salts[p]
        pool=np.frombuffer(data,'>u8',12000,8).astype(np.uint64)
        main=np.uint64(sum(1<<(int(n)-1) for n in draws[r-1,1:7]))
        bonus=np.uint64(1<<(int(draws[r-1,7])-1))
        hits=np.bitwise_count(pool&main)
        grade=np.select([hits==6,(hits==5)&((pool&bonus)>0),hits==5,hits==4,hits==3],[1,2,3,4,5],default=0)
        raw[p,i]=np.bincount(grade,minlength=6)[1:]
        rec=archive[i,ids] if p<6 else archive[i]
        grades[p,i]=rec['grades']
        games=pool[rec['positions']]
        assert np.all(rec['grades'][:,:-1]>=rec['grades'][:,1:])
        assert np.all(raw[p,i]>=rec['grades'][:,0])
        assert np.array_equal(rec[ids.index(1002)]['positions'],np.frombuffer(data,'>u2')[-10:])
        for j,k in enumerate(ids):
            assert len(set(games[j]))==10
            assert rec['grades'][j,-1].tolist()==np.bincount(grade[rec['positions'][j]],minlength=6)[1:].tolist()
            brute=1001 if (p,r,k) in [(6,1001,primary),(7,1253,0)] else 0
            coverage_lines.append(str(brute)+' '+' '.join(map(str,games[j].tolist())))
        pool_hash=hashlib.sha256(data[8:96008]).hexdigest()
        if p<6:
            ref=prior[p,r]
            assert ref['raw1to5']==raw[p,i].tolist() and ref['poolHash']==pool_hash
            for j,old_j in controls:
                assert games[j].tolist()==ref['finalMasks'][old_j]
                assert rec['grades'][j].tolist()==ref['stages'][old_j]
        if raw[p,i,0]:
            firsts.append(dict(panel=p,round=r,rawRanks=(np.flatnonzero(grade==1)+1).tolist(),
                               stageCases=(rare_by_stage[p,i,:,:,0].sum(axis=0).tolist() if p<6 else None),
                               finalistStages=rec['grades'][:,:,0].tolist()))
        rows.append(dict(panel=p,round=r,through=r-1,seed=seed,poolHash=pool_hash,raw1to5=raw[p,i].tolist(),
                         stages=rec['grades'].tolist(),finalMasks=games.tolist()))

proc=subprocess.run([WORK/'coverage'],input='\n'.join(coverage_lines)+'\n',text=True,capture_output=True,check=True)
covered=np.array([int(s) for s in proc.stdout.split()]).reshape(8,253,len(ids))
assert np.all((covered>0)&(covered<8145060))
for ix,row in enumerate(rows):
    p=row['panel'];r=row['round'];i=r-1001
    row['fairCovered']=covered[p,i].tolist()
    if p<6:
        for j,old_j in controls: assert int(covered[p,i,j])==prior[p,r]['fairCovered'][old_j]
payload=''.join(json.dumps(row,separators=(',',':'))+'\n' for row in rows).encode()
(HERE/'finalist-rounds.jsonl.gz').write_bytes(gzip.compress(payload,mtime=0))

def section(panels,start=0,end=253):
    cut=grades[panels,start:end]
    h=(cut[:,:,:,-1].sum(axis=-1)>0).astype(int)
    rawcut=raw[panels,start:end]
    # Draw is the sampling unit. All seed results for a draw travel together.
    weights=np.random.default_rng(394818).multinomial(end-start,np.full(end-start,1/(end-start)),size=30000)
    models={}
    for j,k in enumerate(ids):
        diff=(h[:,:,j]-h[:,:,0]).mean(axis=0)
        ci=np.quantile((weights@diff)*100/(end-start),[.025,.975])
        models[k]=dict(hits=int(h[:,:,j].sum()),hitPct=100*h[:,:,j].mean(),perPanel=h[:,:,j].sum(axis=1).tolist(),
                       grade1to5=cut[:,:,j,-1].sum(axis=(0,1)).tolist(),stages=cut[:,:,j].sum(axis=(0,1)).tolist(),
                       diffPp=100*diff.mean(),ci95=ci.tolist(),fairPct=100*covered[panels,start:end,j].mean()/8145060)
    return dict(n=h.shape[0]*h.shape[1],independentDraws=end-start,rawMean=rawcut.sum(axis=-1).mean(),
                rawStd=rawcut.sum(axis=-1).std(),raw1to5=rawcut.sum(axis=(0,1)).tolist(),cases=models)

sections=dict(selection=section(slice(0,4),0,170),oldLater=section(slice(0,4),170),
              otherOld=section(slice(4,6)),historical=section(slice(0,6)),new=section(slice(6,8)),
              newLater=section(slice(6,8),170))
any_cases=rare_by_stage.any(axis=(0,1)).sum(axis=0).tolist()
unique_rounds=rare_by_stage.any(axis=(0,2)).sum(axis=0).tolist()
second_events=[]
for p in range(6):
    for i in np.flatnonzero(rare_by_stage[p,:,:,2,1].any(axis=1)):
        second_events.append(dict(panel=p,round=int(i+1001),ids=(np.flatnonzero(rare_by_stage[p,i,:,2,1])+1).tolist()))
positions=read(0)['positions']
distinct=len({np.sort(positions[:,i],axis=-1).tobytes() for i in range(1003)})
assert distinct==1003
inputs=[HERE/name for name in ('plan.md','inputs.py','family.cpp','select_cases.py','report.py','finalists.json',
                               'all-cases.json.gz','historical-grades.u8.gz','finalist-rounds.jsonl.gz')]
inputs += [old/'compare.cpp',old/'Freeze.java',old/'summary.json',old/'finalist-rounds.jsonl.gz',
           HERE.parent/'1001-1253-raw-overlap-20261208'/'RawCases.java',
           HERE.parent/'1001-1253-current-ten-20261207'/'source.zip',
           HERE.parent/'1001-1253-current-ten-20261207'/'coverage.cpp',
           HERE.parent/'1001-1250-case10-exact-swap-20261207'/'optimizer.cpp']
summary=dict(primary=primary,finalists=ids,rounds=[1001,1253],newCandidates=1000,
             historicalCandidateBatches=1518000,historicalShape=[6,253,1003,3,5],
             distinctCandidateAndControlOutputs=distinct,sections=sections,
             rare=dict(byStageCasesWithGrade1to3=any_cases,byStageDistinctRoundsGrade1to3=unique_rounds,
                       firsts=firsts,secondEvents=second_events),
             sources={str(v.relative_to(HERE.parent)):hashlib.sha256(v.read_bytes()).hexdigest() for v in inputs})
save('summary.json',summary)
for name,s in sections.items():
    print(name, s['n'],[(k,s['cases'][k]['hits'],s['cases'][k]['grade1to5']) for k in ids],flush=True)
print('rare',any_cases,unique_rounds,firsts,flush=True)
