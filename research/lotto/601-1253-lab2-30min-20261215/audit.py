from protocol import *
from collections import Counter
import sys,csv,zipfile
work=Path(sys.argv[1])
def verify(path):
    for k,v in obj(path)['sources'].items():assert digest(k)==v,k
for key in ['scoring-lock.json','fixed.json','short.json','draw-lock.json','direct-lock.json','special-lock.json','swap-lock.json']:
    verify(key)
for fn in ['freeze.sha256','extra-freeze.sha256','plan.sha256','extra-plan.sha256','swap-plan.sha256','null-lock.sha256']:
    for line in Path(fn).read_text().splitlines():
        h,k=line.split('  ',1)
        target=Path(k)
        if not target.exists():target=work/k
        assert digest(target)==h
for name in ['LottoHedgePool.kt','LottoLaboratoryPool.kt']:
    assert digest(work/name)==digest(Path('../../../app/src/main/java/com/habittracker/data/lotto')/name)
seedset=set()
ids=obj('special-lock.json')['ids']
jackrows=[]
verified=0
for p in range(1,81):
    if p<=48:
        a=readscore(p)
        info=ready(p)
        files=[f"{p}-{e['a']}-{e['b']}" for e in info]
        hashes=[e['raw'] for e in info]
        picks=np.load('results/cover-%02d.npz'%p)['ind']
    else:
        if not Path(f'results/extra-{p}.npz').exists():continue
        a=np.load(f'results/extra-{p}.npz')
        info=obj(f'results/extra-{p}.json')['logs']
        files=[e['block'] for e in info];hashes=[e['source'] for e in info]
        picks=a['picks']
    j=0
    for block,h in zip(files,hashes):
        path=work/f'raw-{block}.dat'
        assert digest(path)==h
        for src in np.fromfile(path,dtype=rawtype):
            r=int(src['r']);seed=int(src['seed'])
            assert seed not in seedset and seed==int(a['seed'][j]) and r==a['round'][j]
            seedset.add(seed)
            assert np.array_equal(picks[j,0],src['app_c'])
            for idx in [0,2]:
                f=Counter()
                for k in picks[j,idx]:
                    mask=int(src['m'][k]);m=(mask&int(win[r-1])).bit_count()
                    grade=5 if m==6 else 4 if m==5 and mask&int(bonus[r-1]) else 3 if m==5 else 2 if m==4 else 1 if m==3 else 0
                    f[grade]+=1
                assert [f[k] for k in range(1,6)]==a['last'][j,ids[idx] if p<=48 else idx].tolist()
                verified+=1
            if a['raw'][j,4]:
                loc=np.flatnonzero(src['m']==win[r-1]);assert len(loc)==1
                if p<=48:
                    found=np.flatnonzero(a['last'][j,:,4])
                    t=np.memmap(work/f'idx-{block}.dat',dtype=idtype,mode='r')[r-int(block.split('-')[1])]
                    assert np.array_equal(np.flatnonzero((t['c']==loc[0]).any(-1)),found)
                    tags=[case(i) for i in found]
                else:
                    tags=[case(ids[i]) for i in np.flatnonzero(a['last'][j,:,4])]
                    assert tags==[case(ids[i]) for i in np.flatnonzero((picks[j]==loc[0]).any(-1))]
                jackrows.append([p,r,int(loc[0])+1,len(tags),' / '.join(tags)])
            j+=1
    assert j==len(a['round'])
with open('원본1등-추적.csv','x',encoding='utf-8-sig',newline='') as f:
    csv.writer(f).writerows([['시드','회차','공통 원본 순위','최종 잔존 케이스 수','케이스']]+jackrows)
print(utc(),len(seedset),verified,len(jackrows),flush=True)
save('quality.json',dict(time=utc(),unique_seed_rounds=len(seedset),independently_graded_tens=verified,jackpot_rows=len(jackrows)))
with zipfile.ZipFile('sources.zip','x',compression=zipfile.ZIP_DEFLATED) as package:
    for pat in ('*.py','*.cpp','*.kt','*.sh','*.sha256','*설계.md','동시비교.md','draws.tsv','*lock.json','start.utc'):
        for src in sorted(Path('.').glob(pat)):package.write(src,src.name)
    for filename in ('LottoHedgePool.kt','LottoLaboratoryPool.kt','FreezeExtra.kt','frozen.hpp'):package.write(work/filename,'inputs/'+filename)
    package.write('../1001-1250-case10-exact-swap-20261207/optimizer.cpp','inputs/optimizer.cpp')
