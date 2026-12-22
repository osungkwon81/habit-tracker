"""Paired draw-level analysis. All simulation results are kept out of model selection."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,hashlib,statistics,operator,random,json

ROOT=Path(__file__).resolve().parent
A,B=41889307,54063597
SIX=77088619
OFF=72005883
DYNAMIC=75031245
NUMBERS=list(range(9,3,-1))

def read(name):return json.loads((ROOT/name).read_text())
def write(name,data):
    with (ROOT/name).open('x') as f:json.dump(data,f,separators=(',',':'),ensure_ascii=False)
def rows(name):
    with (ROOT/name).open() as f:
        for row in csv.DictReader(f):yield {k:float(v) if k=='seconds' else int(v) for k,v in row.items()}
def indexed(name,key='id'):return {r[key]:r for r in rows(name)}
def digest(file):return hashlib.sha256((ROOT/file).read_bytes()).hexdigest()
def rate(n,m):return round(100*n/m,6)
def asc(a):return all(x<y for x,y in zip(a,a[1:]))
def passed(e):
    return e['hits']>180 and asc([e[f'b{j}'] for j in range(1,5)]) and asc([e[f't{j}'] for j in range(1,4)])
def report_ties(t):
    assert [e['seed'] for e in t]==list(range(256))
    a=[e['hits'] for e in t]
    return dict(low=min(a),median=statistics.median(a),high=max(a),over=sum(v>=181 for v in a),
                goal=sum(passed(e) for e in t),all=sum(passed(e) and e['total2']>=190 and e['t1']+e['t2']+e['t3']>=104 for e in t))
def intervals(series):
    # Resample 9-draw circular blocks, keeping the last partial block at its exact length.
    n=len(next(iter(series.values())))
    assert all(len(v)==n for v in series.values())
    count=100000
    r=random.Random(34520261216)
    blocks,rest=divmod(n,9)
    draws=[(operator.itemgetter(*(r.randrange(n) for j in range(blocks))),r.randrange(n)) for i in range(count)]
    out={}
    for key,values in series.items():
        loop=values+values
        full=[sum(loop[j:j+9]) for j in range(n)]
        partial=[sum(loop[j:j+rest]) for j in range(n)]
        samples=sorted(sum(fn(full))+partial[k] for fn,k in draws)
        def pair(m):
            end=int(count*.025/m)
            return [rate(samples[end],n),rate(samples[-end-1],n)]
        out[key]=dict(delta=rate(sum(values),n),ci=pair(1),adjusted=pair(len(series)))
    return out
def analyze():
    for item in (ROOT/'lock.sha256').read_text().splitlines():
        sig,file=item.split('  ')
        assert digest(file)==sig
    p=read("plan.json");cnt=next(rows("overall.csv"));family=indexed('families.csv','family')
    cfg=indexed("checked.csv")|indexed("active.csv")
    active={k:e['id'] for k,e in indexed("active.csv",'family').items()}
    effects=indexed('effects.csv')
    chosen=cnt['post']
    assert chosen==77125197 and cnt['tried']==sum(e['tried'] for e in family.values())
    assert cfg[chosen]['leadWeight']==24 and cfg[chosen]['tailWeight']==8
    for j in ['typeA','typeB','switchAt','leadWeight','tailWeight']:assert cfg[chosen][j]==cfg[OFF][j]
    eligible=[i for i in cfg if passed(cfg[i])]
    assert len(eligible)==cnt['goal']
    actual=[-1]
    for idx,line in enumerate((ROOT/'../unified-500-345/history.txt').read_text().splitlines()[1:],1):
        num,g,code=line.split();assert int(num)==idx and len(code)==6
        actual.append(int(code[-1]))
    assert len(actual)==346
    data=defaultdict(dict)
    for name in ('paths.csv','active-paths.csv'):
        for row in rows(name):
            i=row['id'];r=row['round']
            assert row['y']==actual[r] and row['prev']==actual[r-1]
            z=[row['s'+str(x)] for x in NUMBERS]
            assert all(v.bit_count()==k and 0<=v<1024 for v,k in zip(z,NUMBERS))
            if r in data[i]:
                assert data[i][r]==z
            else:data[i][r]=z
    assert set(data)==set(cfg)|{A,B}
    for i,d in data.items():
        assert sorted(d)==list(range(2,346))
        if i not in cfg or cfg[i]['family']!=4:assert all(all((a&b)==b for a,b in zip(z,z[1:])) for z in d.values())
    baselineGroup=lambda l,h:sum(actual[j]!=actual[j-1] for j in range(l,h+1))
    def measure(i,l,h):
        s=[0]*6;surv=[0]*6;restored=[0]*6
        for r in range(l,h+1):
            bit=1<<actual[r];alive=True
            for j,mask in enumerate(data[i][r]):
                hit=bool(bit&mask)
                s[j]+=hit;alive=alive and hit;surv[j]+=alive;restored[j]+=hit and not alive
        return dict(n=h-l+1,stages=s,continuous=surv,returned=restored)
    def hits(i,lo,hi):return [int(bool(data[i][r][-1]&(1<<actual[r]))) for r in range(lo,hi+1)]
    ties=defaultdict(list)
    for e in rows('tie-check.csv'):ties[e['id']].append(e)
    results={}
    for i,v in data.items():
        periods=[measure(i,k,k+81)['stages'][5] for k in [18,100,182,264]]
        latter=[measure(i,k,k+62)['stages'][5] for k in [157,220,283]]
        overall=measure(i,18,345)
        late=measure(i,157,345)
        from2=measure(i,2,345)
        if i in cfg:
            setting=cfg[i]
            assert setting['hits']==overall['stages'][5]==sum(periods)==effects[i]['hits']
            assert from2['stages'][5]==setting['total2']
            assert sum(overall['stages'][:5])==setting['sum5to9']
            assert periods==[setting['b'+str(j)] for j in range(1,5)]
            assert latter==[setting['t'+str(j)] for j in range(1,4)]
        h=hits(i,18,345)
        results[i]=dict(overall=overall,late=late,from2=from2,train=sum(h[:139]),periods=periods,latter=latter,
            quarters=[sum(hits(i,k,k+85)) for k in [2,88,174,260]],r16=sum(h[-16:]),r32=sum(h[-32:]),r52=sum(h[-52:]),
            last16out=[sum(hits(i,k,k+46)) for k in (157,220,283)],
            longestMiss=max(map(len,''.join(str(x) for x in h).split('1'))),tie=report_ties(ties[i]) if i in ties else None,
            activePrevious=sum(bool(v[r][-1]&(1<<actual[r-1])) for r in range(18,346)))
    assert results[A]['overall']['stages']==[305,281,262,228,198,167]
    assert results[B]['overall']['stages']==[305,275,249,216,186,166]
    def paired(i,j,l,h):return [x-y for x,y in zip(hits(i,l,h),hits(j,l,h))]
    def contrast(i,j):
        diff=paired(i,j,18,345)
        return dict(gain=diff.count(1),lost=diff.count(-1),delta=sum(diff),same=sum(data[i][r][-1]==data[j][r][-1] for r in range(18,346)),
                    added=[r for r,d in enumerate(diff,18) if d==1],removed=[r for r,d in enumerate(diff,18) if d==-1])
    changes={j:contrast(chosen,j) for j in [A,B,OFF,DYNAMIC,SIX,family[2]['post']]}
    assert changes[OFF]['gain']==effects[chosen]['gained'] and changes[OFF]['lost']==effects[chosen]['lost']
    assert len({tuple(data[i][r][-1] for r in range(18,346)) for i in eligible})==cnt['goal4']
    ciLocked=intervals({str(f)+'/'+str(j):paired(family[f]['locked'],j,157,345) for f in family for j in [A,B]})
    ciPost=intervals({str(j):paired(chosen,j,18,345) for j in [A,B,OFF]})
    examined=[A,B,*[active[k] for k in range(1,8)],SIX,OFF,cnt['locked'],family[7]['maxID']]
    display=list(dict.fromkeys(examined+eligible+[e['locked'] for e in family.values()]+[e['anchor'] for e in family.values()]+list(cfg)))
    assert set(display)==set(data)
    with (ROOT/'rounds.csv').open('x',encoding='utf-8-sig',newline='') as output:
        file=csv.writer(output)
        file.writerow(['방법','회차','직전','당첨 끝자리',*[str(n)+'개 후보' for n in NUMBERS],'정답이 처음 빠진 단계','정답 복구 후 최종 적중','최종 적중'])
        for i in examined:
            for r in range(2,346):
                path=data[i][r];flags=[bool(m&(1<<actual[r])) for m in path]
                file.writerow([i,r,actual[r-1],actual[r],*[' '.join(str(x) for x in range(10) if mask&(1<<x)) for mask in path],
                    NUMBERS[flags.index(False)] if False in flags else '없음',int(False in flags and flags[-1]),int(flags[-1])])
    context=dict(ids=display,rounds=actual,sets={i:[data[i][j] for j in range(2,346)] for i in display})
    summary=dict(count=cnt,methods=results,settings=cfg,families=family,active=active,qualifying=eligible,comparisons=changes,
        effects=effects,lockedIntervals=ciLocked,postIntervals=ciPost,history=[baselineGroup(l,345) for l in [18,157,2]])
    for i in examined:
        s=results[i]
        print(i,s['overall']['stages'],s['overall']['continuous'][-1],s['periods'],s['latter'],s['from2']['stages'][5],s['r16'],s['r32'],
              None if not s['tie'] else s['tie']['goal'])
    print("Lead changes vs fixed",changes[OFF],"CI",ciPost,"Ties at 6",results[SIX]['tie'])
    write('measured.json',summary);write('chart-data.json',context)
if __name__=='__main__':analyze()
