"""Aggregate nested survival and diagnostics. Candidate choices come from the archived rankings."""
from pathlib import Path
import csv, math, json, hashlib, statistics, sys
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'eight-directions-345'))
from summarize import intervals

def read(name):return json.loads((ROOT/name).read_text())
def save(name,x):
    with (ROOT/name).open('x') as f:json.dump(x,f,ensure_ascii=False,separators=(',',':'))
def rows(name):
    with (ROOT/name).open() as f:
        for line in csv.DictReader(f):
            yield {k:(v if k in ('hash1','hash2','removed','final4') else float(v) if k=='seconds' else int(v)) for k,v in line.items()}
def byid(name):return {e['id']:e for e in rows(name)}
def digest(name):return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
def strict(a):return all(x<y for x,y in zip(a,a[1:]))
def checkhash():
    for name in ('selection.sha256','trend-lock.sha256'):
        for l in (ROOT/name).read_text().splitlines():
            digest0,path=l.split('  ')
            assert digest(path)==digest0
def width_tests(z):
    return z['all']>164 and z['later']>94 and strict([z[f'b{v}'] for v in range(1,5)]) and strict([z[f't{v}'] for v in range(1,4)])
def diagnostics(rows0):
    h=[e['all'] for e in rows0]
    return dict(n=len(h),low=min(h),high=max(h),median=statistics.median(h),over=sum(x>164 for x in h),
        laterOver=sum(e['later']>94 for e in rows0),both=sum(e['all']>164 and e['later']>94 for e in rows0),
        strict=sum(width_tests(e) for e in rows0) if 'b1' in rows0[0] else None,
        from2=sum(e['from2']>172 for e in rows0) if 'from2' in rows0[0] else None)
def simple(start,end,seq):
    return [sum(seq[r]>=s for r in range(start,end+1)) for s in range(1,7)]
def streak(s):
    return max(map(len,''.join('1' if x==6 else '0' for x in s).split('1')))
def first4(t):return sum(x==6 for x in t)
def getdata():
    checkhash()
    plan=read("plan.json")
    assert digest(plan['history'])==plan['sha256']
    draws=[None]
    for j,row in enumerate((ROOT/plan['history']).read_text().splitlines()[1:],1):
        r,g,num=row.split()
        assert int(r)==j and len(num)==6
        draws.append(int(num[-1]))
    assert len(draws)==346
    noRepeat=[None,None]+[int(draws[r]!=draws[r-1]) for r in range(2,346)]
    assert sum(noRepeat[2:])==321 and sum(noRepeat[18:])==305
    early=byid('locked.csv');after=byid('retrospective.csv');above=byid('above.csv')
    second=byid('trend-locked.csv');trend=byid('trend-roster.csv')
    active={**early,**after,**above,**trend}
    primary=int((ROOT/'locked-counts.txt').read_text().split()[2])
    high=int((ROOT/'retrospective-counts.txt').read_text().split()[2])
    tmain=next(rows('trend-main.csv'))
    preTrend=next(k for k,v in second.items() if v['champion'])
    assert len(early)==len(after)==len(second)==32
    assert primary==max(early,key=lambda k:(early[k]['four'],early[k]['sum5to9'],-k))
    assert high==max(after,key=lambda k:(after[k]['four'],after[k]['sum5to9'],-k))
    raw={k:{} for k in active}
    paths={k:{} for k in active}
    for fn in ('paths.csv','extra-paths.csv','trend-paths.csv'):
        for e in rows(fn):
            k,r=e['id'],e['round']
            assert r not in paths[k] and e['previous']==draws[r-1] and e['actual']==draws[r]
            v=e['removed']
            assert len(v)==6 and len(set(v))==6 and sorted(v+e['final4'])==list('0123456789')
            if active[k]['force']:assert int(v[0])==draws[r-1]
            z=(v+'0123456789').index(str(draws[r]))
            assert min(6,z)==e['alive']
            paths[k][r]=v;raw[k][r]=min(6,z)
    tied=defaultdict(list)
    for fn in ('ties.csv','trend-ties.csv'):
        for e in rows(fn):tied[e['id']].append(e)
    neighbors=defaultdict(list)
    for e in rows('neighbors.csv'):
        if e['shiftA'] or e['shiftB']:neighbors[e['id']].append(e)
    cfg={};strict_ids=[]
    blocks4=[18,100,182,264];blocks3=[157,220,283]
    for k,s in raw.items():
        assert sorted(s)==list(range(2,346))
        t=active[k]
        earlyRow=simple(18,156,s);allRow=simple(18,345,s);lateRow=simple(157,345,s)
        if k in early:assert earlyRow[5]==early[k]['four'] and sum(earlyRow[:5])==early[k]['sum5to9']
        if k in after or k in above:assert allRow[5]==t['four'] and sum(allRow[:5])==t['sum5to9']
        if k in second:assert earlyRow[-1]==second[k]['train']
        bb=[simple(j,j+81,s)[-1] for j in blocks4]
        tt=[simple(j,j+62,s)[-1] for j in blocks3]
        good=allRow[-1]>=165 and lateRow[-1]>=95 and strict(bb) and strict(tt)
        if k in trend:
            assert bb==[t[f'b{i}'] for i in range(1,5)] and tt==[t[f't{i}'] for i in range(1,4)]
            assert bool(t['passed'])==good and t['total']==allRow[-1] and t['later']==lateRow[-1]
            if good:strict_ids.append(k)
        settings={name:t[name] for name in ['group','window','mode','reverse','second','window2','mode2','reverse2','force']}
        settings['layout']=t.get('layout');settings['remain']=t.get('remain')
        if k in tied:assert len(tied[k])==256
        if k in neighbors:assert len(neighbors[k])==80
        cfg[k]=dict(setup=settings,locked=k in early or k in second,passed=good,early=earlyRow,all=allRow,
            late=lateRow,from2=simple(2,345,s),quarters=bb,thirds=tt,short=[simple(j,j+46,s)[-1] for j in blocks3],
            r16=simple(330,345,s)[-1],r32=simple(314,345,s)[-1],miss=streak(s.values()),
            nonrepeat=sum(noRepeat[r] and s[r]==6 for r in range(18,346)),
            tie=diagnostics(tied[k]) if k in tied else None,
            nb=diagnostics(neighbors[k]) if k in neighbors else None,
            path=''.join(paths[k][r] for r in range(2,346)))
    def rank(i):
        d=cfg[i]
        low=min(b-a for v in [d['quarters'],d['thirds']] for a,b in zip(v,v[1:]))
        return (-d['all'][-1],-low,i)
    strict_ids.sort(key=rank)
    assert strict_ids[0]==tmain['id'] and len(strict_ids)==tmain['strict']
    leaders=[primary,high,preTrend,tmain['id']]
    def unique(ids,final=False):
        seen={}
        for k in ids:
            sig=''.join(''.join(sorted(paths[k][r])) if final else paths[k][r] for r in range(18,346))
            seen.setdefault(sig,[]).append(k)
        return list(seen.values())
    for e in unique(strict_ids,True):
        for k in e:cfg[k]['sameFinal']=e[0]
    print('Leaders',leaders,'passing',len(strict_ids),'paths',len(unique(strict_ids)),'unique outputs',len(unique(strict_ids,True)))
    hist=list(rows('retrospective-histogram.csv'))
    desc=dict(unique=sum(e['unique'] for e in hist),over=sum(e['unique'] for e in hist if e['hits']>164),
              exact=sum(e['unique'] for e in hist if e['hits']==164))
    assert desc['over']==len(above) and len(unique(above))==len(above)
    print('first grid',desc,'from2, primary, later, partitions')
    for i in dict.fromkeys(leaders+[54063597,54457066,51091392]):
        z=cfg[i]
        print(i,z['from2'][-1],z['all'],z['late'][-1],z['quarters'],z['thirds'],z['short'],z['r16'])
    # Compare the 32 frozen arms only. In each paired difference the conditional
    # random reference is exact (4/9 when the previous digit did not repeat).
    bands={}
    for label,ids in [('initial',early),('trend',second)]:
        values={str(i):[[100*((raw[i][r]==6)-noRepeat[r]*4/9) for r in range(157,346)]] for i in ids}
        bands[label]=intervals(values)
        chosen=primary if label=='initial' else preTrend
        k=max(ids,key=lambda i:cfg[i]['late'][-1])
        print(label,chosen,bands[label][str(chosen)],k,bands[label][str(k)])
    save('measured.json',dict(endings=''.join(map(str,draws[1:])),models=cfg,initial=list(early),retrospective=list(after),
        trend=list(second),above=sorted(above,key=rank),passed=strict_ids,leaders=leaders,grid=desc,trendGrid=tmain,
        distinctSteps=len(unique(strict_ids)),distinctFinal=len(unique(strict_ids,True)),bands=bands))
    # One human-readable ledger for checking individual eliminations in the three main comparisons.
    with (ROOT/'rounds.csv').open('x',encoding='utf-8-sig',newline='') as file:
        out=csv.writer(file)
        out.writerow(['방식','회차','직전 끝자리','정답 끝자리',*[f'{n}개 후보' for n in range(9,3,-1)],'탈락 단계','최종 적중'])
        for k in dict.fromkeys([high,tmain['id'],54063597,54457066,primary,preTrend]):
            for r in range(2,346):
                code=paths[k][r]
                out.writerow([k,r,draws[r-1],draws[r],*[' '.join(d for d in '0123456789' if d not in code[:j]) for j in range(1,7)],
                    (str(9-raw[k][r])+'개') if raw[k][r]!=6 else '없음',int(raw[k][r]==6)])
if __name__=='__main__':getdata()
