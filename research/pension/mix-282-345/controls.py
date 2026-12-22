from random import Random
from inputs import level

def possible(a,truth,events):
    counters=[0]*12;new=[]
    for j,y,z,early in events:
        n,k=divmod(j,4)
        r,prev,*arms=a[n]
        choices=arms[k::4]
        score=0
        for d in range(6):
            if y//10**d%10 not in {x//10**d%10 for x in choices}:break
            score+=1
        for p in range(score):
            counters[6+p]+=1
            if early:counters[p]+=1
        if score==6 and z<6:new.append(r)
    return {'p':counters[:6],'f':counters[6:],'newExact':new}
def conditional(a,events,paths,trained,ids):
    ntrials=2048
    rng=Random(20261218812345)
    index=[{} for _ in events]
    for i in ids:
        if not trained[i]['trio']:continue
        path=paths[i]
        for h,(j,_,z,_) in enumerate(events):
            if z==6:continue
            x=path[j]
            if level(x,a[j//4][2+j%4])==z:index[h].setdefault(x,[]).append(i)
    ref=[sum(z>=l for _,_,z,_ in events) for l in range(2,7)]
    success=better=0
    for step in range(ntrials):
        ys=[];selected=set()
        for v,(j,y,z,early) in enumerate(events):
            x=a[j//4][2+j%4]
            if z==6:q=x
            else:
                p=10**z
                digit=(x//p+rng.randrange(1,10))%10
                q=x%p+digit*p+10*p*rng.randrange(10**(5-z))
                assert level(x,q)==z
                selected.update(index[v].get(q,()))
            ys.append(q)
        gotFirst=False
        for i in selected:
            first=0
            path=paths[i]
            for m,(j,_,_,_) in enumerate(events):
                first+=path[j]==ys[m]
            if first<=ref[-1]:continue
            gotFirst=True
            hits=[0]*7
            for m,(j,_,_,_) in enumerate(events):
                hits[level(path[j],ys[m])]+=1
            if all(sum(hits[t:])>ref[t-2] for t in range(2,7)):
                success+=1;break
        if gotFirst:better+=1
    return dict(n=ntrials,first=better,all=success)
