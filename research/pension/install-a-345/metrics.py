from input import *
from collections import Counter
labels=[0,7,6,5,4,3,1]
periods=[(2,30),(31,93),(94,156),(157,219),(220,282),(283,345)]
def tickets(p):
    return {int(r):v for r,*v in (s.split() for s in Path(p).read_text().splitlines())}
def level(v,y):
    return max((k for k in range(1,7) if y.endswith(v[-k:])),default=0)
def best(nums,y):return max([0]+[level(x,y) for x in nums])
def cumulative(v):
    return [sum(x>=k for x in v) for k in range(1,7)]
def frequency(v):return [v.count(k) for k in range(7)]
def getdata():
    truth=wins()
    models={'A':original()}
    assert models['A']==tickets('replayed.dat')
    split=rows('split.csv')
    models['split']={int(v['round']):[v['set'+str(k)] for k in range(1,5)] for v in split}
    assert models['split']==models['A']
    models['walk']={int(x['round']):[x['set'+str(k)].zfill(6) for k in range(1,5)] for x in rows('reselected.csv')}
    new=tickets('third-output.dat')
    models['third']={r:v[:4] for r,v in new.items()}
    models['gate']={r:v[4:] for r,v in new.items()}
    for key,table in models.items():
        assert list(table)==list(range(2,346))
        for r,v in table.items():
            assert len(v)==4 and all(x.isdigit() and len(x)==6 for x in v)
            assert sorted(set(x[-1] for x in v))==[x[-1] for x in v]
            if key in ('third','gate'):
                assert all(a[-2:]==b[-2:] for a,b in zip(models['A'][r],v))
    return truth,models
def summarize(truth,model,start=2,end=345,k=4):
    ranks=[best(model[r][:k],truth[r]) for r in range(start,end+1)]
    return dict(cum=cumulative(ranks),exact=frequency(ranks),n=len(ranks))
def group(truth,table):
    return {str(k):{'all':summarize(truth,table,2,345,k),'train':summarize(truth,table,2,282,k),
       'later':summarize(truth,table,283,345,k),'periods':[summarize(truth,table,i,j,k) for i,j in periods]} for k in (2,4)}
def compile_results():
    truth,models=getdata()
    stats={k:group(truth,v) for k,v in models.items()}
    for kind,item in stats.items():
        print(kind,*[item[k][period]['cum'] for period in ['all','later'] for k in ('2','4')])
    assert stats['A']==stats['split']
    assert stats['third']['4']['train']['cum'][2]==12 and stats['third']['2']['train']['cum'][2]==6
    assert stats['A']['4']['later']['cum']==[41,12,5,5,5,5]
    a=models['A'];split={int(v['round']):v for v in rows('split.csv')}
    compatible={}
    for k,j in [(2,'firstOK'),(4,'allOK')]:
        for r,row in split.items():
            g=[diff(x,y) for x,y in zip(a[r],a[r][1:])]
            assert g==[int(row['gap'+s]) for s in ('12','23','34')]
            assert (row[j]=='true')==(g[0]>=3 and (k==2 or g[2]>=3))
        ok=[r for r,x in split.items() if x[j]=='true']
        winners=[r for r in a if truth[r] in a[r][:k]]
        compatible[k]=dict(passCount=len(ok),failed=len(a)-len(ok),first=winners,allowedFirst=[r for r in winners if r in ok],
            passed=cumulative([best(a[r][:k],truth[r]) for r in ok]),
            blocked=cumulative([best(a[r][:k],truth[r]) for r in a if r not in ok]))
    print('pairs',compatible)
    save('core.json',dict(stats=stats,compatible=compatible))
    with open('rounds.csv','x',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['비교','회차','당첨번호','1세트','2세트','3세트','4세트','첫 2세트 최고','첫 4세트 최고','첫 묶음 간격 통과','양쪽 묶음 간격 통과'])
        for key,title in [('A','기준 A 및 2+2'),('walk','매회 여섯 자리 재선정'),('third','백의 자리 교체'),('gate','백의 자리 조건부 교체')]:
            for r,t in models[key].items():
                ok=diff(*t[:2])>=3
                w.writerow([title,r,truth[r],*t,*[str(x)+'등' if x else '미당첨' for x in [labels[best(t[:k],truth[r])] for k in (2,4)]],
                            int(ok),int(ok and diff(*t[2:])>=3)])
if __name__=='__main__':compile_results()
