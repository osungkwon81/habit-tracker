import json,csv,sys,math,statistics as stat,hashlib,datetime
from pathlib import Path
from collections import Counter
prev=Path('../install-a-345')
blocks=[(2,30),(31,93),(94,156),(157,219),(220,282),(283,345),(2,345),(31,282)]
def read(f):return json.loads(Path(f).read_text())
def save(name,d):
    with open(name,'x') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rows(path):
    with open(path,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def unpack(name):
    return {int(r):t for r,*t in (s.split() for s in Path(name).read_text().splitlines())}
def data():
    assert sha(prev/'history.dat')=='147c9d51f45855e18a60128a7b1b987863d872af6b0f52294143f1cac1f077ad'
    assert sha(prev/'frozen.dat')=='cf06cd5d415f088e1402686958eb17b15c7ac2a888708b307701fac81c3168a9'
    return {k:v[0] for k,v in unpack(prev/'history.dat').items()},unpack(prev/'frozen.dat')
def level(x,y):return max((j for j in range(1,7) if x[-j:]==y[-j:]),default=0)
def grade(t,y):return max(level(x,y) for x in t)
def sequence(t,y):
    return {r:[grade(row[:k],y[r]) for k in [2,4]] for r,row in t.items()}
def aggregate(d):
    return [[sum(d[r][k]>=j for r in range(a,b+1)) for k in [0,1] for j in range(1,7)] for a,b in blocks]
def paths(i):return {int(row['round']):[row['set'+str(k)] for k in range(1,5)] for row in rows(f'paths{i}.csv')}
def changes(ref,test,a,b,k,j):
    flags=[int(test[r][k]>=j)-int(ref[r][k]>=j) for r in range(a,b+1)]
    n=len(flags);d=sum(flags);se=stat.stdev(flags)/math.sqrt(n)
    return dict(gain=flags.count(1),loss=flags.count(-1),diff=d,pp=100*d/n,low=100*(d/n-1.96*se),high=100*(d/n+1.96*se))
def critical(ref,test):
    key={0,1,5,6,7,11}
    if any(test[i]<ref[i] for i in (6,7,11)):return False
    return (any(test[i]>ref[i] for i in (6,7,11)) or
            (all(test[i]>=ref[i] for i in key) and any(test[i]>ref[i] for i in (0,1,5))))
def check(i):
    y,ref=data();t=paths(i)
    cases=read(f'case{i}.json')
    assert list(t)==list(range(2,346)) and all(len(set(x[-1] for x in row))==4 for row in t.values())
    assert all(len(x)==6 and x.isdigit() for row in t.values() for x in row)
    a=sequence(ref,y);g=sequence(t,y)
    orig=aggregate(a);res=aggregate(g)
    assert orig[6]==[87,16,6,4,4,4,192,37,13,10,10,10]
    output=rows(f'repeats{i}.csv')
    assert len(output)==144*8
    cells={}; indicators=[p+s for p in 'pf' for s in '765431']
    for row in output:
        b,s=int(row['period']),int(row['repeat'])
        cells[s,b]=v=[int(row[k]) for k in indicators]
        assert all(x<=z for x,z in zip(v[:6],v[6:]))
        if s==0:assert v==res[b]
    assert len(cells)==8*144
    for s in range(144):
        for j in range(12):
            assert cells[s,6][j]==sum(cells[s,b][j] for b in range(6))
            assert cells[s,7][j]==sum(cells[s,b][j] for b in range(1,5))
    def means(first,end):
        return [[stat.mean(cells[s,b][j] for s in range(first,end)) for j in range(12)] for b in range(8)]
    avg=means(16,144)
    winners=[s for s in range(16,144) if all(critical(orig[b],cells[s,b]) for b in (5,6))]
    lock=Path(f'chosen{i}.dat').read_text().splitlines()
    when,idx,n,distinct,h1,h2=map(int,lock[0].split())
    end=read("plan.json")['checkpoints'][i-1]
    assert abs(when-end)<=95 and n>=distinct>0
    lead=rows(f'leaders{i}.csv')[-1]
    assert int(lead['id'])==idx and [int(lead['arg'+str(j)]) for j in range(16)]==list(map(int,lock[1].split()))
    compare={p:[changes(a,g,*blocks[b],k,j) for k in (0,1) for j in range(1,7)] for p,b in [('later',5),('all',6)]}
    first=[[r for r in g if g[r][k]==6] for k in [0,1]]
    alt=all(critical(orig[b],res[b]) and critical(orig[b],avg[b]) for b in (5,6))
    ids=['plan.json',f'case{i}.json','base.hpp','search.hpp',f'case{i}.cpp',f'chosen{i}.dat',f'paths{i}.csv',f'repeats{i}.csv']
    doc=dict(phase=i,method=cases,reviewed=now(),frozen=when,id=idx,tried=n,distinct=distinct,parameters=list(map(int,lock[1].split())),
          primary=res,mean=avg,trainseeds=means(0,16),A=orig,changes=compare,first=first,
          promising=alt,seedPass=len(winners),evidence={p:sha(p) for p in ids})
    save(f'review{i}.json',doc)
    print(i,cases['name'],'attempts,unique,id',n,distinct,idx,'pass',alt,len(winners))
    for b in [7,5,6]:print(blocks[b],res[b],'mean',[round(v,3) for v in avg[b]])
    print('first',first,'parameters',lock[1])
    print('7+ sections',[(x[0],x[6]) for x in res[:6]])
if __name__=='__main__':check(int(sys.argv[1]))
