from extra_check import csvrows
from extra_score import *
import re
p=waitExt()
ks=finalists(p)
names=base+models[4:6]+[p['goals']['main'],p['goals']['nGuard']]
assert names==['기존','W-F7-S10','X-SN10','X-SN01','N-S910','N-T010','T-P01-60-6','T-D06-60-6']
first=read('1차검증기록.json')
for f,h in first['proof'].items():assert sha(f)==h,f
for f,h in read('등록.json')['hashes'].items():assert sha(f)==h,f
a=read(out/'전체건수.json')
assert a['count']==11760 and a['monotone']==0
dist=read(ext/'원본검산.json')
assert dist['checked']==600 and dist['total']==600*N and dist['file']==sha(ext/'원본전수분포.csv')
d=csvrows('원본전수분포')
assert len(d)==600 and max(int(r[-1]) for r in d)==0
assert [max(int(r[-2]) for r in d if r[0]==k) for k in ['N','T']]==[334,362]
sim=read(ext/'가상추첨기록.json')
assert sim['reps']==40000 and sim['digest']==sha(ext/'가상추첨.bin')
checks=read(ext/'대조기록.json')
counts=[];physical=0;cases=0
for i,seq in enumerate(groups):
    pre=['','추가'][i]
    m=read(ext/(pre+'설정수.json'));counts.append(m)
    assert m['total']==22512 and m['rising']==0 and m['proof']==sha(ext/(pre+'전체설정.csv'))
    rec=checks[['main','extra'][i]]
    assert rec['steady']==0 and rec['snapshot']==sha(ext/(pre+'핵심비교.csv'))
    assert read(ext/(pre+'교체기록.json'))['sha']==sha(ext/(pre+'확률교체.bin'))
    s,x=getnew(ks,i)
    proof=ext/'전수확률'
    report=read(proof/(str(i)+'.json'))
    assert report['labels']==names and report['cases']==len(seq)*150*len(names)
    assert report['source']==sha(orig/'audit.cpp') and report['program']==sha(orig/'audit')
    assert [item['seed'] for item in report['members']]==seq
    n=0
    for pos,item in enumerate(report['members']):
        f=proof/(str(seq[pos])+'.csv')
        assert sha(f)==item['sha']
        with f.open(encoding='utf-8-sig') as fp:rows=list(csv.reader(fp))[1:]
        assert len(rows)==item['rows']
        seen=set();n+=len(rows)
        for row in rows:
            j=int(row[1])-1105
            assert int(row[0])==seq[pos] and 0<=j<150 and int(row[3])==s['fixed'][pos,j]
            for k in row[6].split():
                assert k in names and (j,k) not in seen
                assert x['v'][pos,j,ks.index(k)].tolist()==list(map(int,row[4:6]))
                seen.add((j,k))
        assert len(seen)==150*len(names)
        cases+=len(seen)
    assert n==report['total']
    physical+=n
    print('audit',i,n,cases,time.time(),flush=True)
assert cases==97200
doc=Path('종합결과.md')
for file in re.findall(r'\]\(([^)]+)\)',doc.read_text()):assert Path(file).is_file(),file
assert 'N이 334개' in doc.read_text()
files={str(f):sha(f) for f in sorted(Path('.').rglob('*')) if f.is_file() and '__pycache__' not in str(f) and f.suffix!='.log' and str(f) not in ['검증기록.json','종료기록.json']}
save('검증기록.json',dict(start=1797596616,plannedEnd=1797599616,time=time.time(),draws=[1105,1254],seeds=groups,stored=names,reference=base,primary=p['goals']['main'],alternative=p['goals']['nGuard'],first=a,second=counts,compared=34272,steady=0,checks=cases,distinctWithinDraw=physical,sourceChecks=dist['checked'],files=files,appChanged=False))
print('verified',len(files),physical,cases,time.time(),flush=True)
