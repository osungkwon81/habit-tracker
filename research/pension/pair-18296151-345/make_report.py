from review import *
import datetime,random
from collections import defaultdict
codes=['A','P']+[q+str(i) for q in 'TH' for i in range(1,5)]
paths={c:loadmodel(c) for c in codes}
checks={c:review(c,True) for c in codes[2:]}
for stable in 'TH':
    for key in (stable+'3',stable+'4'):
        assert all(paths[key][i][:2]==paths[stable+'2'][i][:2] for i in a)
def openfile(name,label):
    f=open(name+'.csv','w',encoding='utf-8-sig',newline='')
    csv.writer(f).writerow(label.split())
    return f
metadata={c:dict(code=c,number=checks[c]['params']['id'] if c in checks else c if c=='A' else 18296151,
    name={'P':'18296151 원본','A':'기존 A'}.get(c,('282회 선정 ' if c[0]=='T' else '345회 조정 ')+c[-1]+'차')) for c in codes}
spans=[('all',2,345),('late',283,345),('early',2,282),('warm',2,30)]+[('s'+str(i+1),31+63*i,93+63*i) for i in range(5)]
with open('app-check.csv') as f:
    views=defaultdict(dict)
    for rec in csv.DictReader(f):
        views[rec['code']][int(rec['round'])]=rec
with openfile('rounds','구분 규칙번호 회차 일반당첨번호 세트1 세트2 세트3 세트4 자리차이12 자리차이23 자리차이34 끝자리오름차순 발급조건통과 첫2세트최고 첫4세트최고') as file:
    wr=csv.writer(file);rank=['미당첨','7등','6등','5등','4등','3등','1등']
    for c,t in paths.items():
        assert set(views[c])==set(t)
        meta=metadata[c]
        meta['valid']=sum(valid(i,v) for i,v in t.items())
        meta['order']=sum(all(x[-1]<y[-1] for x,y in zip(v,v[1:])) for v in t.values())
        meta['firsts']=[available(t,k) for k in (2,4)]
        for i,v in t.items():
            assert (views[c][i]['passed']=='true')==valid(i,v)
            count=[diff(x,y) for x,y in zip(v,v[1:])]
            assert count==[int(views[c][i]['d'+key]) for key in ('12','23','34')]
            wr.writerow([c,meta['number'],i,h[i],*v,*count,views[c][i]['strictAscending'],views[c][i]['passed'],rank[best(h[i],v[:2])],rank[best(h[i],v)]])
rng=random.Random(20261219113847)
def band(up,dn,n):
    if up+dn==0:return [0,0]
    dist=[0.0]*(2*n+3);dist[n+1]=1
    x=up/n;y=dn/n;z=1-x-y
    for i in range(1,n+1):
        new=[0.]*(2*n+3)
        for j in range(n+1-i,n+2+i):new[j]=dist[j-1]*x+dist[j]*z+dist[j+1]*y
        dist=new
    result=[];q=0.
    for i,v in enumerate(dist):
        q+=v
        if len(result)<2 and q>=[.025,.975][len(result)]:result.append(round((i-n-1)*100/n,2))
    return result
with openfile('comparison','구분 규칙번호 구간 회차수 첫세트수 7등이상 6등이상 5등이상 4등이상 3등이상 1등 미당첨 최고7등 최고6등 최고5등 최고4등 최고3등 최고1등') as fl,openfile('changes','구분 비교기준 구간 첫세트수 기준등수 기준횟수 후보횟수 차이 유지 추가 이탈 추가회차 이탈회차') as ch:
    w=csv.writer(fl);sw=csv.writer(ch)
    for c,t in paths.items():
        meta=metadata[c]
        for name,lo,hi in spans:
            n=hi-lo+1;v=score(t,lo,hi);item=dict(range=f'{lo}~{hi}회',n=n,v=v)
            for k,b in [(2,v[:6]),(4,v[6:])]:
                w.writerow([c,meta['number'],item['range'],n,k,*b,n-b[0],*[x-y for x,y in zip(b,b[1:]+[0])]])
                if name not in ('all','late','early'):continue
                for ref in ['A','P']:
                    if ref==c:continue
                    for cut in [1,2,3,4,5,6]:
                        def hits(code):
                            return {r for r in range(lo,hi+1) if any(s[-cut:]==h[r][-cut:] for s in paths[code][r][:k])}
                        early=hits(ref);now=hits(c);lost=sorted(early-now);added=sorted(now-early)
                        sw.writerow([c,ref,item['range'],k,rank[cut],len(early),len(now),len(now)-len(early),len(early&now),len(added),len(lost),' '.join(map(str,added)),' '.join(map(str,lost))])
                        if ref=='P' and k==4 and cut==2 and name in ('all','late'):
                            item.update(plus=added,minus=lost,ci=band(len(added),len(lost),n))
            if c in checks:
                item['pass']=check(v,score(p,lo,hi))
            meta[name]=item
with openfile('case_counts','구분 규칙번호 전체시도 구간내중복제외 시작UTC 종료UTC') as f:
    for c,v in checks.items():
        param=v['params']
        csv.writer(f).writerow([c,param['id'],param['total'],param['distinct'],*[datetime.datetime.fromtimestamp(param[k],datetime.timezone.utc).isoformat() for k in ('start','end')]])
with open('control.csv') as f:
    ctr=defaultdict(list)
    for row in list(csv.reader(f))[1:]:
        ctr[row[1]].append(list(map(int,row[2:])))
    for c in codes:
        assert len(ctr[c])==1024
        metadata[c]['control']=[sum(x) for x in zip(*ctr[c])]
total=sum(r['params']['total'] for r in checks.values())
distinct=sum(r['params']['distinct'] for r in checks.values())
print('total, unique',total,distinct)
for code in ('A','P','H4','T4'):
    m=metadata[code]
    print(code,m['control'],[(key,m[key]['v'],len(m[key].get('plus',[])),len(m[key].get('minus',[]))) for key in ('all','late')])
bundle=dict(total=total,distinct=distinct,models=metadata,details=checks,finished=datetime.datetime.now(datetime.timezone.utc).isoformat())
Path('metrics.json').write_text(json.dumps(bundle,ensure_ascii=False,indent=2))
Path('report.html').write_text(Path('report.in').read_text().replace('@RESULTS@',json.dumps(bundle,ensure_ascii=False,separators=(',',':'))))
