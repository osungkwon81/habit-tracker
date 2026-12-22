from summary import *

def strict(v):
    return passed(v) and v['total2']>=190 and sum(v['t'+str(i)] for i in range(1,4))>=104 and asc([v['q'+str(i)] for i in range(1,5)])
def analyzeExtra():
    summary=next(rows("fine-summary.csv"));locked=summary['best']
    settings=indexed("fine-checked.csv")|indexed("extra-checked.csv")
    observed=defaultdict(dict);tie=defaultdict(list)
    draws=read('chart-data.json')['rounds']
    for stem in ["fine","extra"]:
        for e in rows(stem+'-paths.csv'):
            i=e['id'];r=e['round'];assert e['y']==draws[r] and e['prev']==draws[r-1]
            assert r not in observed[i]
            z=observed[i][r]=[e['s'+str(j)] for j in NUMBERS]
            assert all(x.bit_count()==n for x,n in zip(z,NUMBERS))
            assert all(x&y==y for x,y in zip(z,z[1:])) and not z[0]&(1<<e['prev'])
        for row in rows(stem+'-ties.csv'):tie[row['id']].append(row)
    passedIds=sorted([k for k in settings if strict(settings[k])],key=lambda i:(-settings[i]['hits'],-settings[i]['total2'],i))
    assert len(passedIds)==summary['passed'] and passedIds[0]==78073164
    snapshots={};sets={}
    for i,x in settings.items():
        assert sorted(observed[i])==list(range(2,346))
        path=sets[i]=[observed[i][r] for r in range(2,346)]
        def stat(lo,hi):
            return [sum((observed[i][r][j]>>draws[r])&1 for r in range(lo,hi+1)) for j in range(6)]
        stages=stat(18,345);whole=stat(2,345);later=stat(157,345)
        assert stages[-1]==x['hits'] and whole[-1]==x['total2']
        part=[stat(k,k+81)[-1] for k in (18,100,182,264)]
        recent=[stat(k,k+62)[-1] for k in (157,220,283)]
        full=[stat(k,k+85)[-1] for k in (2,88,174,260)]
        for code,v in [('b',part),('t',recent),('q',full)]:assert [x[code+str(j+1)] for j in range(len(v))]==v
        sensitivity=report_ties(tie[i])
        sensitivity['strict']=sum(map(strict,tie[i]))
        snapshots[i]=dict(overall=dict(n=328,stages=stages,continuous=stages),late=dict(n=189,stages=later,continuous=later),
            from2=dict(n=344,stages=whole,continuous=whole),periods=part,latter=recent,quarters=full,train=stages[-1]-later[-1],
            tie=sensitivity,r16=stat(330,345)[-1],r32=stat(314,345)[-1],r52=stat(294,345)[-1])
        if i in passedIds:print(i,stages,whole[-1],later[-1],sensitivity['goal'],sensitivity['strict'],snapshots[i]['r16'])
    for j in (0,16):
        unique=len({tuple(tuple(m) for m in sets[k][j:]) for k in passedIds})
        unique4=len({tuple(m[-1] for m in sets[k][j:]) for k in passedIds})
        print('unique from',j+2,unique,unique4)
        summary['paths'+str(j+2)]=unique;summary['final'+str(j+2)]=unique4
    with (ROOT/'additional-rounds.csv').open('x',encoding='utf-8-sig',newline='') as f:
        output=csv.writer(f)
        output.writerow(['추가 방식','회차','직전 끝자리','당첨 끝자리',*[f'{n}개 후보' for n in NUMBERS],'최종 적중'])
        for i in passedIds:
            for r in range(2,346):
                masks=observed[i][r]
                output.writerow([i,r,draws[r-1],draws[r],*[' '.join(str(j) for j in range(10) if m&(1<<j)) for m in masks],int(bool(masks[-1]&(1<<draws[r])))])
    write('additional.json',dict(models=snapshots,settings=settings,passed=passedIds,summary=summary,sets=sets))
if __name__=='__main__':analyzeExtra()
