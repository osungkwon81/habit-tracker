from review import *
def different(a,b):return sum(x!=y for x,y in zip(a,b))
def audit(model):
    y,old=data()
    a=sequence(old,y);g=sequence(model,y)
    shared=[r for r,v in model.items() if set(old[r])==set(v)]
    sorted4=[r for r,v in model.items() if all(v[j][-1]<v[j+1][-1] for j in range(3))]
    pair=[];both=[];rep=[]
    for r,v in model.items():
        good1=different(v[0],v[1])>=3 and v[0][-1]<v[1][-1]
        good2=different(v[2],v[3])>=3 and v[2][-1]<v[3][-1]
        if good1:pair.append(r)
        if good1 and good2 and r in sorted4:both.append(r)
        if any(x in {y[j] for j in range(1,r)} for x in v):rep.append(r)
    return dict(identical=sum(old[r]==model[r] for r in model),sameFour=len(shared),
        sameEarly=sum(set(old[r][:2])==set(model[r][:2]) for r in model),
        sameSeats=sum(x==z for r,v in model.items() for x,z in zip(v,old[r])),
        sorted=len(sorted4),firstPair=len(pair),legacyBoth=len(both),reused=rep,
        retained=[[r for r in model if a[r][j]==6 and g[r][j]==6] for j in (0,1)],
        missing=[[r for r in model if a[r][j]==6 and g[r][j]!=6] for j in (0,1)],
        gained=[[r for r in model if a[r][j]!=6 and g[r][j]==6] for j in (0,1)],
        conditional=[sum(g[r][j]>a[r][j] for r in model) for j in (0,1)])
if __name__=='__main__':
    n=int(sys.argv[1]);t=paths(n)
    out=audit(t);save(f'audit{n}.json',out)
    print(n,'A four unchanged, first two unchanged, legacy valid, reused',out['sameFour'],out['sameEarly'],out['legacyBoth'],len(out['reused']),'1st kept',out['retained'])
