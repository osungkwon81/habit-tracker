from output_pool import *
import re
p=frozen()
plan=read('등록.json')
assert plan['end']-plan['start']==1800
for f,h in plan['hashes'].items():assert sha(f)==h
memo=read(result/'후보보존.json')
assert memo['choices']==p['selected'] and memo['first']==sha(result/'핵심비교.csv')
assert memo['plan']==sha(result/'선발확정.json') and memo['reference']==ref
def readcsv(path):
    with (result/path).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
core=readcsv('핵심비교.csv')
rows=readcsv('단독핵심목록.csv')
checks=read(result/'전체검산.json')['checked']
assert len(core)==len(reportkeys(p))*2 and len(rows)==len(core)*81//2
sums=[]
for ix,(part,lab,pre) in enumerate([('main','기본',''),('extra','추가','추가')]):
    keys=reportkeys(p)
    d=summary(part)['details']
    assert checks[part]['cases']==12374 and checks[part]['seed']==len(groups[ix])
    for name in keys:
        t=[r for r in core if r['시드구분']==lab and r['방식']==name]
        assert len(t)==1
        a=t[0]
        assert list(map(float,[a['자체%'],a['합산%']]))==d[name]['mean']
        solo=[r for r in rows if r['시드구분']==lab and r['방식']==name]
        assert sorted(int(r['시드']) for r in solo)==groups[ix]
        for w in [50,100,150]:
            b=d[name]['bins']['최근'+str(w)]
            count=sum(sum(int(u)>1254-w for u in r['단독당첨회차목록'].split()) for r in solo)
            assert count==int(a[str(w)+'회단독건'])==b['b']
            assert sum(int(r['최근'+str(w)]) for r in solo)==count
            assert float(a[str(w)+'회자체적중률%'])==b['p'] and float(a[str(w)+'회합산적중률%'])==b['jp']
        assert [int(a[str(i)+'등']) for i in range(5,0,-1)]==b['grades']
    for r in readcsv(pre+'교체효과.csv'):
        if int(r['기간'])!=150:continue
        v=np.asarray(d[r['방식']]['mean'])-np.asarray(d['W-F7-S10']['mean'])
        assert np.allclose(v,[float(r['자체차이%p']),float(r['합산차이%p'])],rtol=0,atol=1e-10)
    direct=read(result/'직접확인'/f'{part}.json')
    for info in direct['checked']:
        f='직접확인/'+str(info['p'])+'.csv'
        assert sha(result/f)==info['sha']
        z=readcsv(f)
        assert len(z)==info['checks']
        assert sorted((int(r['회차']),key) for r in z for key in r['설정'].split())==sorted((j,k) for j in range(1105,1255) for k in direct['methods'])
    sums.append(direct['count'])
assert sum(sums)==14667
report=(result/'결과.md').read_text()
for k in re.findall(r'\]\(([^)]+)\)',report):assert (result/k).is_file(),k
print('verified',len(core),len(rows),sums,time.time(),flush=True)
files={}
for f in sorted(Path('.').rglob('*')):
    if not f.is_file() or '__pycache__' in str(f) or f.suffix=='.log' or any(str(f).startswith('runs/'+x+'/') for x in ['J','T','B']):continue
    if f.name in ['검증기록.json','종료기록.json']:continue
    files[str(f)]=sha(f)
save('검증기록.json',dict(time=time.time(),report='결과/결과.md',references=ref,primary=p['selected']['main'],alternative=p['selected']['own_guarded'],individual=len(rows),summary=len(core),direct=sums,checked=checks,files=files))
print('archived',len(files),time.time(),flush=True)
