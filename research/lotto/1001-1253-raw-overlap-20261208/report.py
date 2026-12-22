from pathlib import Path
import gzip, hashlib, json, sys
import numpy as np

here=Path(__file__).resolve().parent
work=Path(sys.argv[1])
names=['original','uniform25','overlap25','uniform50','overlap50','uniform100']
prior=here.parent/'1001-1253-three-lab-cases-20261207'/'rounds.jsonl.gz'
with gzip.open(prior,'rt') as f: previous={(r['round'],r['panel']):r for r in map(json.loads,f)}
rows=[]
for panel in range(2):
    lines=(work/f'results-{panel}.txt').read_text().splitlines()
    assert len(lines)==253*6
    for i,line in enumerate(lines):
        v=line.split()
        r,p,a,c=map(int,v[:4])
        assert (r,p,a)==(1001+i//6,panel,i%6) and len(v)==(28 if (r-1001)%21==0 else 24)
        raw=list(map(int,v[4:9])); final=list(map(int,v[9:14])); ten=list(map(int,v[14:24]))
        assert all(x>=y>=0 for x,y in zip(raw,final))
        old=previous[r,p]
        if a==0:
            assert old['portfolios']['lab']==ten and old['covered']['lab']==c and old['rawWinners']==sum(raw)
            assert final==[old['grades']['lab'].count(grade) for grade in range(1,6)]
        if a==0: poolfile=(work/f'{p}-{r}.dat').read_bytes()
        armdata=memoryview(poolfile)[a*12010*8:(a+1)*12010*8]
        row=dict(round=r,through=r-1,panel=p,seed=old['seed'],historyHash=old['historyHash'],arm=names[a],
                 rawHash=hashlib.sha256(armdata[80:]).hexdigest(),raw1to5=raw,final1to5=final,
                 finalMasks=ten,finalCovered=c)
        if len(v)==28:
            row['exact']=dict(low4=int(v[24]),upper=int(v[25]),q10=int(v[26]),sd=float(v[27]))
        rows.append(row)

def summarize(group,arm):
    subset=[r for r in group if r['arm']==arm]
    raw=np.array([r['raw1to5'] for r in subset])
    final=np.array([r['final1to5'] for r in subset])
    total=raw.sum(axis=1)
    exc=[r['exact'] for r in subset if 'exact' in r]
    hits=final.sum(axis=1)>0
    return dict(batches=len(subset),rawMean=float(total.mean()),rawSD=float(total.std()),
        rawQ10=int(np.quantile(total,.1,method='inverted_cdf')),rawLow4=int((raw[:,3]<=2).sum()),
        rawUpperHits=int((raw[:,:3].sum(axis=1)>0).sum()),raw1to5=raw.sum(axis=0).tolist(),
        finalHits=int(hits.sum()),finalHitsBySeed=[sum(int(hit) for r,hit in zip(subset,hits) if r['panel']==p) for p in range(2)],
        finalPct=100*float(hits.mean()),final1to5=final.sum(axis=0).tolist(),
        finalFairPct=float(np.mean([r['finalCovered'] for r in subset]))*100/8145060,
        exact=dict(pools=len(exc),low4Pct=float(np.mean([x['low4'] for x in exc]))*100/8145060,
                   upperPct=float(np.mean([x['upper'] for x in exc]))*100/8145060,
                   q10Mean=float(np.mean([x['q10'] for x in exc])),sdMean=float(np.mean([x['sd'] for x in exc]))))

sections={}
for name,start,end in [('selection',1001,1170),('later',1171,1253),('all',1001,1253)]:
    group=[r for r in rows if start<=r['round']<=end]
    sections[name]={a:summarize(group,a) for a in names}
def eligible(item,base):
    return (item['low4Pct']<base['low4Pct'] and item['upperPct']>base['upperPct']
            and item['q10Mean']>base['q10Mean'])
early=sections['selection']
candidates=[a for a in names[1:-1] if eligible(early[a]['exact'],early['original']['exact'])]
winner=max(candidates,key=lambda a:early[a]['finalHits']) if candidates else None
bykey={(r['round'],r['panel'],r['arm']):r for r in rows}
def paired(arm,control):
    differences=[]
    for rd in range(1171,1254):
        differences.append(np.mean([int(any(bykey[rd,p,arm]['final1to5']))-int(any(bykey[rd,p,control]['final1to5'])) for p in range(2)]))
    diffs=np.array(differences)
    rng=np.random.default_rng(2026120801)
    samples=diffs[rng.integers(0,len(diffs),size=(30000,len(diffs)))].mean(axis=1)*100
    return dict(diffPp=100*diffs.mean(),ci95=np.quantile(samples,[.025,.975]).tolist())
sources=[here/'plan.md',here/'run.py',here/'RawCases.java',here/'evaluate.cpp',here/'report.py',
         here.parent/'1001-1250-case10-exact-swap-20261207'/'optimizer.cpp',
         here.parent/'1001-1253-current-ten-20261207'/'source.zip',prior]
summary=dict(arms=names,stats=sections,eligible=candidates,selected=winner,
             pairedLater={a:paired(winner,a) for a in ['original','uniform100']} if winner else {},
             drawsHash=hashlib.sha256((work/'draws.tsv').read_bytes()).hexdigest(),
             sources={str(f.relative_to(here.parent)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sources})
payload=''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows).encode()
summary['rowsHash']=hashlib.sha256(payload).hexdigest()
(here/'rounds.jsonl.gz').write_bytes(gzip.compress(payload,mtime=0))
(here/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print('choice',winner,'candidates',candidates,'later',summary['pairedLater'])
for a in names:
    m=sections['all'][a]
    print(a, [sections[x][a]['finalHits'] for x in ['selection','later','all']],m['exact'],
          'avg',m['rawMean'],'q10',m['rawQ10'],'raw45',m['rawLow4'],m['rawUpperHits'],'grades',m['final1to5'])
