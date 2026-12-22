from crosscheck import *
import re
p=freezeplan()
for fn in ['등록.json','selection/등록.json','selection/보완.json']:
    for f,h in (read(fn)['proof'] if fn=='등록.json' else read(fn)['files']).items():
        assert sha(f)==h,f
for f in [prev/'검증기록.json',prev/'종료기록.json']:assert sha(f)==read('등록.json')['proof'][str(f)]
for i in (0,1):
    pre=['','추가'][i]
    result=read(out/(pre+'요약.json'))
    for t in common[1:]:
        cfg=read(Path('runs')/t/'plan.json')
        for f,h in cfg['files'].items():assert sha(f)==h
        for seed in groups[i]:
            f=Path(f'runs/{t}/{seed}.bin')
            q=read(f.with_suffix('.json'))
            assert q['records']==sha(f) and q['raw']==sha(f.with_suffix('.raw'))
    report=read(out/f'전수대조/{i}.json')
    assert len(report['results'])==len(groups[i])
    assert report['cases']==sum(row['count'] for row in report['results'])
    for row in report['results']:assert row['sha']==sha(out/f"전수대조/{row['seed']}.csv")
    assert read(out/(pre+'설정수.json'))['digest']==sha(out/(pre+'전체설정.csv'))
    assert read(out/(pre+'교체검증.json'))['table']==sha(out/(pre+'교체효과.csv'))
    assert read(out/'H검산.json')['outputs'][i]==sha(out/(pre+'H교체효과.csv'))
    for part in ['교체효과','H교체효과']:
        for a in rows(out/(pre+part+'.csv')):
            base,k,category,span=a[:4];n=['자체','합산'].index(category)
            prob=lambda label:result['details'][label]['bins']['최근'+span]['prob'][n]
            assert abs(prob(k)-prob(base)-float(a[6]))<1e-9
    for t in alltags:assert sha(sel(t,i))==read(sel(t,i).with_suffix('.json'))['hash']
assert sha(out/'가상추첨.bin')==read(out/'가상검산.json')['data']
assert sha(out/'원본전수분포.csv')==read(out/'원본검산.json')['file']
assert read(out/'사후조건.json')['extraPass']==298
assert read(out/'재현성.json')['replicated']==11
assert read(out/'대조기록.json')['checked'][0]['num']<0
for name in re.findall(r'\]\(([^)]+)\)',Path('종합결과.md').read_text()):assert Path(name).is_file(),name
assert not list(Path('결과').glob('*.tmp'))
files={str(f):sha(f) for f in sorted(Path('.').rglob('*')) if f.is_file() and '__pycache__' not in str(f) and f.suffix!='.log' and str(f) not in ['검증기록.json','종료기록.json']}
save('검증기록.json',dict(start=start,plannedEnd=end,time=time.time(),primary=p['goals']['main'],steadyResearch=p['goals']['both'],transition=p['goals']['trend'],retained=baseline,fixed=read('등록.json')['fixed'],source=sha(prev/'검증기록.json'),counts=p['counts'],excluded=['selection/v0'],testOnly=True,applied=False,files=files))
print(len(files),sha('검증기록.json'),time.time(),flush=True)
