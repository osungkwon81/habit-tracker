from pathlib import Path
import gzip, hashlib, json, subprocess, sys
import numpy as np
from search import dtype, HERE, WORK

frozen=json.loads((HERE/'finalists.json').read_text())
ids=frozen['selected']; lead=frozen['primary']; qi=ids.index(lead)
old=HERE.parent/'1001-1253-raw-overlap-20261208'
with gzip.open(old/'rounds.jsonl.gz','rt') as f:
    ref={(x['panel'],x['round']):x for x in map(json.loads,f) if x['arm']=='overlap50'}
with gzip.open(old/'extra-rounds.jsonl.gz','rt') as f:
    ref.update({(x['panel']+2,x['round']):x for x in map(json.loads,f) if x['arm']==1})
draws=[list(map(int,v.split())) for v in (WORK/'draws.tsv').read_text().splitlines()]
grade=np.zeros((6,253,len(ids),3,5),dtype=np.uint8)
rawgrade=np.zeros((6,253,5),dtype=np.uint16)
all4=np.empty((4,253,1001,3,5),dtype=np.uint8)
coverage_input=[];rounds=[];rare=[]
for p in range(6):
    historical=p<4
    amt=1001 if historical else len(ids)
    records=np.memmap(WORK/f'{"all" if historical else "new"}-{p}.out',dtype=dtype,mode='r',shape=(253,amt))
    if historical: all4[p]=records['grades']
    for i in range(253):
        rd=1001+i
        path=WORK/f'{p}-{rd}.bin'
        data=path.read_bytes()
        assert len(data)==8+96000+2*(160+48+10)
        seed=int.from_bytes(data[:8],'big')
        salt=[0,0x37e4ac51,0x6e6f76656c413031,0x6e6f76656c423032,0x5441494C41303031,0x5441494C42303032][p]
        assert seed==(0x145b2+rd*1000003)^salt
        masks=np.frombuffer(data,'>u8',count=12000,offset=8).astype(np.uint64)
        ref0=np.frombuffer(data,'>u2')[-10:]
        assert rd==draws[rd-1][0]
        main=np.uint64(sum(1<<(n-1) for n in draws[rd-1][1:7]));bonus=np.uint64(1<<(draws[rd-1][7]-1))
        matches=np.bitwise_count(masks & main)
        levels=np.select([matches==6,(matches==5)&((masks&bonus)!=0),matches==5,matches==4,matches==3],[1,2,3,4,5],default=0)
        rc=rawgrade[p,i]=np.bincount(levels,minlength=6)[1:]
        current=records[i,ids] if historical else records[i]
        grade[p,i]=current['grades']
        games=masks[current['positions']]
        assert np.array_equal(current[0]['positions'],ref0)
        for j,id in enumerate(ids):
            assert np.array_equal(np.bincount(levels[current[j]['positions']],minlength=6)[1:],grade[p,i,j,2])
            coverage_id=1001 if (p,i,id) in [(0,0,0),(4,252,lead)] else 0
            coverage_input.append(str(coverage_id)+' '+' '.join(map(str,games[j].tolist())))
        assert np.all(grade[p,i,:,0]>=grade[p,i,:,1]) and np.all(grade[p,i,:,1]>=grade[p,i,:,2])
        if historical:
            a=ref[p,rd]
            assert a['finalMasks']==games[0].tolist() and a['raw1to5']==rc.tolist() and a['final1to5']==grade[p,i,0,2].tolist()
        if rc[0] or (historical and np.any(records['grades'][i,1:,2,1])):
            event=dict(round=rd,panel=p,rawFirstRanks=(np.flatnonzero(levels==1)+1).tolist())
            if historical:
                area=all4[p,i,1:]
                event['firstCaseCountsByStage']=(area[:,: ,0]>0).sum(axis=0).tolist()
                event['secondFinalCases']=(np.flatnonzero(area[:,2,1])+1).tolist()
            rare.append(event)
        rounds.append(dict(round=rd,panel=p,seed=seed,through=rd-1,poolHash=hashlib.sha256(data[8:96008]).hexdigest(),
                           raw1to5=rc.tolist(),stages=grade[p,i].tolist(),finalMasks=games.tolist()))

coverage=subprocess.run([WORK/'coverage'],input='\n'.join(coverage_input)+'\n',text=True,capture_output=True,check=True)
fair=np.array(list(map(int,coverage.stdout.split()))).reshape(6,253,len(ids))
for i,row in enumerate(rounds):row['fairCovered']=fair.reshape(-1,len(ids))[i].tolist()
def section(panels,start,end):
    cut=grade[panels,start:end]; raw=rawgrade[panels,start:end]; g=cut[:,:,:,2]
    hit=(g.sum(axis=-1)>0)
    base=hit[:,:,0].astype(int)
    result={}
    for j,key in enumerate(ids):
        diff=(hit[:,:,j].astype(int)-base).mean(axis=0)
        rng=np.random.default_rng(202612082)
        sample=diff[rng.integers(0,len(diff),size=(25000,len(diff)))].mean(axis=1)*100
        result[key]=dict(hits=int(hit[:,:,j].sum()),perPanel=hit[:,:,j].sum(axis=1).tolist(),
                         hitPct=100*hit[:,:,j].mean(),grade1to5=g[:,:,j].sum(axis=(0,1)).tolist(),
                         stageGrade1to5=cut[:,:,j].sum(axis=(0,1)).tolist(),fairPct=100*fair[panels,start:end,j].mean()/8145060,
                         diffPp=100*diff.mean(),ci95=np.quantile(sample,[.025,.975]).tolist())
    return dict(n=len(base)*len(base[0]),raw1to5=raw.sum(axis=(0,1)).tolist(),rawMean=raw.sum(axis=2).mean(),cases=result)

sets=dict(selection=section(slice(0,2),0,170),oldLater=section(slice(0,2),170,253),
          otherOld=section(slice(2,4),0,253),historic=section(slice(0,4),0,253),
          fresh=section(slice(4,6),0,253),freshLater=section(slice(4,6),170,253),
          sixPanels=section(slice(None),0,253))
allgrades=all4[:,:,1:,-1].sum(axis=(0,1))
best=np.max(allgrades>0,axis=0)
rareStats={f'casesWithGrade{x+1}':int((allgrades[:,x]>0).sum()) for x in range(3)}
rareStats['firstCaseCountsByStage']=(all4[:,:,1:,:,0].sum(axis=(0,1))>0).sum(axis=0).tolist()
rareStats['secondCases']=(np.flatnonzero(allgrades[:,1]>0)+1).tolist()
payload=''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rounds).encode()
(HERE/'finalist-rounds.jsonl.gz').write_bytes(gzip.compress(payload,mtime=0))
sources=[HERE/f for f in ['plan.md','Freeze.java','freeze.py','compare.cpp','search.py','report.py','finalists.json',
                         'all-cases.json.gz','historical-grades.u8.gz','finalist-rounds.jsonl.gz']]
sources+=[old/'RawCases.java',old/'rounds.jsonl.gz',old/'extra-rounds.jsonl.gz',HERE.parent/'1001-1253-current-ten-20261207'/'source.zip',
          HERE.parent/'1001-1253-current-ten-20261207'/'coverage.cpp',HERE.parent/'1001-1250-case10-exact-swap-20261207'/'optimizer.cpp']
out=dict(primary=lead,finalists=ids,rounds=[1001,1253],candidateCount=1000,fullHistoricalCandidateBatches=1000*4*253,
         sections=sets,rareStats=rareStats,rareEvents=rare,historicalGradesShape=list(all4.shape),roundsHash=hashlib.sha256(payload).hexdigest(),
         sources={str(f.relative_to(HERE.parent)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sources})
(HERE/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
for section in sets:
    s=sets[section]; print(section,s['n'],[(k,s['cases'][k]['hits'],s['cases'][k]['grade1to5']) for k in [0,lead,301]])
print('rare',rareStats)
