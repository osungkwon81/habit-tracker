from collections import Counter
import gzip
import hashlib
import itertools
import json
import math
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parent
LABELS=('균형형 10','균형형 5 + 분산형 5','균등 무작위 10','균형형 5 + 겹침을 함께 줄인 분산형 5')
TOTAL=math.comb(45,6)

def mask(balls):
    return sum(1<<(n-1) for n in balls)

def grade(game,winning,bonus):
    n=(game&winning).bit_count()
    if n==6:return 1
    if n==5:return 2 if game&bonus else 3
    if n==4:return 4
    if n==3:return 5
    return 0

def pct(h,n):
    return round(100*h/n,6)

def enrich(work):
    draws=[list(map(int,line.split())) for line in (work/'draws.tsv').read_text().splitlines()]
    rows=[json.loads(line) for p in work.glob('*.jsonl') for line in p.read_text().splitlines()]
    rows.sort(key=lambda r:(r['seedIndex'],r['round']))
    assert [(r['seedIndex'],r['round']) for r in rows]==list(itertools.product(range(2),range(1001,1254)))
    covers_input=[]
    for r in rows:
        d,s=r['round'],r['seedIndex']
        prefix='|'.join(f'{t}:{",".join(map(str,numbers[:-1]))}:{numbers[-1]}' for t,*numbers in reversed(draws[:d-1]))
        assert r['historySha256']==hashlib.sha256(prefix.encode()).hexdigest() and r['through']==d-1
        counts=Counter(n for numbers in draws[:d-1] for n in numbers[1:7])
        recent=set(n for numbers in draws[d-11:d-1] for n in numbers[1:7])
        expected_gap=[n for n in range(1,46) if n not in recent and counts[n]>0 and
                      32<=2*sum(counts[m]>counts[n] for m in range(1,46))+sum(counts[m]==counts[n] for m in range(1,46))+1<=60]
        assert expected_gap==r['gap']
        seed=(0x145B2+d*1000003)^(0 if s==0 else 0x37e4ac51)
        assert r['seeds']==[seed,seed^0x5ed1a7c95,seed^0x65bc218fa]
        assert r['portfolios'][0][:5]==r['portfolios'][1][:5]==r['portfolios'][3][:5]
        winning=mask(draws[d-1][1:7])
        bonus=mask(draws[d-1][7:])
        r['winning']=draws[d-1][1:]
        grades=[]
        for ten in r['portfolios']:
            assert len(ten)==len(set(ten))==10 and all(0<m<(1<<45) and m.bit_count()==6 for m in ten)
            grades.append([grade(g,winning,bonus) for g in ten])
            covers_input.append(' '.join(map(str,(d,*ten))))
        r['ranks']=grades
    run=subprocess.run([work/'coverage'],input='\n'.join(covers_input)+'\n',capture_output=True,text=True,check=True)
    covered=list(map(int,run.stdout.split()))
    assert len(covered)==4*len(rows) and all(194130<=n<=10*194130 for n in covered)
    for i,r in enumerate(rows):r['covered']=covered[4*i:4*i+4]
    return rows

def summary(rows):
    out=[]
    hit_matrix=[]
    for i,name in enumerate(LABELS):
        ranks=[r['ranks'][i] for r in rows]
        games=[n for ten in ranks for n in ten]
        hits=[bool(any(batch)) for batch in ranks]
        hit_matrix.append(np.array(hits,dtype=int))
        covers=[r['covered'][i] for r in rows]
        out.append(dict(label=name,rounds=len(rows),games=len(games),hits=sum(hits),rate=pct(sum(hits),len(rows)),
                      grade5to1=[games.count(n) for n in (5,4,3,2,1)],coveredOutcomes=sum(covers),
                      exactCoveragePercent=pct(sum(covers),TOTAL*len(rows)),
                      firstFiveHits=sum(any(ten[:5]) for ten in ranks),
                      extraHitRoundsFromLastFive=sum(not any(ten[:5]) and any(ten[5:]) for ten in ranks)))
    # All six paired contrasts are reported. Resample draws together within a single seed.
    rng=np.random.default_rng(20261207)
    indices=rng.integers(0,len(rows),size=(16000,len(rows)))
    pairs=[]
    for i,j in itertools.combinations(range(4),2):
        v=hit_matrix[i]-hit_matrix[j]
        a=int(sum(v==1));b=int(sum(v==-1))
        diff=v[indices].mean(axis=1)*100
        interval=lambda alpha:np.quantile(diff,[alpha/2,1-alpha/2]).round(3).tolist()
        pval=min(1,2*sum(math.comb(a+b,k) for k in range(min(a,b)+1))/2**(a+b))
        pairs.append(dict(arms=[i,j],firstOnly=a,secondOnly=b,differencePp=100*(a-b)/len(rows),
                          paired95=interval(.05),simultaneous95Bonferroni=interval(.05/6),
                          pairedExactMcNemarP=pval,pairedPBonferroni=min(1,pval*6)))
    diag=[]
    for i in range(2):
        raw,top,uniform=(statistics.mean(r['rawTopUniformHits'][i][j] for r in rows) for j in range(3))
        diag.append(dict(strategy=['균형형','분산형'][i],rawHitMean=raw,top260HitMean=top,
                         samePoolRandom260HitExpectedMean=raw*260/12000,uniformRawHitMean=uniform))
    return dict(arms=out,paired=pairs,pools=diag)

def main(work):
    rows=enrich(work)
    gr={}
    for s in range(2):
        gr[str(s)]={}
        for a,b in ((1001,1253),(1001,1200),(1201,1253),(1235,1253)):
            group=[r for r in rows if r['seedIndex']==s and a<=r['round']<=b]
            gr[str(s)][f'{a}-{b}']=summary(group)
    (ROOT/'rounds.jsonl.gz').parent.mkdir(exist_ok=True)
    with gzip.GzipFile(str(ROOT/'rounds.jsonl.gz'),'xb',mtime=0) as f:
        for row in rows:f.write((json.dumps(row,separators=(',',':'))+'\n').encode())
    shutil.copyfile(work/'source.zip',ROOT/'source.zip')
    sources=json.loads((work/'manifest.json').read_text())
    sources.update(archiveSha256=hashlib.sha256((ROOT/'source.zip').read_bytes()).hexdigest(),
                   roundsSha256=hashlib.sha256((ROOT/'rounds.jsonl.gz').read_bytes()).hexdigest(),
                   reportSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with (ROOT/'summary.json').open('x') as f:json.dump(dict(status='complete',denominator=TOTAL,metadata=sources,panels=gr),f,indent=2,ensure_ascii=False)
    for s,groups in gr.items():
        for k,v in groups.items():
            print(s,k,[(x['hits'],x['grade5to1'],x['exactCoveragePercent'],x['extraHitRoundsFromLastFive']) for x in v['arms']])
        print('diagnostics',groups['1001-1253']['pools'])
        print('paired',[(x['arms'],x['firstOnly'],x['secondOnly'],x['simultaneous95Bonferroni']) for x in groups['1001-1253']['paired']])
if __name__=='__main__':main(Path(sys.argv[1]))
