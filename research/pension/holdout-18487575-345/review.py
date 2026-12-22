from pathlib import Path
import hashlib,json,time,sys
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def loadInputs(end=282):
    input_name,other_name=('prior.in','overlay.in') if end==282 else ('eval.in','eval-overlay.in')
    allrows=[line.split() for line in Path(input_name).read_text().splitlines()]
    over=[line.split() for line in Path(other_name).read_text().splitlines()]
    assert len(allrows)==end and len(over)==end-1
    h={int(t[0]):t[1] for t in allrows}
    paths={'A':{int(t[0]):t[2:6] for t in allrows[1:]},'P':{int(t[0]):t[6:] for t in allrows[1:]},'H':{int(t[0]):t[1:] for t in over}}
    assert list(h)==list(range(1,end+1))
    assert all(sorted(paths['A'][r])==sorted(paths['P'][r]) for r in range(2,end+1))
    return h,paths
def path(code,prefix='dev'):
    return {int(t[0]):t[1:] for line in Path(f'{prefix}-{code}.dat').read_text().splitlines() if (t:=line.split())}
def valid(p,h,i):
    return len(p)==4 and all(len(x)==6 and x.isdigit() and x not in {h[j] for j in range(1,i)} for x in p) and all(a[-1]<b[-1] and sum(j!=k for j,k in zip(a,b))>=3 for a,b in zip(p,p[1:]))
def wins(p,h,left,right):
    return [{r for r in range(left,right+1) if any(x[-k:]==h[r][-k:] for x in p[r][:n])} for n in (2,4) for k in range(1,7)]
def stats(groups):return [len(z) for z in groups]
def param(name):
    a,b=Path('selected-'+name+'.dat').read_text().splitlines()[:2]
    v=list(map(int,b.split()))
    assert len(v)==57
    initial,stop,attempts,distinct,short=list(map(int,a.split()))
    return dict(start=initial,stop=stop,attempts=attempts,distinct=distinct,shortlist=short,id=v[0],fitScore=v[1],score=v[2],early=v[3:15],dev=v[19:31],settings=v[35:55])
def conditions(groups,base,overlay):
    firstA=all(len(groups[j])>=len(base[j]) for j in range(6))
    firstH=all(len(groups[j])>=len(overlay[j]) for j in range(6))
    up=len(groups[7])>len(base[7]); retained=base[11]<=groups[11]
    return dict(basic=firstA and up and retained,strong=firstH and firstA and up and retained,firstA=firstA,firstH=firstH,up=up,retained=retained,missing=sorted(base[11]-groups[11]),lost2=sorted(base[5]-groups[5]),sameH=sorted(overlay[5]-groups[5]))
def review(n):
    h,data=loadInputs()
    res={}
    for t in 'RBH':
        name=t+str(n)
        q=param(name);x=path(name)
        assert list(x)==list(range(2,283)) and all(valid(v,h,i) for i,v in x.items())
        if t=='H':assert all(x[i][:2]==data['H'][i][:2] for i in x)
        for k,lo,hi in [('early',2,219),('dev',220,282),('total',2,282)]:
            ref=wins(data['A'],h,lo,hi);old=wins(data['H'],h,lo,hi)
            now=wins(x,h,lo,hi)
            if k!='total':assert stats(now)==q[k],name
            q[k]=stats(now)
            if k!='early':q[k+'Test']=conditions(now,ref,old)
        q['changed']=sum(v!=data['H'][i] for i,v in x.items())
        q['configHash']=sha('selected-'+name+'.dat');q['pathHash']=sha('dev-'+name+'.dat')
        res[name]=q
        print(name,'id',q['id'],'fit6',q['early'][7],'dev 2/4',q['dev'],'all',q['total'],'lost1',q['totalTest']['missing'],'edited',q['changed'],'score',q['score'])
    Path('review'+str(n)+'.json').write_text(json.dumps(dict(time=int(time.time()),results=res),indent=2))
if __name__=='__main__':review(int(sys.argv[1]))
