from observed import *
import re
def main():
    p=freeze()
    reg=read('등록.json');meta=read('고정메뉴.json')
    base=read(prior/'종료기록.json')
    assert base['archive']==sha(prior/'검증기록.json') and base['report']==sha(prior/'종합결과.md')
    assert p['when']<meta['when']<read('실측완료.json')['when']
    assert p['counts']==dict(cases=5857,unique=5634,up=412,protected=1171,all=8)
    assert reg['draws']==[1105,1254] and reg['start']==start and reg['end']==end
    assert sha(cov/'draws.tsv')==read('실측완료.json')['draw']
    attested={}
    def commit(name,value):
        assert sha(name)==value,(name,value)
        assert attested.setdefault(str(name),value)==value
    for name,field in [('등록','hashes'),('고정','files'),('선발등록','inputs'),('선발완료','files'),('대조경로정정','check'),('대조군','files'),('집계정정','inputs'),('고정메뉴','hashes'),('보조고정','proof'),('보조등록','input'),('모의검산정정','proof'),('선택편향계획','files'),('난수변경계획','files'),('경로비교계획','proof'),('추가시드점검계획','src')]:
        for f,h in read(name+'.json')[field].items():commit(f,h)
    for f,h in p['proof'].items():commit(f,h)
    for f,h in read('보조등록.json')['code'].items():
        if f!='longitudinal.py':commit(f,h)
    for k,h in read('통합계획.json')['proof'].items():commit(folder(k)/'done.json',h)
    sources=['wheel','repair','forge','steps','crest','united']
    for tag in sources:
        path=folder(tag)
        for f,h in read(path/'start.json')['inputs'].items():commit(f,h)
        done=read(path/'done.json')
        assert len(done['files'])==81
        for key,rec in done['files'].items():
            assert read(path/f'{key}.json')==rec
            commit(f'state/{key}.ref',rec['input'])
            commit(path/(key+'.bin'),rec['exact'])
            commit(path/(key+'.raw'),rec['tally'])
    plan=read('난수변경계획.json')
    for tag,subset in [('r1',plan['jobs']),('r2',plan['jobs']),('r3',seeds[71:])]:
        for k in subset:
            path=folder(tag+'united')/str(k)
            a=path.with_suffix('.json');r=read(a)
            assert k==r['key'] and r['prefix']==tag
            proof=r['proof']
            commit(a,sha(a));commit(path.with_suffix('.ix'),proof['index']);commit(path.with_suffix('.raw'),proof['tally'])
            for family in sources:commit(folder(tag+family)/f'{k}.bin',proof[family]['hash'])
    assert read(out/'추가시드검산.json')['hash']==sha(out/'추가시드점검.json')
    assert read(out/'경로직접비교.json')['n']==71*16384
    assert read('logs/view-check.log')['checks']==38880
    assert read(out/'선발검산.json')['training']==5857*7100
    assert read(out/'등수검산.json')['games']==81*150*20*10
    assert read(out/'난수검산.json')['total']==12*150*17*2
    assert read(out/'검산.json')['total']==81*150*20*2
    with (out/'한회제외.csv').open(encoding='utf-8-sig') as fp:omissions=list(csv.DictReader(fp))
    assert len(omissions)==200
    levels=actual()['h'][:71,-50:]
    for r in omissions:
        idx=meta['keys'].index(r['방식'])
        t=int(r['제외회차'])-1205
        h=levels[:,:,idx]
        pair=(h[:,1:]>0)&(h[:,:-1]>0)
        up=pair&(h[:,1:]>h[:,:-1])
        hold=(np.arange(49)==t)|(np.arange(49)==t-1)
        ref=[(h[:,t]>0).sum(),(h[:,t]>=2).sum(),pair[:,hold].sum(),up[:,hold].sum(),pair[:,~hold].sum(),(h[:,np.arange(50)!=t]>=2).sum(),up[:,~hold].sum()]
        assert list(map(int,list(r.values())[2:]))==ref
    commit('rounds/actual.npz',read('실측완료.json')['sha'])
    commit('rounds/upper.npy',read(out/'검산.json')['upper'])
    commit(out/'기간확률.csv',read(out/'기간확률.json')['sha'])
    for ref in re.findall(r'\]\(([^)]*)\)',Path('종합결과.md').read_text()):
        assert Path(ref).is_file(),ref
    files=[f for f in Path('.').iterdir() if f.is_file() and f.name not in ['종료기록.json','검증기록.json']]
    files+=list(out.iterdir())+list(Path('audit').glob('*.json'))+[Path('logs/view-check.log')]
    for foldername in sources:files.extend([folder(foldername)/'start.json',folder(foldername)/'done.json'])
    for path in sorted(files):commit(path,sha(path))
    recorded=['기존',z,meta['goals']['main'],meta['goals']['main_then'],meta['goals']['reach']]
    summary=dict(time=time.time(),stage='과거 탐색. 채택 보류',project=str(root),sources=attested,selection=meta['goals'],retained=recorded,prior=base['archive'],status='보조 등수 집계는 정정본만 사용. 중복 실행된 등수 검산에서는 기존 파일 보호로 두 번째 쓰기가 거절됨. 검산 결과를 한 번만 집계함. 초기 대조군 경로는 대조경로정정의 입력으로 대체함.',checks=read('logs/view-check.log'))
    save('검증기록.json',summary)
    frozen=read('검증기록.json')
    assert len(frozen['sources'])==len(attested) and all(sha(k)==v for k,v in frozen['sources'].items())
    stamp=time.time()
    save('종료기록.json',dict(start=start,stop=stamp,duration=stamp-start,plannedStop=end,archive=sha('검증기록.json'),report=sha('종합결과.md'),retained=recorded,primary=recorded[2],secondary=recorded[3],anchor=['G6 + I09-03','R5-F52-6A'],historical=[1105,1254],extra=[955,1104],adopted=False,applied=False))
    print('sealed',len(attested),read('종료기록.json'),flush=True)
if __name__=='__main__':main()
