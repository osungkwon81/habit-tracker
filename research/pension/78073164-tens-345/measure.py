from pathlib import Path
from collections import defaultdict
import statistics,csv,json,hashlib,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'eight-directions-345'))
from summarize import intervals

def rows(name):
    with (root/name).open() as f:
        for e in csv.DictReader(f):yield {k:float(v) if k=='seconds' else int(v) for k,v in e.items()}
def read(name):return json.loads((root/name).read_text())
def save(name,obj):
    with (root/name).open('x') as f:json.dump(obj,f,ensure_ascii=False,separators=(',',':'))
def digest(path):return hashlib.sha256((root/path).read_bytes()).hexdigest()
def rising(x):return all(a<b for a,b in zip(x,x[1:]))
def splits(v):return [[v[f'{code}{j+1}'] for j in range(n)] for code,n in [('b',4),('t',3),('q',4)]]
def goal(e):return e['all']>=19 and e['full']>=20 and all(rising(s) for s in splits(e))
def convert(e):return goal(e) and all(rising([n/d for n,d in zip(x,y)]) for x,y in zip(splits(e),[[40,45,47,54],[32,40,41],[42,44,51,55]]))
def result(group):
    x=[e['all'] for e in group]
    return dict(n=len(x),lo=min(x),mid=statistics.median(x),hi=max(x),goal=sum(goal(e) for e in group),conv=sum(convert(e) for e in group))
def measure():
    for row in (root/'lock.sha256').read_text().splitlines():
        h,name=row.split('  ');assert h==digest(name)
    prior=next(rows('results.csv'));cut=next(rows('cut-results.csv'))
    cases={e['id']:e for file in ('roster.csv','cut-roster.csv') for e in rows(file)}
    locks={v['id']:v for v in rows('locked.csv')}
    hist=[None]+[int(line.split()[2][-2:]) for line in (root/'../unified-500-345/history.txt').read_text().splitlines()[1:]]
    assert len(hist)==346
    archive={e['round']:e['s4'] for e in rows('../ending-blends-345/extra-paths.csv') if e['id']==78073164}
    data=defaultdict(dict);trials=defaultdict(list);neighbors=defaultdict(list);short=defaultdict(dict);expected=defaultdict(dict)
    for e in rows('suffixes.csv'):
        i,r=e['id'],e['round'];a=[e[k] for k in ('one','two','three','four')]
        assert hist[r]==e['answer'] and r not in data[i]
        assert len(set(x%10 for x in a))==4 and sum(1<<(x%10) for x in a)==archive[r]
        assert e['hit6']==int(hist[r] in a) and e['hit7']==(archive[r]>>(hist[r]%10)&1)
        data[i][r]=a
    for e in rows('ties.csv'):trials[e['id']].append(e)
    for e in rows('neighbors.csv'):
        if e['first'] or e['second']:neighbors[e['id']].append(e)
    for e in rows('shortlist.csv'):
        i,r,u=e['id'],e['round'],e['unit']
        assert 10*e['selected']+u in data[i][r] and e['shortlist']>>e['selected']&1
        if hist[r]%10==u:short[i][r]=e['shortlist']>>(hist[r]//10)&1
        expected[i][r,u]=e['shortlist']
    ref=[0,0]+[archive[r]>>(hist[r]%10)&1 for r in range(2,346)]
    assert [sum(ref[k:]) for k in (2,18,157)]==[192,186,113]
    assert [[sum(ref[k:k+span]) for k in range(first,346,span)] for first,span in [(18,82),(157,63),(2,86)]]==[[40,45,47,54],[32,40,41],[42,44,51,55]]
    diff={};models={}
    for i,x in cases.items():
        assert sorted(data[i])==list(range(2,346)) and len(trials[i])==256
        flags=[0,0]+[int(hist[r] in data[i][r]) for r in range(2,346)]
        assert [sum(flags[lo:]) for lo in [2,18]]==[x['full'],x['all']]
        assert [[sum(flags[k:k+size]) for k in range(start,346,size)] for start,size in [(18,82),(157,63),(2,86)]]==splits(x)
        if i in locks:
            assert sum(flags[18:157])==locks[i]['hits']
            diff[str(i)]=[[100*flags[r]-10*ref[r] for r in range(157,346)]]
        tie=result(trials[i]);nb=result(neighbors[i]) if neighbors[i] else None
        if nb:assert nb['n']==80
        models[i]=dict(setting=x,late=sum(flags[157:]),train=sum(flags[18:157]),r16=sum(flags[-16:]),r32=sum(flags[-32:]),r52=sum(flags[-52:]),
            hits=[r for r in range(2,346) if flags[r]],short=sum(b for r,b in short[i].items() if r>=18) if short[i] else None,
            tie=tie,neighbors=nb,up=goal(x),converted=convert(x),paths=list(data[i].values()))
    assert len(diff)==16
    ci=intervals(diff)
    focus=[90621369,92087369,96461899,99605399,101310392,98169374]
    with (root/'rounds.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['방식','회차','정답 끝 두 자리','고정 끝자리','세트 1','세트 2','세트 3','세트 4','결과','정답 끝자리의 십의 자리 압축 후보'])
        for i in focus:
            for r,a in data[i].items():
                u=hist[r]%10;mask=expected[i].get((r,u),0)
                w.writerow([i,r,f'{hist[r]:02}',' '.join(str(v%10) for v in a),*[f'{v:02}' for v in a],
                    '6등 이상' if hist[r] in a else '7등' if ref[r] else '미당첨',' '.join(str(j) for j in range(10) if mask>>j&1)])
    for i in focus+[prior['locked']]:
        m=models[i];print(i,m['train'],m['late'],m['r16'],m['r32'],m['r52'],m['short'],m['tie'])
    print('Selected later',sum(models[i]['late']>11.3 for i in locks),sum(rising(splits(cases[i])[1]) for i in locks),'adjusted',sum(s['adjusted'][0]>0 for s in ci.values()))
    print('best',max(locks,key=lambda k:models[k]['late']))
    save('measured.json',dict(initial=prior,cut=cut,locked=list(locks),models=models,focus=focus,ref=ref,hist=hist,bands=ci))
if __name__=='__main__':measure()
