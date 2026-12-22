"""Verify selection traces, then score the fixed sets against historical outcomes."""
import array
import gzip
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from setup import ARCH, PANELS, ROOT, sha

TOTAL=math.comb(45,6)
STAGES=('baseline','oneSwap','converged')

def grades(games,win):
    main=sum(1<<(x-1) for x in win[:6])
    bonus=1<<(win[6]-1)
    counts=[0]*5
    for game in games:
        n=(game&main).bit_count()
        if n>=3:
            rank={6:1,5:(2 if game&bonus else 3),4:4,3:5}[n]
            counts[rank-1]+=1
    return counts

def read_and_verify(work):
    official=json.loads((work/'draws.json').read_text())
    result=[]
    for p in PANELS:
        with gzip.open(ARCH/f'{p}.jsonl.gz','rt') as f:
            previous=[json.loads(s) for s in f]
        records=[]
        for low in range(0,250,25):
            chunk=(work/f'{p}-{low}.out').read_text().splitlines()
            assert len(chunk)==25
            records.extend(chunk)
        with (work/f'{p}.raw').open('rb') as f:
            for i,(old,line,win) in enumerate(zip(previous,records,official,strict=True)):
                numbers=list(map(int,line.split()))
                draw,before,after,count=numbers[:4]
                assert draw==old['draw']==1001+i and len(numbers)==14+3*count
                final=numbers[4:14]
                initial=old['finalMasks'][1]
                games=list(initial)
                pool=array.array('Q')
                pool.fromfile(f,12000)
                available=set(pool)
                assert len(available)==12000 and len(set(games))==10 and set(games)<=available
                cover=before
                first=initial
                first_cover=before
                trace=[]
                for k in range(count):
                    slot,index,gain=numbers[14+3*k:17+3*k]
                    assert 0<=slot<10 and 0<=index<12000 and pool[index] not in games and gain>0
                    games[slot]=pool[index]
                    cover+=gain
                    trace.append(dict(slot=slot,rawIndex=index,mask=pool[index],gain=gain))
                    if k==0:
                        first=list(games)
                        first_cover=cover
                assert cover==after and final==games
                scores=[grades(x,win) for x in (initial,first,final)]
                assert scores[0]==old['final'][1]
                result.append(dict(panel=p,draw=draw,seed=old['seed'],rawHash=old['rawHashes'][1],
                                   winning=win,rawGrades=old['raw'][1],initial=initial,swaps=trace,
                                   final=final,covered=[before,first_cover,after],grades=scores))
            assert f.read(1)==b''
    return result

def stage(rows,index):
    covered=[r['covered'][index] for r in rows]
    counts=[sum(r['grades'][index][j] for r in rows) for j in range(5)]
    hits=[r for r in rows if sum(r['grades'][index])>0]
    return dict(n=len(rows),coveredSum=sum(covered),coveredMean=statistics.mean(covered),
                exactPercent=100*sum(covered)/(TOTAL*len(rows)),coveredMin=min(covered),coveredMax=max(covered),
                hitBatches=len(hits),hitPercent=100*len(hits)/len(rows),
                anySeedWinningDraws=len(set(r['draw'] for r in hits)),grade1to5=counts)

def paired(rows):
    diffs=defaultdict(list)
    transition=Counter()
    for r in rows:
        before=bool(sum(r['grades'][0]))
        after=bool(sum(r['grades'][2]))
        transition[int(before),int(after)]+=1
        diffs[r['draw']].append(int(after)-int(before))
    v=np.array([statistics.mean(d) for d in diffs.values()])
    rng=np.random.default_rng(20261207)
    boots=v[rng.integers(0,len(v),(10000,len(v)))].mean(axis=1)
    return dict(both=transition[1,1],newOnly=transition[0,1],oldOnly=transition[1,0],
                neither=transition[0,0],differencePp=v.mean()*100,
                exploratoryRoundBootstrap95Pp=(np.quantile(boots,[.025,.975])*100).tolist())

def main(work):
    rows=read_and_verify(work)
    archive=ROOT/'batches.jsonl.gz'
    with gzip.GzipFile(str(archive),'wb',mtime=0) as f:
        for r in rows: f.write((json.dumps(r,separators=(',',':'))+'\n').encode())
    old=json.loads((ARCH/'summary.json').read_text())['combined']['cases'][1]
    plan=json.loads((ARCH/'plan.json').read_text())
    groups={}
    for g in ('combined','reference','fresh',*PANELS):
        rs=[r for r in rows if g=='combined' or r['panel'].startswith(g)]
        stats={s:stage(rs,i) for i,s in enumerate(STAGES)}
        stats['paired']=paired(rs)
        groups[g]=stats
    base=groups['combined']['baseline']
    assert base['grade1to5']==old['finalCounts'] and base['hitBatches']==old['hitBatches']
    raw=[sum(r['rawGrades'][j] for r in rows) for j in range(5)]
    assert raw==old['rawCounts']
    steps=[len(r['swaps']) for r in rows]
    improved=sum(r['covered'][0]<r['covered'][2] for r in rows)
    summary=dict(status='complete',drawRange=[1001,1250],drawCount=250,batches=len(rows),outcomes=TOTAL,
                 poolSize=12000,referenceSeeds=plan['referenceSeeds'],freshSeeds=plan['freshSeeds'],
                 inputSha256=(work/'input-sha').read_text(),rowsSha256=sha(archive),
                 priorSourceSha256=sha(ARCH/'source.zip'),optimizerSha256=sha(ROOT/'optimizer.cpp'),
                 sourceHashes={p:sha(ROOT/p) for p in ('pools.cpp','setup.py','plan.md','run.py','report.py')},
                 rawAverage=sum(raw)/len(rows),rawGrade1to5=raw,strictlyImproved=improved,
                 steps=dict(mean=statistics.mean(steps),min=min(steps),max=max(steps),
                            histogram=dict(sorted(Counter(steps).items()))),
                 directEnumeration=dict(draws=[1001,1250],panels=PANELS,setsPerPanel=4),
                 grouped=groups)
    (ROOT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    for k in ('combined','reference','fresh'):
        print(k,json.dumps(groups[k]))
    print(summary['steps'],improved,summary['rawAverage'])

if __name__=='__main__': main(Path(sys.argv[1]))
