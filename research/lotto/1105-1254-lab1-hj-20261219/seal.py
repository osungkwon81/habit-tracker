from scoring import *
import re
def seal():
    lock=locked()
    manifest={}
    def check(s,h):
        f=str(s)
        if f not in manifest:
            assert sha(f)==h,f
            manifest[f]=h
        else:assert manifest[f]==h,f
    plan=read('시작.json')
    assert plan['controls']==controls and len(set(plan['salts']))==10
    for f,h in plan['proof'].items():check(f,h)
    expected=read(prior/'검증기록.json')['files']
    for key in seeds:check(f'state/{key}.ref',expected[f'state/{key}.ref'])
    checks=[];seen={key:set() for key in seeds}
    for j in range(1,11):
        p=ws.path(j);d,r=chosen(j)
        for f,h in d['proof'].items():check(f,h)
        rec=read(p/'판단.json')
        assert rec['main']==r['name']==lock['labels'][j-1] and rec['goal']==plan['checks'][j-1]
        checks.append(rec['stamp'])
        for f,h in rec['proof'].items():check(f,h)
        check(p/'순위.csv',r['ranking'])
        info=read(p/'원본등록.json')
        assert info['salt']==plan['salts'][j-1]
        bank=read(p/'원본완료.json')['files']
        assert list(map(int,bank))==list(seeds)
        for key in seeds:
            packet=bank[str(key)]
            for tag in info['groups']:
                f=Path('work')/f'w{j}{tag}'/f'{key}.bin'
                check(f,packet[tag]['hash'])
                if tag=='united':
                    seen[key].add(packet[tag]['pool'])
                    assert read(f.with_suffix('.json'))==packet
                    check(f.with_suffix('.json'),sha(f.with_suffix('.json')))
        for k,label in [(0,'기본'),(j,'변경')]:
            meta=read(p/(label+'.json'))
            check(p/(label+'.npz'),meta['archive'])
            check(f'cache/p{k}.npz',meta['source'])
            check(p/'설정.json',meta['setup'])
            assert meta['rows']==r['count']
        if j<=2 and not (p/'추가교차.json').exists():
            assert r['pass2']==0
        else:
            stress=read(p/'추가교차.json')
            check('stress.py',stress['source'])
            assert stress['passed']==r['pass2']
        for f in p.iterdir():
            if f.is_file() and str(f) not in manifest:check(f,sha(f))
    assert all(len(s)==10 for s in seen.values())
    for k in trials+reserved:
        base=read(f'cache/p{k}.json');n=base['n']
        check(f'cache/p{k}.npz',base['archive'])
        for key in ws.seeds[:n]:assert base['inputs'][str(key)]==digest(k,key)
        member=read(f'cache/member{k}.json')
        check(f'cache/member{k}.npz',member['file'])
        check('unlisted.py',member['source'])
        assert member['origin']==base['archive']
        gap=read(f'cache/gap{k}.json')
        check(f'cache/gap{k}.npz',gap['archive'])
        check('gaps.py',gap['source'])
        assert gap['pool']==base['archive']
        rec=read(f'cache/check{k}.json');sys0=read(f'cache/result{k}.json')
        check('고정.json',rec['lock']);check('scoring.py',rec['source'])
        assert lock['when']<rec['when']<=sys0['when']
        check(f'cache/out{k}.npz',rec['file'])
        assert rec['file']==sys0['file']
        match=read(f'cache/control{k}.json')
        check('대조계획.md',match['plan']);check('matched.py',match['source'])
        assert match['name']==lock['winner']
        more=read(f'cache/more{k}.json')
        for f,h in more['proof'].items():check(f,h)
        assert len(more['rows'])==32*2*3
    audit=read(out/'재검산.json')
    check(out/'기본게임.npz',audit['archive'])
    assert audit['tests']==18000 and audit['games']==1822500
    assert read(out/'통합.json')['verified']==54
    assert read(out/'당첨범위.json')['sets']==71*150*13
    check(out/'32회반복.csv',read(out/'가상대조.json')['full'])
    check('exceptional.py',read(out/'상위점검.json')['script'])
    check('complement.py',read(out/'동시낙첨.json')['source'])
    for f in re.findall(r'\]\(([^)]+)\)',Path('종합결과.md').read_text()):assert Path(f).is_file(),f
    for d in [Path('.'),Path('cache'),out]:
        for f in d.iterdir():
            if f.is_file() and f.name not in ['종료기록.json','검증기록.json'] and str(f) not in manifest:check(f,sha(f))
    save('검증기록.json',dict(when=time.time(),checks=checks,files=manifest,previous=controls,candidates=lock['labels'],winner=lock['winner'],newPools=10*71*150,settings=lock['designs'],scope='과거 회차 탐색 실험, 운영 채택 없음'))
    t=time.time()
    info=dict(stamp=stamp(),start=start,stop=t,duration=t-start,planned=end,checkpoints=checks,tally=len(manifest),models=controls+lock['labels'],selection=lock['winner'],count=lock['designs'],report=sha('종합결과.md'),archive=sha('검증기록.json'),applied=False)
    save('종료기록.json',info)
    assert read('종료기록.json')['archive']==sha('검증기록.json')
    print(info,flush=True)
if __name__=='__main__':seal()
