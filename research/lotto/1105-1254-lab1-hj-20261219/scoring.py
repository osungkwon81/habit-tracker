from cross import *
import math
from statistics import NormalDist
periods=[('최근50',100,150),('최근100',50,150),('최근150',0,150),('선발100',0,100),('초기50',0,50),('중간50',50,100)]
baselines=['독립균등','미선택균등']
grades=['5등','4등','3등','2등','1등']
extras=['신규게임수','신규당첨게임','신규상위게임','둘다실패','단독당첨','단독상위','두기준무상위','신규상위회복','독립추천대비단독','세방식합산률']
def interval(y,tests):
    if np.ptp(y)==0:return [y.mean(),None,None,None,None]
    t=len(y);e=y-y.mean()
    v=e@e+sum(2*(1-q/5)*(e[:-q]@e[q:]) for q in range(1,5))
    se=math.sqrt(max(0.0,v)/(t*(t-1)))
    a=NormalDist().inv_cdf(.975)*se
    z=NormalDist().inv_cdf(1-.025/tests)*se
    return [y.mean(),y.mean()-a,y.mean()+a,y.mean()-z,y.mean()+z]
def omit(d,tests,more):
    delta=d.sum(0);cost=d.copy()
    cost[:-1,::2]+=d[1:,::2]
    loss=delta-cost
    rec=dict(diff=delta,floor=loss.min(0),arg=loss.argmin(0),ahead=(loss>0).sum(0),both=(loss[:,:2]>0).all(1).sum(),whole=int((delta[:2]>0).all()),strong=int((np.minimum(delta,loss.min(0))[:2]>0).all()),total=len(d))
    if more:
        a,b=np.triu_indices(len(d),1)
        pair=delta-cost[a]-cost[b]
        adj=b==a+1
        pair[adj,::2]+=d[b[adj],::2]
        rec['two']=[len(a),(pair[:,:2]>0).all(1).sum(),*pair.min(0)]
        rec['ci']=[]
        for j in range(4):
            x=d[int(j in [0,2]):,j]
            rec['ci'].append(interval(x*(100 if j==3 else len(x)),tests))
    return rec,loss
def outcome(b,lock):
    hands=[b.base[:,:,:3]];fresh=[]
    for i,name in enumerate(lock['labels'],1):
        g,h=replay(i,b)
        n=detail(b,g)
        if b.k in trials:
            r=lock['records'][(i-1)*11+b.k]
            assert r['name']==name and eng.fingerprint(g[:71,:100])==r['deck'],(name,b.k)
            assert eng.aggregate(h[:71,:100]).sum(0).tolist()==r['raw']
        hands.append(g[:,:,None,:]);fresh.append(n)
    hands.extend([b.base[:,:,3:4],b.menu[:,:,0:1,:10]])
    deck=np.concatenate(hands,2)
    new=np.stack(fresh,2)
    rank0=rank(deck,b.win);h=rank0.max(3)
    assert np.array_equal(h[:,:,:3],b.ref[:,:,:3])
    assert ((rank0[:,:,1:13]>=2).sum(3)<=1).all()
    assert np.all(np.bitwise_count(deck)==6) and (np.diff(np.sort(deck,axis=-1),axis=-1)!=0).all()
    if b.k==0:
        with (out/'기본게임.npz').open('xb') as fp:np.savez_compressed(fp,deck=deck,rank=rank0,new=new)
    with Path(f'cache/out{b.k}.npz').open('xb') as fp:
        np.savez_compressed(fp,h=h,rank=rank0,new=new,anchor=b.anchorwin)
    return eng.fingerprint(deck)
def stats(seq,ranks,new,miss,anchor,ix):
    n,T=seq.shape
    g=[(ranks==a).sum() for a in range(1,6)]
    hit=seq>0
    raw=eng.cells(seq).sum((0,1))
    triple=(hit[:,:-2]&hit[:,1:-1]&hit[:,2:]).sum()
    streak=np.zeros(n,'i4');peak=0
    for t in range(T):
        streak=(streak+1)*hit[:,t];peak=max(peak,int(streak.max()))
    addon=[None]*8
    if 3<=ix<13:
        m=new[:,:,ix-3]
        nohit=miss==0
        assert np.all(m.any(2))
        assert ((~m)&(ranks>0)&nohit[:,:,None]).sum()==0
        addon=[m.sum(),(m&(ranks>0)).sum(),(m&(ranks>=2)).sum(),nohit.sum(),(nohit&hit).sum(),(nohit&(seq>=2)).sum(),(miss<2).sum(),((miss<2)&(seq>=2)).sum()]
    addon+=[(hit&~anchor).sum(),(hit|anchor).mean()*100]
    return dict(rate=hit.mean()*100,totals=raw,grades=g,game_rate=sum(g)*10/(n*T),triple=triple,peak=peak,additional=addon)
def names(lock):return controls+lock['labels']+baselines
def score(k):
    lock=locked();allnames=names(lock)
    b=panel(k,True)
    digest=outcome(b,lock)
    save(f'cache/check{k}.json',dict(when=time.time(),cards=digest,source=sha('scoring.py'),file=sha(f'cache/out{k}.npz'),lock=sha('고정.json')))
    print('selected',k,stamp(),flush=True)
def summarize(k):
    lock=locked();allnames=names(lock)
    rec=read(f'cache/check{k}.json')
    assert rec['lock']==sha('고정.json') and rec['file']==sha(f'cache/out{k}.npz')
    with np.load(f'cache/out{k}.npz') as fp:
        h=fp['h'];g=fp['rank'];m=fp['new'];anchor=fp['anchor']
    rows=[];comparisons=[];detail0={};loo=[];limits=[];two=[]
    for tag,sl in ([('기본',slice(0,71)),('추가',slice(71,81))] if k==0 else [('기본',slice(0,71))]):
        if k==0:detail0[tag]={x:{} for x in allnames}
        for title,l,r in (periods if k==0 else periods[:3]):
            panel0=h[sl,l:r]
            n=len(panel0);both=panel0[:,:,1:3].max(2)
            c=eng.cells(panel0).sum(0,dtype='i4')
            for ix,name in enumerate(allnames):
                x=panel0[:,:,ix]
                res=stats(x,g[sl,l:r,ix],m[sl,l:r],both,anchor[sl,l:r],ix)
                if k==0:detail0[tag][name][title]=res
                rows.append([k,tag,title,name,n,res['rate'],*res['totals'],*res['grades'],res['game_rate'],res['triple'],res['peak'],*res['additional']])
                if not title.startswith('최근') or not 3<=ix<13:continue
                for p,ref in enumerate(controls):
                    delta=c[:,ix]-c[:,p]
                    z,y=omit(delta,lock['designs']*36,k==0)
                    z['arg']+=1105+l
                    prefix=[k,tag,title,name,ref]
                    comparisons.append([*prefix,*z['diff'],*z['floor'],*z['arg'],*z['ahead'],z['both'],z['whole'],z['strong']])
                    if k==0:
                        z['ci']=[[v/n if v is not None else None for v in w] for w in z['ci']]
                        res.setdefault('versus',{})[ref]=z
                        loo.extend([*prefix,1105+l+t,*line] for t,line in enumerate(y))
                        limits.extend([*prefix,q,*line] for q,line in zip(metric,z['ci']))
                        two.append([*prefix,*z['two']])
    if k==0:
        sig=['원본','시드','기간','후보','기준']
        write(out/'한회제외.csv',sig+['제외회차',*metric],loo)
        write(out/'두회제외.csv',sig+['경우','동시우세',*['최저'+s for s in metric]],two)
        write(out/'구간추정.csv',sig+['지표','차이','하한','상한','보정하한','보정상한'],limits)
        write(out/'시드별등수.csv',['방식','시드',*range(1105,1255)],([name,seed,*[6-int(q) if q else 0 for q in h[t,:,ix]]] for ix,name in enumerate(allnames) for t,seed in enumerate(ws.seeds)))
    save(f'cache/result{k}.json',dict(when=time.time(),rows=rows,diff=comparisons,detail=detail0,file=rec['file'],source=sha('scoring.py')))
    print('summarized',k,stamp(),flush=True)
def merge():
    lock=locked();rows=[];diff=[];checks=0
    old=read(prior/'결과/통합.json')['rows']
    for k in trials+reserved:
        v=read(f'cache/result{k}.json')
        assert v['source']==sha('scoring.py') and v['when']>lock['when']
        rows+=v['rows'];diff+=v['diff']
        if k==0 or k in reserved:
            for line in v['rows']:
                if line[3] not in controls or not line[2].startswith('최근'):continue
                other=next(q for q in old if q[0]==(k-10 if k else 0) and q[1:4]==line[1:4])
                assert abs(line[5]-other[5])<1e-9 and other[6:15]==line[6:15],(k,line,other)
                checks+=1
    header=['원본','시드','기간','방식','시드수','당첨률',*metric,*grades,'게임당당첨률','3연속','최장',*extras]
    write(out/'기본성적.csv',header,[y for y in rows if y[0]==0 and y[1]=='기본'])
    write(out/'추가성적.csv',header,[y for y in rows if y[0]==0 and y[1]=='추가'])
    write(out/'재생성성적.csv',header,[y for y in rows if y[0]>0])
    write(out/'제외비교.csv',['원본','시드','기간','후보','기준',*[u+m for u in ['전체','최저','회차','우세수'] for m in metric],'두항목우세','전체통과','제외통과'],diff)
    save(out/'통합.json',dict(when=time.time(),rows=rows,diff=diff,verified=checks))
    print('merged',len(rows),len(diff),checks,stamp())
if __name__=='__main__':
    for token in sys.argv[1:]:
        if token=='merge':merge()
        elif token.startswith('s'):summarize(int(token[1:]))
        else:score(int(token));summarize(int(token))
