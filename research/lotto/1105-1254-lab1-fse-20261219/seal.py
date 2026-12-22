from performance import *
import re
def seal():
    lock=locked()
    manifest={}
    def mark(s,h):
        f=str(s)
        assert sha(f)==h,f
        assert manifest.setdefault(f,h)==h,f
    plan=read('시작.json')
    for f,h in plan['proof'].items():mark(f,h)
    assert len(set(plan['salts']))==4
    seen={k:set() for k in seeds}
    for k in seeds:mark(f'state/{k}.ref',prev[f'state/{k}.ref'])
    checks=[]
    for j in range(1,5):
        p=ws.path(j)
        d,v=chosen(j)
        for f,h in d['proof'].items():mark(f,h)
        assert v['table']==sha(p/'비교.csv')
        rec=read(p/'판단.json');checks.append(rec['stamp'])
        assert rec['choice']==v['id']
        for f,h in rec['hashes'].items():mark(p/f,h)
        create=read(p/'원본등록.json')
        assert create['salt']==plan['salts'][j-1]
        bank=read(p/'원본완료.json')['files']
        assert list(map(int,bank))==seeds
        for key in seeds:
            for tag in create['groups']:
                f=Path('work')/(f'w{j}'+tag)/(str(key)+'.bin')
                row=bank[str(key)][tag]
                mark(f,row['hash'])
                if tag=='united':
                    seen[key].add(row['pool'])
                    assert read(f.with_suffix('.json'))==bank[str(key)]
                    mark(f.with_suffix('.json'),sha(f.with_suffix('.json')))
        for label in ['기본','재생성']:
            meta=read(p/(label+'.json'))
            mark(p/(label+'.npz'),meta['file'])
            assert meta['settings']==v['settings']
        for f in p.iterdir():
            if f.is_file():mark(f,sha(f))
    assert all(len(t)==4 for t in seen.values())
    for k in trials+hold:
        meta=read(f'cache/store{k}.json')
        mark(f'cache/store{k}.npz',meta['hash'])
        mark('sources.py',meta['creator'])
        trial=read(f'cache/eval{k}.json')
        mark('performance.py',trial['source'])
        mark('고정.json',trial['lock'])
    assert read(out/'독립검산.json')['proof']==sha(out/'고정게임.npz')
    assert read(out/'구조.json')['test']==prev['check']
    assert read(out/'통합.json')['checked']==72
    links=re.findall(r'\]\(([^)]+)\)',Path('종합결과.md').read_text())
    for f in links:assert Path(f).is_file(),f
    for d in [Path('.'),Path('cache'),out]:
        for f in d.iterdir():
            if f.is_file() and f.name not in ['종료기록.json','검증기록.json'] and str(f) not in manifest:mark(f,sha(f))
    save('검증기록.json',dict(when=time.time(),checks=checks,files=manifest,previous=refs,candidates=lock['labels'],winner=lock['winner'],newPools=4*71*150,settings=lock['designs'],scope='탐색 자료, 운영 채택 없음'))
    t=time.time()
    done=dict(stamp=stamp(),start=start,stop=t,duration=t-start,planned=end,checkpoints=checks,tally=len(manifest),models=refs+lock['labels'],selection=lock['winner'],count=lock['designs'],report=sha('종합결과.md'),archive=sha('검증기록.json'),applied=False)
    save('종료기록.json',done)
    assert read('종료기록.json')['archive']==sha('검증기록.json')
    print(done,flush=True)
if __name__=='__main__':seal()
