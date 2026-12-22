from finalscore import *
import re
def close():
    lock=decision()
    history=read('등록.json')
    assert lock['designs']==sum(len(read(path(i)/'설정.json')['rules']) for i in range(1,7))
    sealed={}
    def attest(fn,digest):
        assert sha(fn)==digest,fn
        assert sealed.setdefault(str(fn),digest)==digest
    for k,v in history['proof'].items():attest(k,v)
    for k,v in read('사전선택지.json')['files'].items():attest(k,v)
    oldcheck=read(old/'검증기록.json')['sources']
    for k in seeds:
        attest(f'state/{k}.ref',oldcheck[f'state/{k}.ref'])
        attest(old/f'work/united/{k}.bin',oldcheck[f'work/united/{k}.bin'])
    for n in range(1,7):
        p=path(n)
        d,r=selected(n)
        for k,v in d['source'].items():attest(k,v)
        for k,v in r['proof'].items():attest(p/k,v)
        rec=read(p/'판단.json')
        assert rec['id']==r['label'] and rec['count']==r['k']
        for k,v in rec['proof'].items():attest(p/k if k!='reserve' else path(n+10)/'원본완료.json',v)
        for v in ['기본','재생성']:
            x=read(p/(v+'검산.json'))
            assert x['hash']==sha(p/'점검.json')
            attest(p/(v+'.npz'),read(p/(v+'.json'))['archive'])
            attest('proof.py',x['source']);attest('check',x['checker'])
        if n>1:attest(path(n-1)/'점검.json',d['previous'])
        for m,seq in [(n,jobs),(10+n,[seeds[i] for i in idx])]:
            bank=path(m)
            docs=read(bank/'원본완료.json')['files']
            assert list(map(int,docs))==seq
            assert read(bank/'원본등록.json')['salt']==history['fresh'][n-1]
            for key,data in docs.items():
                for group in ['wheel','repair','forge','steps','crest','united']:
                    fn=Path('work')/(f'w{m}'+group)/(key+'.bin')
                    attest(fn,data[group]['hash'])
                assert read(fn.with_suffix('.json'))==data
            for f in bank.iterdir():
                if f.is_file():attest(f,sha(f))
    for k,v in read('마지막검산.json')['files'].items():attest(k,v)
    for fn in Path('basis').glob('*.json'):
        attest(fn.with_suffix('.npz'),read(fn)['archive'])
        attest(fn,sha(fn))
    for ref in re.findall(r'\]\(([^)]+)\)',Path('종합결과.md').read_text()):
        assert Path(ref).is_file(),ref
    assert read(out/'독립집계.json')['games']==81*150*11*10
    assert read(out/'계산확률.json')['sets']==71*50*8
    assert read(out/'재생성결과.json')['when']>lock['when']
    for folder in [Path('.'),out]:
        for fn in folder.iterdir():
            if fn.is_file() and fn.name not in ['검증기록.json','종료기록.json']:attest(fn,sha(fn))
    summary=dict(when=time.time(),project=str(home),kept=keys[:3]+lock['labels'],candidate=lock['name'],evaluated=lock['designs'],scope='탐색 결과, 설치 및 승인 없음',files=sealed,notes='구간 분리 보조 표는 기간 길이를 정정한 뒤 주 계산과 대조했다. 결합 준비 중 검산 완료 파일 대기를 추가했다. 기존 경로와 겹치는 보조 판정의 참조를 이번 실험으로 명시했다.')
    save('검증기록.json',summary)
    stamp0=time.time()
    save('종료기록.json',dict(start=start,stop=stamp0,duration=stamp0-start,plannedStop=end,report=sha('종합결과.md'),archive=sha('검증기록.json'),retained=summary['kept'],chosen=lock['name'],phases=6,settings=lock['designs'],applied=False,source='기존 10+95998',scope='1105~1254회 탐색용'))
    entry=read('종료기록.json')
    assert entry['archive']==sha('검증기록.json') and entry['report']==sha('종합결과.md')
    print(len(sealed),entry,flush=True)
if __name__=='__main__':close()
