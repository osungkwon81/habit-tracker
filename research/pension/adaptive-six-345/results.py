from review import *
from audit import audit
import math
def shadow(i):
    ids=[3,6] if i==6 else list(range(6))
    raw=rows(f'shadow{i}.csv');assert len(raw)==4096*len(ids)
    out={j:[0]*12 for j in ids}
    for r,line in enumerate(raw):
        j=ids[r%len(ids)];assert int(line['model'])==j and int(line['block'])==r//len(ids)
        x=[int(line[c+g]) for c in 'pf' for g in '765431']
        assert all(0<=u<=v<=63 for u,v in zip(x,x[6:]))
        for k,count in enumerate(x):out[j][k]+=count
    return out
def collect(final=True):
    n=6 if final else 5
    y,a=data()
    refs=read('references.json')['results'];origin=refs['A']
    assert aggregate(sequence(a,y))==origin
    docs=[];t={0:a};traces={}
    negative=shadow(5)
    if final:
        other=shadow(6);assert other[3]==negative[3]
        negative.update(other)
    assert negative[3][6:]==negative[0][6:]
    for i in range(1,n+1):
        d=read(f'review{i}.json');d['audit']=read(f'audit{i}.json')
        assert all(sha(p)==q for p,q in d['evidence'].items())
        assert d['A']==origin
        t[i]=paths(i)
        assert aggregate(sequence(t[i],y))==d['primary']
        if i==3:
            assert all(sorted(v)==sorted(a[r]) for r,v in t[i].items())
        if i in (4,5,6):
            for r,v in t[i].items():
                assert t[3][r][:2]==v[:2]
                if i==4:assert len(set(v)&set(t[3][r]))>=3
                else:assert all(j[:-2]+j[-1]==k[:-2]+k[-1] for j,k in zip(t[3][r],v))
        if i>=4:assert negative[3][:6]==negative[i][:6]
        if i in (5,6):assert negative[0][6]==negative[i][6]
        trainStart=rows(f'progress{i}.csv')[0]['time'];d['started']=int(trainStart)
        d['uniqueInReplay']=len({tuple(x[f'{p}{g}'] for p in 'pf' for g in '765431') for x in rows(f'repeats{i}.csv') if x['period']=='6' and int(x['repeat'])>=16})
        docs.append(d)
    for m,table in t.items():
        traces[m]=sequence(table,y)
    chart=[]
    for r in range(2,346):
        chart.append([r,y[r],*[[*traces[j][r],*t[j][r]] for j in range(n+1)]])
    return dict(reviews=docs,negative=negative,shadowCount=4096*63,real=chart,periods=blocks,
       baseline=origin,uniform=refs['control'],excluded=refs['exclude'],referenceAudit=audit(a),
       names=['고정 A']+[d['method']['name'] for d in docs])
def publish(t):
    heads=['7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등']
    with open('comparison.csv','x',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['차수','방식','대표 번호','집계','구간','세트 수',*heads,'미당첨','최고 7등','최고 6등','최고 5등','최고 4등','최고 3등','최고 1등'])
        for i,title in enumerate(t['names']):
            d=t['reviews'][i-1] if i else {}
            studies=[('대표',d['primary'] if i else t['baseline'])]
            if i:studies.append(('추가 난수 128개 평균',d['mean']))
            for group,values in studies:
                for idx in [6,7,5,0,1,2,3,4]:
                    p,q=blocks[idx]
                    for k,x in [(2,0),(4,6)]:
                        v=values[idx][x:x+6]
                        exact=[q-p+1-v[0]]+[a-b for a,b in zip(v,v[1:]+[0])]
                        w.writerow([i if i else 'A',title,d.get('id','A'),group,f'{p}~{q}회',k,*v,*exact])
            for k,x in [(2,0),(4,6)]:
                v=t['negative'][i][x:x+6]
                w.writerow([i if i else 'A',title,d.get('id','A'),'별도 가상 추첨',str(t['shadowCount'])+'회',k,*v,
                     t['shadowCount']-v[0],*[a-b for a,b in zip(v,v[1:]+[0])]])
    with open('rounds.csv','x',encoding='utf-8-sig') as f:
        levels=['미당첨','7등','6등','5등','4등','3등','1등']
        w=csv.writer(f)
        w.writerow(['차수','방식','회차','당첨번호','1세트','2세트','3세트','4세트','첫 2세트 최고','첫 4세트 최고'])
        for r,y,*samples in t['real']:
            for m,sample in enumerate(samples):w.writerow([m or 'A',t['names'][m],r,y,*sample[2:],levels[sample[0]],levels[sample[1]]])
    with open('paired.csv','x',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['차수','구간','세트 수','등급','A보다 더 맞은 회차','A보다 덜 맞은 회차','차이','비율 차이(%p)','참고용 95% 하한','참고용 95% 상한','유의사항'])
        for d in t['reviews']:
            for key,title in [('all','2~345회'),('later','283~345회')]:
                for i,v in enumerate(d['changes'][key]):
                    w.writerow([d['phase'],title,2 if i<6 else 4,heads[i%6],v['gain'],v['loss'],v['diff'],
                          *[round(v[name],3) for name in ('pp','low','high')],'회차별 짝지은 차이의 정규 근사. 후보 선정·반복 대조·시간 의존 미보정. 희귀 등수 및 미래 효과 판정에 사용 불가'])
def build(final):
    t=collect(final)
    print('Discrete ID / 1st / 4-set indicators in actual and virtual draws')
    for i,d in enumerate(t['reviews'],1):
        print(i,d['id'],d['distinct'],d['primary'][6],d['primary'][5],d['promising'],d['audit']['legacyBoth'],[round(t['negative'][i][j]/t['shadowCount']*100,3) for j in (0,1,6,7)])
    print('A virtual',t['negative'][0], 'distinct total',sum(x['distinct'] for x in t['reviews']))
    if final:publish(t)
    html=Path('report.in').read_text().replace('__CONTENT__',json.dumps(t,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')).replace('/* SCRIPT */',Path('viewer.js').read_text())
    with open('report.html' if final else Path(sys.argv[2])/'preview.html','x') as f:f.write(html)
    if final:
        assert len(rows('rounds.csv'))==344*7 and len(rows('comparison.csv'))==222 and len(rows('paired.csv'))==144
        save('complete.json',dict(started=read("plan.json")['start'],finished=now(),counts=[x['distinct'] for x in t['reviews']],
            shadow=t['negative'],eligible=[x['phase'] for x in t['reviews'] if x['promising']],actual=344,synthetic=t['shadowCount']))
        with open('manifest.sha256','x') as f:
            for p in sorted(Path('.').iterdir()):
                if p.is_file() and p.name!='manifest.sha256':print(sha(p),p.name,sep='  ',file=f)
if __name__=='__main__':build(sys.argv[1]=='final')
