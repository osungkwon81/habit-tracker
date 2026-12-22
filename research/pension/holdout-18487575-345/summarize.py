from review import *
import csv,datetime
from collections import defaultdict
frozen=json.loads(Path('frozen.json').read_text())
opened=json.loads(Path('opened.json').read_text())
assert opened['time']>=frozen['time'] and sha('frozen.json')==opened['lock']
assert all(sha(k)==v for k,v in frozen['hashes'].items())
h,base=loadInputs(345)
info=frozen['models'];selected=list(frozen['chosen'].values())
allsets=dict(base)
allsets.update({k:path(k,'issued') for k in info})
labels={'A':'기존 A','P':'18296151','H':'18487575'}
titles={'R':'이력 단독','B':'배치 재구성','H':'원본 보완'}
scope=[('full',2,345),('recent',283,345),('build',2,282),('dev',220,282),('early',2,219)]
qcs=defaultdict(dict)
for q in csv.DictReader(open('app-check.csv')):qcs[q['code']][int(q['round'])]=q
def output(name,fields):
    out=open(name+'.csv','w',newline='',encoding='utf-8-sig')
    csv.writer(out).writerow(fields.split())
    return out
def label(k):
    if k in labels:return labels[k]
    return titles[k[0]]+' '+k[1:]+'차'
def statband(g,f,n):
    up=len(g-f)/n;dn=len(f-g)/n
    arr=[0.]*(2*n+3);arr[n+1]=1
    for i in range(1,n+1):
        new=[0.]*(2*n+3)
        for z in range(n+1-i,n+i+2):new[z]=arr[z-1]*up+arr[z+1]*dn+arr[z]*(1-up-dn)
        arr=new
    cdf=0.;out=[]
    for i,v in enumerate(arr):
        cdf+=v
        if len(out)<2 and cdf>=[.025,.975][len(out)]:out.append(round((i-n-1)*100/n,2))
    return out
records={}
with output('comparison','코드 계열 번호 대표 구간 회차수 세트수 7등이상 6등이상 5등이상 4등이상 3등이상 1등 미당첨 1등회차') as dest,output('changes','코드 대조 구간 세트수 기준등수 기준 후보 추가 이탈 순증가 추가회차 이탈회차') as changes,output('rounds','코드 후보번호 회차 일반당첨번호 세트1 세트2 세트3 세트4 자리차12 자리차23 자리차34 통과 첫두세트최고 네세트최고') as rounds:
    table=csv.writer(dest);delta=csv.writer(changes);tickets=csv.writer(rounds)
    standard={key:{code:wins(allsets[code],h,l,u) for code in base} for key,l,u in scope}
    grades=['미당첨','7등','6등','5등','4등','3등','1등']
    for code,issued in allsets.items():
        assert list(issued)==list(range(2,346))
        name=label(code);identity=info[code]['id'] if code in info else labels[code]
        obj=dict(name=name,number=identity,selected=code in selected,valid=0)
        for r,x in issued.items():
            record=qcs[code][r]
            passed=valid(x,h,r);obj['valid']+=passed
            assert passed==(record['passed']=='true')
            if code in info:assert passed
            if code.startswith('H') and code!='H':assert x[:2]==base['H'][r][:2]
            def highest(k):
                return grades[max([0]+[j for j in range(1,7) if any((int(h[r])-int(y))%10**j==0 for y in x[:k])])]
            tickets.writerow([code,identity,r,h[r],*x,*[record[a] for a in ['d12','d23','d34','passed']],highest(2),highest(4)])
        for key,lo,hi in scope:
            groups=wins(issued,h,lo,hi);v=stats(groups);n=hi-lo+1
            ref=standard[key]['A'];overlay=standard[key]['H']
            mark=conditions(groups,ref,overlay)
            item=dict(v=v,**mark,first2=sorted(groups[5]),first4=sorted(groups[11]),n=n,
                gain=sorted(groups[7]-ref[7]),loss=sorted(ref[7]-groups[7]),aboveH=len(groups[7])>len(overlay[7]))
            if code in selected and key in ('recent','full'):item['interval']=statband(groups[7],ref[7],n)
            if key in ('build','early','dev') and code in info:assert v==info[code]['total' if key=='build' else key]
            for k in (0,6):
                size=2 if k==0 else 4
                table.writerow([code,name,identity,code in selected,f'{lo}~{hi}',n,size,*v[k:k+6],n-v[k],' '.join(map(str,sorted(groups[k+5])))])
                if key in ('recent','full') and code in info:
                    for j in range(k,k+6):
                        for against in ('A','H'):
                            z=standard[key][against][j]
                            new=sorted(groups[j]-z);lost=sorted(z-groups[j])
                            delta.writerow([code,against,f'{lo}~{hi}',size,grades[j-k+1],len(z),v[j],len(new),len(lost),v[j]-len(z),' '.join(map(str,new)),' '.join(map(str,lost))])
            obj[key]=item
        records[code]=obj
with output('trials','코드 계열 번호 대표 시도수 압축전중복제외 후보수 개발점수 시작UTC 종료UTC') as out:
    for code,cf in info.items():
        csv.writer(out).writerow([code,label(code),cf['id'],code in selected,cf['attempts'],cf['distinct'],cf['shortlist'],cf['score'],*[datetime.datetime.fromtimestamp(cf[k],datetime.timezone.utc).isoformat() for k in ['start','stop']]])
metadata=dict(selected=selected,models=records,attempts=frozen['attempts'],distinct=frozen['distinct'],opened=opened,locked=frozen['time'],lockHash=sha('frozen.json'))
Path('metrics.json').write_text(json.dumps(metadata,indent=2,ensure_ascii=False))
for name in list(base)+selected:
    obj=records[name];print(name,obj['number'],obj['valid'],obj['full']['v'],obj['recent']['v'],'kept',obj['recent']['first4'],'added',obj['recent']['gain'],'lost',obj['recent']['loss'])
for k in 'RBH':
    print(k,'pass recent',[c for c in info if c.startswith(k) and records[c]['recent']['basic']],'pass both',[c for c in info if c.startswith(k) and records[c]['recent']['basic'] and records[c]['full']['basic']],'strong recent',[c for c in info if c.startswith(k) and records[c]['recent']['strong']])
