from collections import Counter
from pathlib import Path
import csv, json, sys, hashlib, statistics

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'eight-directions-345'))
import summarize as resampling

def read(name):
    return json.loads((ROOT/name).read_text())

def save(name,data):
    with (ROOT/name).open('x',encoding='utf-8') as out:
        json.dump(data,out,ensure_ascii=False,separators=(',',':'))

def csv_rows(file):
    with (ROOT/file).open() as src:
        for entry in csv.DictReader(src):
            yield {k:int(v) for k,v in entry.items()}

def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()

plan=read('plan.json')
history=ROOT/plan['input']
assert digest(history)==plan['sha256']
draws={}
for line in history.read_text().splitlines()[1:]:
    r,g,n=line.split()
    counts=Counter(n).values()
    draws[int(r)]=[int(g),n,4 if max(counts)>=3 else sum(v==2 for v in counts)]
assert list(draws)==list(range(1,346))
def signature(r):return draws[r][2]
def sums(rows):
    combined=Counter()
    for row in rows: combined.update(row)
    return dict(combined)
def rate(row,k):
    return row[k]/row['n']*1000

def load(panel,size):
    rows=[{} for _ in range(5)]
    events=[set() for _ in range(5)]
    for e in csv_rows(panel+'.csv'):
        idx,r=e.pop('method'),e.pop('round')
        assert e['n']==size and r not in rows[idx]
        assert e['pair_batches']==size and e['sixth']+e['seventh']==e['multi']+e['any']
        if idx in (1,2,3): assert e['triple']==0
        if idx in (2,3): assert e['pair3']==0
        if idx==3: assert e['unique']==0
        e['total']=e['seventh']+e['sixth']
        rows[idx][r]=e
    for e in csv_rows(panel+'-first.csv'):
        events[e['method']].add((e['round'],e['offset'],e['slot']))
    observed={(r,s,p) for r,s,p in events[0] if r>=157}
    prior='reference' if panel=='A' else 'repeat-reference'
    original=set()
    for l in (ROOT.parent/'hybrid-346-345'/(prior+'-first.txt')).read_text().splitlines():
        k,r,s,p=map(int,l.split())
        if k==3019875:original.add((r,s,p))
    assert original==observed
    for idx,arm in enumerate(rows):
        assert list(arm)==list(range(18,346))
        per_draw=Counter(r for r,_,_ in events[idx])
        assert all(row['first']==per_draw[r] for r,row in arm.items())
    return rows,events

def compare(rows,keys,controls,fields):
    series={}
    for k in keys:
        for ctl in controls:
            for f in fields:
                series[f'{k}/{ctl}/{f}']=[[rate(rows[k][r],f)-rate(rows[ctl][r],f) for r in range(157,346)]]
    return resampling.intervals(series)

def analyze():
    a,fa=load('A',20480)
    b,fb=load('B',24576)
    allrows=[{r:sums([a[j][r],b[j][r]]) for r in range(18,346)} for j in range(5)]
    def allowed(idx,r):return signature(r) in [range(5),range(4),range(3),(1,2),range(5)][idx]
    def report(lo,hi):
        result=[]
        events=[sorted(hit for hit in fa[j]|fb[j] if lo<=hit[0]<=hi) for j in range(5)]
        base={(r,s) for r,s,p in events[0]}
        for idx,arm in enumerate(allrows):
            cur={(r,s) for r,s,p in events[idx]}
            row=sums(arm[r] for r in range(lo,hi+1))
            assert len(cur)==row['first'] and row['n']==45056*(hi-lo+1)
            assert all(allowed(idx,r) for r,s in cur)
            hits=[dict(round=r,offset=s,slot=p,group=draws[r][0],number=draws[r][1],sameBase=(r,s) in base) for r,s,p in events[idx]]
            result.append(dict(all=row,firstRounds=len(set(r for r,s in cur)),firstEvents=hits,
                firstKept=len(cur&base),firstGained=len(cur-base),firstLost=len(base-cur),
                firstForbidden=sum(not allowed(idx,r) for r,s in base),
                forbiddenDraws=[r for r in range(lo,hi+1) if not allowed(idx,r)],
                A=sums(a[idx][r] for r in range(lo,hi+1)),B=sums(b[idx][r] for r in range(lo,hi+1))))
        return result
    primary=report(157,345)
    full=report(18,345)
    periods=[report(a,b) for a,b in [(157,219),(220,282),(283,345)]]
    intervals=compare(allrows,[1,2,3],[0,4],['any','total','seventh','sixth','multi'])
    data=dict(arms=plan['arms'],primary=primary,full=full,periods=periods,uncertainty=intervals,
        drawShapes={start:Counter(signature(r) for r in range(start,346)) for start in [1,18,157]})
    for start,report_data in [(157,primary),(18,full)]:
        print(start,data['drawShapes'][start])
        for i,e in enumerate(report_data):
            row=e['all']
            print(i,*(round(rate(row,k),4) for k in ['any','total','seventh','sixth','multi']),
                  '1st/kept/lost/dropped by rule/gained/distinct/forbidden draws',row['first'],e['firstKept'],e['firstLost'],e['firstForbidden'],e['firstGained'],e['firstRounds'],len(e['forbiddenDraws']))
    for k in [1,2,3]:
        print(k,intervals[f'{k}/0/any'],intervals[f'{k}/0/sixth'])
    save('filters.json',data)

if __name__=='__main__': analyze()
