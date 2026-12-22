from hz_pick import *
import re
p=plan()
for name in ['등록.json','sel/등록.json','state/基準.json']:
    for file,d in read(name)['files'].items():assert sha(file)==d,file
assert read('등록.json')['archive']==sha(td/'검증기록.json')
assert read(out/'원본검산.json')['total']==10800000
assert sum(read(out/f'전수검산{i}.json')['count'] for i in (0,1))==36450
for path0 in re.findall(r'\]\(([^)]+)\)',Path('종합결과.md').read_text()):assert Path(path0).is_file()
for i,prefix in enumerate(['','추가']):
    q=read(out/(prefix+'요약.json'))['details']
    for k in tags:get(k,i)
    for a,k,w,m,gain,loss,diff,count in rows(out/(prefix+'교체효과.csv')):
        case='최근'+w;item=['자체','합산'].index(m)
        assert abs(q[k]['bins'][case]['prob'][item]-q[a]['bins'][case]['prob'][item]-float(diff))<1e-9
    assert not read(out/'전수집계.json')['records'][i]['steady']
files={str(w):sha(w) for w in sorted(Path('.').rglob('*')) if w.is_file() and '__pycache__' not in str(w) and w.suffix!='.log' and str(w) not in ['검증기록.json','종료기록.json']}
save('검증기록.json',dict(when=time.time(),start=start,plannedEnd=end,retained=base,goals=p['goals'],prior=sha(td/'검증기록.json'),files=files))
print(len(files),time.time(),flush=True)
archive=sha('검증기록.json')
time.sleep(max(0,end-time.time()))
assert archive==sha('검증기록.json')
t=time.time()
save('종료기록.json',dict(start=start,stop=t,duration=t-start,archive=archive,report=sha('종합결과.md'),retained=base,goals=p['goals'],unique=8488,settings=12712,installed=False))
print(t,t-start,flush=True)
