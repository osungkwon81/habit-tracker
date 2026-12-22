from baseline import *
from collections import Counter
import sys,time
def loadmodel(code):
    if code=='A':return a
    if code=='P':return p
    return read(Path('issued-'+code+'.dat'))
def lock(code):
    lines=Path('locked-'+code+'.dat').read_text().splitlines()
    start,end,total,distinct,primary,allpass=map(int,lines[0].split())
    row=list(map(int,lines[1].split()))
    assert len(row)==58
    return dict(start=start,end=end,total=total,distinct=distinct,matchesRaw=primary,strictRaw=allpass,id=row[0],config=row[32:56],fit=row[8:20],fingerprint=row[56:])
def available(t,n):
    return [i for i,v in t.items() if h[i] in v[:n]]
def check(score,ref):
    main=all(score[j]>=ref[j] for j in range(6)) and score[7]>ref[7]
    return [main,main and all(score[j]>=ref[j] for j in (6,8,9,10,11))]
def review(code,final=False):
    params=lock(code)
    cutoff=282 if code.startswith('T') else 345
    end=345 if final else cutoff
    t=loadmodel(code)
    assert list(t)==list(range(2,346))
    assert params['fit']==score(t,2,cutoff)
    assert all(valid(i,t[i]) for i in range(2,end+1))
    out={'label':code,'params':params,'checked':end-1}
    for k,f,l in [('fit',2,282),('all',2,345),('recent',283,345)]:
        if l>end: continue
        s=score(t,f,l);ref=score(p,f,l)
        out[k]={'score':s,'passed':check(s,ref)}
    out['firsts']={str(n):[i for i in available(t,n) if i<=end] for n in (2,4)}
    out['minDistance']=[min(diff(t[i][j],t[i][j+1]) for i in range(2,end+1)) for j in range(3)]
    out['sameP']=[sum(set(t[i][:j])==set(p[i][:j]) for i in range(2,end+1)) for j in (2,4)]
    out['retainedP']=[sum(len(set(t[i][:j])&set(p[i][:j])) for i in range(2,end+1)) for j in (2,4)]
    out['retainedLast']=[sum(len(set(x[-1] for x in t[i][:j])&set(x[-1] for x in p[i][:j])) for i in range(2,end+1)) for j in (2,4)]
    print(code,params['id'],params['distinct'],'valid',end-1,out['minDistance'],out['firsts'],[(k,out[k]['score'],out[k]['passed']) for k in ['fit','all','recent'] if k in out])
    return out
if __name__=='__main__':
    for code in sys.argv[1:]:
        report=review(code)
        report['time']=int(time.time())
        Path('review-'+code+'.json').write_text(json.dumps(report,indent=2))
