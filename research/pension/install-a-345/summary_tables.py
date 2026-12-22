from metrics import *
from archive_audit import tables
from statistics import mean
from collections import defaultdict
names={'A':'고정 A','walk':'매회 재선정 · 사전 대표','wide':'매회 재선정 · 기존 계산식','third':'백의 자리 교체','gate':'백의 자리 조건부 교체','split':'고정 A · 2세트씩','control':'균등 무작위 평균','exclude':'직전 끝자리 제외 평균'}
def distributions():
    a=defaultdict(lambda:[Counter() for i in range(12)])
    with open('controls.csv') as f:
        next(f)
        for line in f:
            mode,seed,start,end,*x=map(int,line.split(','))
            dest=a[mode,start,end]
            for j,c in enumerate(x):dest[j][c]+=1
    def summarize(c):
        assert sum(c.values())==16384
        return round(sum(i*j for i,j in c.items())/16384,5)
    return {name:{str(k):{ 'all':{'cum':[summarize(c) for c in a[mode,2,345][off:off+6]],'n':344},
                       'periods':[{'cum':[summarize(c) for c in a[mode,i,j][off:off+6]],'n':j-i+1} for i,j in periods],
                       'later':{'cum':[summarize(c) for c in a[mode,283,345][off:off+6]],'n':63}}
                     for k,off in [(2,0),(4,6)]} for mode,name in enumerate(['control','exclude'])}
def fix():
    current=rows("compatibility.csv")
    output={}
    for k,label,offset in [(2,'p','originalPair'),(4,'f','originalFour')]:
        numbers=[sum(int(t[label+str(z)]) for t in current)/256 for z in labels[1:]]
        ok=sum(int(t['keptPairFirst' if k==2 else 'keptFourFirst']) for t in current)/256
        assert len(current)==342 and numbers[5]==ok
        output[k]=dict(cum=numbers,original=cumulative([int(t[offset]) for t in current]),kept=ok)
    return dict(differences=sum(int(t['changes']) for t in current),rolls=256,scores=output)
def summarize_tables():
    truth,models=getdata()
    models['wide']=tables('wide.csv')
    fixed=read('core.json')
    stats=fixed['stats']
    stats['wide']=read('wide-stats.json')
    stats.update(distributions())
    for m,table in models.items():assert stats[m]==group(truth,table)
    for n in ['control','exclude']:
        for k in ['2','4']:
            for j in range(6):
                assert abs(sum(x['cum'][j] for x in stats[n][k]['periods'])-stats[n][k]['all']['cum'][j])<1e-4
    split=rows('split.csv')
    audit=read('archive-checks.json')
    assert len(audit)==6 and all(z['identical'] for z in audit)
    assert len(rows('causality.csv'))==14
    counts=[int(s.split('=')[1]) for s in Path('split-summary.txt').read_text().split()]
    assert counts[:5]==[344,161,161,94,215000] and counts[6:]==[0,88064]
    grade=['미당첨','7등','6등','5등','4등','3등','1등']
    data=[]
    for row in split:
        r=int(row['round'])
        entry={'r':r,'y':truth[r],'gaps':[int(row['gap'+x]) for x in ['12','23','34']]}
        for m in ['A','walk','wide','third','gate']:
            t=models[m][r]
            entry[m]=[best(t[:2],truth[r]),best(t,truth[r]),*t]
        data.append(entry)
    with open('comparison.csv','x',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['방법','구간','회차 수','세트 수',*[str(g)+'등 이상' if g>1 else '1등' for g in labels[1:]],
                    *['최고 '+g for g in grade]])
        for m,title in names.items():
            for k in ['2','4']:
                st=stats[m][k]
                for ix,v in enumerate([st['all']]+st['periods']):
                    a,b=periods[ix-1] if ix else (2,345)
                    exact=v['exact'] if 'exact' in v else [round(v['n']-v['cum'][0],5)]+[round(i-j,5) for i,j in zip(v['cum'],v['cum'][1:]+[0])]
                    w.writerow([title,str(a)+'~'+str(b),v['n'],k,*v['cum'],*exact])
    with open('issue-check.csv','x',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['회차','당첨번호','A 1세트','A 2세트','A 3세트','A 4세트','A 첫 2세트','A 첫 4세트','1·2번 차이','3·4번 차이',
                    '첫 묶음 통과','두 묶음 통과','매회 재선정 첫 2세트','매회 재선정 첫 4세트','이전 계산식 첫 2세트','이전 계산식 첫 4세트',
                    '이전 계산식 1세트','이전 계산식 2세트','이전 계산식 3세트','이전 계산식 4세트','백의 자리 교체 첫 2세트','백의 자리 교체 첫 4세트'])
        for e in data:
            a,_,b=e['gaps']
            w.writerow([e['r'],e['y'],*e['A'][2:],*[grade[x] for x in e['A'][:2]],a,b,'통과' if a>=3 else '거부','통과' if min(a,b)>=3 else '거부',
                *[grade[x] for m in ('walk','wide') for x in e[m][:2]],*e['wide'][2:],*[grade[x] for x in e['third'][:2]]])
    saved=read('sales.json')
    conserve=fix()
    s=dict(names=names,periods=periods,stats=stats,rounds=data,compatible=fixed['compatible'],sales=saved,compat=conserve,split=counts)
    for k in ('2','4'):
        print(k,'A periods',*[a['cum'] for a in stats['A'][k]['periods']])
        print(k,'controls',stats['control'][k]['all']['cum'],stats['exclude'][k]['all']['cum'])
        print(k,'replacement', [v[-1] for v in saved[k]['A5']['all']['detail']])
    save('tables.json',s)
if __name__=='__main__':summarize_tables()
