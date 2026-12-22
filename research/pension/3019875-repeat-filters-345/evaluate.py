"""Summarize locked and retrospective searches separately; never use validation to change either list."""
from counts import *
from collections import defaultdict
from statistics import mean
import gzip

def get_locked(phase):
    result={}
    for f,l in enumerate((ROOT/(phase+'-locked.txt')).read_text().splitlines(),1):
        i,group,window,mode,weight,mix,rule,score=map(int,l.split())
        assert group==f and group==(i-17000001)%12+1
        result[i]=dict(group=group,window=window,mode=mode,weight=weight,mix=mix,rule=rule,score=score)
    assert len(result)==12
    return result

def screened(phase,step):
    def decoded(line):
        i,score,*d=map(int,line.split()[:-1])
        assert sum(d[:3])==d[8] and sum(d[3:6])==d[9]
        return i,score,d
    def rising(d,start):
        return d[start]<d[start+1]<d[start+2]
    filename=phase+'-'+step+'.txt'
    src=gzip.open(ROOT/(filename+'.gz'),'rt') if step=='search' else (ROOT/filename).open()
    rows=Counter()
    with src:
        _,_,base=decoded(next(src))
        for line in src:
            i,score,d=decoded(line)
            dh=d[8]-base[8];dt=d[9]-base[9]
            h=dh>0 and dt>0
            r=rising(d,0) and rising(d,3)
            rows.update(dict(n=1,above=h,up=r,both=h and r,six=h and r and d[6]>=base[6]))
            floor=min(dh,dt,*[3*(d[j+1]-d[j]) for j in [0,1,3,4]])
            assert score==10*floor+2*(dh+dt)+d[6]-base[6]
    return dict(rows)

def stats():
    for item in (ROOT/'validation-lock.sha256').read_text().splitlines():
        fingerprint,src=item.split('  ')
        assert digest(ROOT/src)==fingerprint
    n=int((ROOT/'validation-timing.txt').read_text().split()[0])
    assert n>0 and n%64==0
    locked=get_locked('prior'); post=get_locked('retrospective')
    ids=list(dict.fromkeys([0,1,2,3,4,*locked,*post]))
    pairs={k:[{},{}] for k in ids}
    for row in csv_rows('validation.csv'):
        k,h,r=row.pop('method'),row.pop('half'),row.pop('round')
        assert k in pairs and h in range(2) and 157<=r<=345 and r not in pairs[k][h]
        assert row['n']==row['pairs']==n//2 and row['seventh']+row['sixth']==row['multi']+row['any']
        row['total']=row['any']+row['multi']
        pairs[k][h][r]=row
    events={k:set() for k in ids}
    for evt in csv_rows('validation-first.csv'):
        k,r,s,p=map(evt.get,['method','round','offset','slot'])
        assert 157<=r<=345 and 1<=p<=4 and (s-350000000)%433==0 and 0<=(s-350000000)//433<n
        events[k].add((r,s,p))
    rows={}
    results={}
    def parts(d):return [sums([d[r] for r in range(lo,lo+63)]) for lo in [157,220,283]]
    def up(seg,f):return seg[0][f]<seg[1][f]<seg[2][f]
    def above(d,base):return all(d[f]>base[f] for f in ('any','total'))
    for k in ids:
        assert all(len(half)==189 for half in pairs[k])
        rows[k]={r:sums([x[r] for x in pairs[k]]) for r in range(157,346)}
        t=sums(rows[k].values())
        assert t['n']==n*189 and t['first']==len(events[k])
        assert t['any']-results.get(0,{'all':t})['all']['any']==t['gained']-t['lost']
        same={(r,s) for r,s,p in events[0]}&{(r,s) for r,s,p in events[k]}
        assert len(same)==t['kept']
        segments=parts(rows[k])
        by_half=[parts(x) for x in pairs[k]]
        halves=[sums(x) for x in by_half]
        base=results.get(0,{'all':t,'halves':halves,'periods':segments})
        fields=['any','total']
        gain=above(t,base['all'])
        rise=all(up(segments,f) for f in fields)
        split_gain=all(above(x,y) for x,y in zip(halves,base['halves']))
        split_rise=all(up(seg,f) for seg in by_half for f in fields)
        results[k]=dict(all=t,periods=segments,halves=halves,halfParts=by_half,firstRounds=len({r for r,_,_ in events[k]}),
            gain=gain,rise=rise,gainBoth=split_gain,riseBoth=split_rise,goal=gain and rise,
            stable=gain and rise and split_gain and split_rise,late=above(segments[-1],base['periods'][-1]),
            upAny=up(segments,'any'),upTotal=up(segments,'total'),
            six=t['sixth']>=base['all']['sixth'],multi=t['multi']>=base['all']['multi'],
            per1000={f:rate(t,f) for f in ('any','total','sixth','multi','seventh','first')})
    for keys in ([0,1,2,3,4],locked,post):
        for k in keys:
            data=results[k]
            t=data['all']
            print(k,*(round(rate(t,f),3) for f in ['any','total','seventh','sixth','multi']),t['first'],t['kept'],
            *(int(data[f]) for f in ['gain','rise','goal','stable','late','six','multi']),
            [round(rate(seg,'any')/10,2) for seg in data['periods']])
    series={}
    for k in [*locked]:
        for control in [0,4]:
            for f in ('any','total','sixth','multi','seventh'):
                series[f'{k}/{control}/{f}']=[[rate(rows[k][r],f)-rate(rows[control][r],f) for r in range(157,346)]]
    for k in [0,*locked]:
        for f in ('any','total'):
            v=[rate(row,f) for row in rows[k].values()]
            series[f'{k}/trend/{f}']=[v[:63],v[-63:]]
    ci=resampling.intervals(series)
    summary={}
    for name,roster in [('prior',locked),('retrospective',post)]:
        counts={f:sum(results[k][f] for k in roster) for f in ['gain','rise','upAny','upTotal','goal','stable','late','six','multi']}
        counts['allFour']=sum(results[k]['stable'] and results[k]['six'] and results[k]['multi'] for k in roster)
        screen=screened(name,'search')
        t=(ROOT/(name+'-timing.txt')).read_text().split()
        assert int(t[1])==screen['n']
        summary[name]=dict(validation=counts,search=screen,selection=screened(name,'selection'),tested=int(t[0]),elapsed=float(t[3]))
    print(n,summary)
    save('extended.json',dict(n=n,summary=summary,prior=locked,retrospective=post,results=results,intervals=ci))

if __name__=='__main__':stats()
