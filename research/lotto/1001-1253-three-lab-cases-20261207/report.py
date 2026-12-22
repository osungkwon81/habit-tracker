"""Grade frozen portfolios; all six selections have already been written without access to the answers."""
from collections import Counter
from pathlib import Path
import gzip
import hashlib
import json
import random
import struct
import sys
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
PREV = HERE.parent/'1001-1253-current-ten-20261207'
DEN = 8145060
ARMS = ['balanced','random','lab','simple','complement','rejected','permuted']
COMPARISONS = [('complement', x) for x in ['balanced','lab','random','simple']] + [('permuted','lab'),('rejected','lab')]

def digest(data):
    return hashlib.sha256(data).hexdigest()

def mask(numbers):
    return sum(1 << (n-1) for n in numbers)

def numbers(game):
    return [i+1 for i in range(45) if game & (1 << i)]

def prize(game, draw, bonus):
    hits=(game & draw).bit_count()
    if hits < 3: return 0
    if hits == 5: return 2 if game & bonus else 3
    return {3:5,4:4,6:1}[hits]

def quantiles(samples, lo, hi):
    return np.quantile(samples,[lo,hi]).tolist()

def main(work):
    from_archive={}
    with gzip.open(PREV/'rounds.jsonl.gz','rt') as f:
        for item in map(json.loads,f): from_archive[item['round'],item['seedIndex']]=item
    with zipfile.ZipFile(PREV/'source.zip') as frozen:
        draws={row[0]:row[1:] for line in frozen.read('draws.tsv').decode().splitlines()
               if (row:=list(map(int,line.split())))}
    assert len(from_archive)==506 and len(draws)==1253
    rows={}
    for p in range(2):
        for line in (work/f'selection-{p}.txt').read_text().splitlines():
            panel,round_no,first_cover,*data=map(int,line.split())
            assert p==panel and (round_no,p) not in rows and len(data)==66
            previous=from_archive[round_no,p]
            assert previous['through']==round_no-1 and draws[round_no]==previous['winning']
            assert previous['seeds'][0]==((0x145b2+round_no*1000003) ^ (0 if p==0 else 0x37e4ac51))
            win=mask(draws[round_no][:6]); bonus=mask(draws[round_no][6:])
            portfolios={name:data[11*i+1:11*i+11] for i,name in enumerate(ARMS[:6])}
            covered={name:data[11*i] for i,name in enumerate(ARMS[:6])}
            balanced=portfolios['balanced']; lab=portfolios['lab']; rejected=portfolios['rejected']
            assert balanced==previous['portfolios'][0] and portfolios['random']==previous['portfolios'][2]
            assert covered['balanced']==previous['covered'][0] and covered['random']==previous['covered'][2]
            assert portfolios['complement'][:5]==balanced[:5]==portfolios['simple'][:5]
            binary=(work/f'{p}-{round_no}.bin').read_bytes()
            fixed,*remaining=struct.unpack('>12010Q',binary)
            assert [fixed,*remaining[:9]]==lab
            raw=set(remaining[9:])
            assert len(raw)==12000 and set(lab+rejected+portfolios['complement'][5:]) <= raw
            assert not set(lab).intersection(rejected)
            table=list(range(45))
            random.Random(0x5045524D31 ^ round_no*1000003).shuffle(table)
            mapped=[sum(1<<table[n-1] for n in numbers(g)) for g in lab]
            portfolios['permuted']=mapped
            covered['permuted']=covered['lab']
            for i in range(10):
                for j in range(i):
                    assert (lab[i]&lab[j]).bit_count()==(mapped[i]&mapped[j]).bit_count()
            for games in portfolios.values():
                assert len(games)==len(set(games))==10 and all(g.bit_count()==6 and 0<g<(1<<45) for g in games)
            grades={a:[prize(g,win,bonus) for g in games] for a,games in portfolios.items()}
            assert grades['balanced']==previous['ranks'][0] and grades['random']==previous['ranks'][2]
            rows[round_no,p]=dict(round=round_no, panel=p, seed=previous['seeds'][0], through=round_no-1,
                historyHash=previous['historySha256'], poolFileSha256=digest(binary), portfolios=portfolios,
                covered=covered, firstFiveCovered=first_cover, grades=grades, rawWinners=sum((g & win).bit_count()>=3 for g in raw),
                firstFiveHit=any(grades['balanced'][:5]), matching=dict(
                    sumError=[abs(sum(numbers(a))-sum(numbers(b))) for a,b in zip(lab,rejected)],
                    oddError=[abs((a&0x155555555555).bit_count()-(b&0x155555555555).bit_count()) for a,b in zip(lab,rejected)],
                    overlapError=[abs((lab[i]&lab[j]).bit_count()-(rejected[i]&rejected[j]).bit_count())
                                  for i in range(10) for j in range(i)]))
    rounds=list(range(1001,1254))
    assert set(rows)=={(r,p) for r in rounds for p in range(2)}
    ordered=[rows[k] for k in sorted(rows)]
    arm_stats={}
    hits={}
    for arm in ARMS:
        hit=np.array([[int(any(rows[r,p]['grades'][arm])) for p in range(2)] for r in rounds])
        hits[arm]=hit
        prizes=Counter(g for row in ordered for g in row['grades'][arm] if g)
        arm_stats[arm]=dict(hitBySeed=hit.sum(axis=0).tolist(),hitBatches=int(hit.sum()),hitPct=100*hit.mean(),
            grade5to1=[prizes[i] for i in range(5,0,-1)],fairPct=100*sum(row['covered'][arm] for row in ordered)/(len(ordered)*DEN))
    prefixMiss=[row for row in ordered if not row['firstFiveHit']]
    rescues={a:sum(any(row['grades'][a][5:]) for row in prefixMiss) for a in ['balanced','simple','complement']}
    bootstrap=np.random.default_rng(2026120703).integers(0,len(rounds),size=(20000,len(rounds)),dtype=np.uint16)
    intervals={}
    for arm,control in COMPARISONS:
        difference=hits[arm]-hits[control]
        samples=difference.mean(axis=1)[bootstrap].mean(axis=1)*100
        intervals[arm+'-'+control]=dict(diffPp=100*difference.mean(),ci95=quantiles(samples,.025,.975),
            bonferroni=quantiles(samples,.025/len(COMPARISONS),1-.025/len(COMPARISONS)),
            gained=int((difference>0).sum()),lost=int((difference<0).sum()))
    # A uniform permutation's inverse maps the fixed six winning labels to a uniform six-set.
    # Draw the inverse image directly; share it across the two seed panels for each draw.
    perm_trials=999
    null_hits=[0]*perm_trials
    for r in rounds:
        rng=random.Random(0x5045524D39 ^ r*1000003)
        panels=[rows[r,p]['portfolios']['lab'] for p in range(2)]
        for repeat in range(perm_trials):
            test=mask(rng.sample(range(1,46),6))
            null_hits[repeat]+=sum(any((g&test).bit_count()>=3 for g in games) for games in panels)
    observed=arm_stats['lab']['hitBatches']
    matching={}
    for field in ['sumError','oddError','overlapError']:
        e=[v for row in ordered for v in row['matching'][field]]
        matching[field]=dict(mean=float(np.mean(e)),exactPct=100*e.count(0)/len(e),maximum=max(e))
    baseline_exact=sum(r['firstFiveCovered'] for r in ordered)/(len(ordered)*DEN)*100
    null_percent=np.array(null_hits)*100/len(ordered)
    rows_file=HERE/'rounds.jsonl.gz'
    payload=''.join(json.dumps(row,separators=(',',':'))+'\n' for row in ordered).encode()
    rows_file.write_bytes(gzip.compress(payload,mtime=0))
    sources=[HERE/f for f in ['plan.md','LabPools.java','lab_inputs.py','select.cpp','report.py']]
    sources.extend([PREV/'source.zip', PREV/'rounds.jsonl.gz', HERE.parent/'1001-1250-case10-exact-swap-20261207/optimizer.cpp'])
    out=dict(status='complete',rounds=[rounds[0],rounds[-1]],independentDrawCount=len(rounds),
        panels=2,batches=len(ordered),arms=arm_stats,paired=intervals,rescueDenominator=len(prefixMiss),rescues=rescues,
        prefixFiveFairPct=baseline_exact,rawMean=float(np.mean([r['rawWinners'] for r in ordered])),
        matched=matching,permutationNull=dict(repetitions=perm_trials,hitBatches=null_hits,meanPct=float(null_percent.mean()),
            interval95Pct=quantiles(null_percent,.025,.975),pHigher=(1+sum(x>=observed for x in null_hits))/(1+perm_trials)),
        selectionHash=digest(payload), rowFileSha256=digest(rows_file.read_bytes()),sourceHashes={
            str(f.relative_to(HERE.parent)):digest(f.read_bytes()) for f in sources})
    (HERE/'summary.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({k:out[k] for k in ['arms','paired','rescues','rescueDenominator','matched']},indent=2))
    print('null',out['permutationNull']['pHigher'],out['permutationNull']['interval95Pct'])

if __name__=='__main__':
    main(Path(sys.argv[1]))
