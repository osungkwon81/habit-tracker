from review import *
import math
from statistics import NormalDist
periods=[('최근50',100,150),('최근100',50,150),('최근150',0,150),('선발100',0,100),('초기50',0,50),('중기50',50,100)]
ranknames=['5등','4등','3등','2등','1등']
def interval(a,num):
    n=len(a);x=a-a.mean()
    if x@x==0:return [a.mean(),None,None,None,None]
    v=x@x+sum(2*(1-j/5)*(x[j:]@x[:-j]) for j in range(1,5))
    se=math.sqrt(max(v,0)/(n*(n-1)))
    e=NormalDist().inv_cdf(.975)*se
    g=NormalDist().inv_cdf(1-.025/num)*se
    return [a.mean(),a.mean()-e,a.mean()+e,a.mean()-g,a.mean()+g]
def hitinfo(h,grades,anchor):
    hit=h>0
    n,T=h.shape
    sums=eng.cells(h).sum((0,1))
    streak=np.zeros(n,'i4');longest=0
    for j in range(T):
        streak=(streak+1)*hit[:,j]
        longest=max(int(streak.max()),longest)
    games=grades.sum((0,1))
    assert games[1:].sum()>=sums[1]
    return dict(totals=sums,grade=games,own=100*hit.mean(),joint=100*(hit|anchor).mean(),solo=(hit&~anchor).sum()/n,rate=10*games.sum()/(n*T),triple=(hit[:,:-2]&hit[:,1:-1]&hit[:,2:]).sum(),longest=longest)
def compare(h,r,a,tests,detail):
    n,T=h.shape
    diff=eng.cells(h).sum(0,dtype='i4')-eng.cells(r).sum(0,dtype='i4')
    total=diff.sum(0);cost=diff.copy();cost[:-1,::2]+=diff[1:,::2]
    omit=total-cost
    q=dict(delta=total,low=omit.min(0),worst=1105+a+omit.argmin(0),won=(omit>0).sum(0),both=(omit[:,:2]>0).all(1).sum(),allpos=((omit[:,:2]>0).all(1)&(omit[:,2:]>=0).all(1)).sum(),full=int((total[:2]>0).all()),robust=int((np.minimum(omit.min(0),total)[:2]>0).all()))
    if a<=114<a+T:q['ex1219']=omit[114-a]
    if a<=81<a+T:q['ex1186']=omit[81-a]
    if detail:
        ci=[]
        for i in range(4):
            u=diff[int(i in (0,2)):,i]/n
            ci.append(interval(u*(100 if i==3 else len(u)),tests))
        q['ci']=ci
        l,z=np.triu_indices(T,1)
        dy=total-cost[l]-cost[z]
        adj=z==l+1
        dy[adj,::2]+=diff[z[adj],::2]
        q['two']=[len(l),(dy[:,:2]>0).all(1).sum(),*dy.min(0)]
    return q,omit
def actual(k,lock):
    b=panel(k,True)
    hands=[b.ref[:,:,:4]]
    for j in range(1,5):
        g,h=repeat(j,b)
        confirm(g)
        if k in trials:
            row=lock['rows'][(j-1)*5+k]
            assert eng.fingerprint(g[:71,:100])==row['digest'],(k,j)
            assert eng.aggregate(h[:71,:100]).sum(0).tolist()==row['raw']
        # Every selected game must occur among the 244 source bundles.
        raw=np.sort(b.cards.reshape(-1,len(arms)*10),axis=1)
        test=g.reshape(-1,10)
        for x,y in zip(raw,test):
            assert np.all(x[np.searchsorted(x,y)]==y)
        hands.append(g[:,:,None,:])
    hands.append(b.ref[:,:,4:5])
    deck=np.concatenate(hands,2)
    score=rank(deck,b.win)
    levels=score.max(-1)
    grades=np.stack([(score==t).sum(-1,dtype='u1') for t in range(1,6)],axis=3)
    assert np.array_equal(levels[:,:,:4],b.r[:,:,:4])
    assert np.all(grades[:,:,1:8,1:].sum(-1)<=1)
    if k==0:
        with (out/'고정게임.npz').open('xb') as fp:np.savez_compressed(fp,deck=deck,h=levels,r=grades,anchor=b.anchorwin)
    return levels,grades,b.anchorwin,eng.fingerprint(deck)
def locked():
    lock=read('고정.json')
    for f,h in lock['proof'].items():assert sha(f)==h
    return lock
def evaluate(k):
    lock=locked()
    names=refs+lock['labels']+['독립균등']
    if k==0 and (out/'고정게임.npz').exists():
        with np.load(out/'고정게임.npz') as saved:
            deck,h,r,g=(saved[v] for v in ['deck','h','r','anchor'])
        for j in range(4):
            assert eng.fingerprint(deck[:71,:100,4+j])==lock['rows'][5*j]['digest']
        digest=eng.fingerprint(deck)
    else:
        h,r,g,digest=actual(k,lock)
    panels=[('기본',slice(0,71))]
    if k==0:panels.append(('추가',slice(71,81)))
    rows=[];omitted=[];limits=[];diffs=[];double=[]
    details={}
    for part,ix in panels:
        old=read(wsdir/'결과'/f'{part}성적.json')['details'] if k==0 else None
        n=len(h[ix])
        if k==0:details[part]={name:{} for name in names}
        for period,a,t in (periods if not k else periods[:3]):
            for i,name in enumerate(names):
                x=h[ix,a:t,i]
                z=hitinfo(x,r[ix,a:t,i],g[ix,a:t])
                if k==0:
                    details[part][name][period]=z
                    if i<4 or i==8:
                        y=old[name][period]
                        assert all(np.array_equal(z[p],y[p]) for p in ['grade','totals']) and abs(y['own']-z['own'])<1e-8
                rows.append([k,part,period,name,n,z['own'],*z['totals'],*z['grade'],z['triple'],z['longest'],z['rate'],z['solo'],z['joint']])
                if not 4<=i<=7 or not period.startswith('최근'):continue
                for j,ref in enumerate(refs):
                    info,loo=compare(x,h[ix,a:t,j],a,lock['designs']*48,k==0)
                    prefix=[k,part,period,name,ref]
                    diffs.append([*prefix,*info['delta'],*info['low'],*info['worst'],*info['won'],info['both'],info['allpos'],info['full'],info['robust']])
                    if k==0:
                        z.setdefault('against',{})[ref]=info
                        limits.extend([*prefix,m,*y] for m,y in zip(metric,info['ci']))
                        omitted.extend([*prefix,1105+a+j0,*row] for j0,row in enumerate(loo))
                        double.append([*prefix,*info['two']])
    if not k:
        sig=['원본','시드','기간','후보','기준']
        write(out/'회차별제외.csv',sig+['제외회차']+metric,omitted)
        write(out/'두회제외.csv',sig+['경우','동시우세']+['최저'+m for m in metric],double)
        write(out/'구간추정.csv',sig+['지표','차이','95하한','95상한','보정하한','보정상한'],limits)
        write(out/'시드별최고등수.csv',['방식','시드',*range(1105,1255)],([name,seed,*[6-int(v) if v else 0 for v in h[i,:,j]]] for j,name in enumerate(names) for i,seed in enumerate(ws.seeds)))
    save(f'cache/eval{k}.json',dict(when=time.time(),digest=digest,source=sha('performance.py'),lock=sha('고정.json'),rows=rows,diffs=diffs,details=details))
    print('scored',k,stamp(),flush=True)
def collect():
    lock=locked()
    rows=[];diffs=[]
    for k in trials+hold:
        v=read(f'cache/eval{k}.json')
        assert v['lock']==sha('고정.json') and v['source']==sha('performance.py') and v['when']>lock['when']
        rows.extend(v['rows']);diffs.extend(v['diffs'])
    head=['원본','시드','기간','후보','시드수','당첨률',*metric,*ranknames,'3회연속','최장','게임당당첨률','단독평균','합산당첨률']
    comparisons=['원본','시드','기간','후보','기준',*[p+v for p in ['차이','최저','제외회차','우세수'] for v in metric],'둘다우세','네조건우세','제외전성공','제외후성공']
    write(out/'기본성적.csv',head,[r for r in rows if r[0]==0 and r[1]=='기본'])
    write(out/'추가시드.csv',head,[r for r in rows if r[0]==0 and r[1]=='추가'])
    write(out/'재생성성적.csv',head,[r for r in rows if r[0]!=0])
    write(out/'제외비교.csv',comparisons,diffs)
    prevrows={}
    with (wsdir/'결과/재생성성적.csv').open(encoding='utf-8-sig') as src:
        for v in csv.reader(src):
            if v[1]=='기본' and v[3] in refs:prevrows[int(v[0])+10,v[2],v[3]]=[int(t) for t in v[5:14]]
    for v in rows:
        if v[0] in hold and v[3] in refs:assert prevrows[v[0],v[2],v[3]]==v[6:15]
    save(out/'통합.json',dict(stamp=stamp(),rows=rows,diffs=diffs,checked=len(prevrows)))
    print('collected',len(rows),len(diffs),stamp(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='collect':collect()
    else:
        for p in sys.argv[1:]:evaluate(int(p))
