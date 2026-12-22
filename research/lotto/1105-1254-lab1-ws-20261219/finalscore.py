from matrix import *
import runpy
checkers=runpy.run_path(str(home/'proof.py'),run_name='streak_validation')
truecheck,exact=checkers['truecheck'],checkers['exact']
idx=[i for i in range(71) if i not in probe]
from statistics import NormalDist
out=Path('결과')
periods=[('최근50',100,150),('최근100',50,150),('최근150',0,150),('선발100',0,100),('초기50',0,50),('중기50',50,100)]
def decision():
    lock=read('고정.json')
    for f,d in lock['ref'].items():assert sha(f)==d
    return lock
def rates(card,t):
    n,T,k,width=card.shape
    mat=np.bitwise_count(card&t[None,:,0,None,None])
    bonus=(card&t[None,:,1,None,None])>0
    score=np.where(mat<3,0,np.where(mat==6,5,np.where(mat==5,3+bonus,mat-2))).astype('u1')
    h=score.max(-1)
    grade=np.stack([(score==i).sum(-1,dtype='u1') for i in range(1,6)],axis=3)
    return h,grade,mat
def per_path(b,lock):
    c=list(b.refcards[:3]);observed=list(np.moveaxis(b.ref[:,:,:3],2,0))
    common=getphase(6).team['setup'](b)
    for j in range(1,7):
        if 3<=j<=5:
            cards=common[:,:,j]
            h=levels(cards,b.win).max(-1)
        else:cards,h=held(j,b)
        c.append(cards);observed.append(h)
        if b.regime<=6:
            prior=lock['rows'][(j-1)*7+b.regime]
            size=prior['n']
            assert fingerprint(cards[:size,:100])==prior['winner'],(j,b.regime)
            assert np.array_equal(aggregate(h[:size,:100]).sum(0),prior['totals'])
    c.extend(b.refcards[3:]);observed.extend(np.moveaxis(b.ref[:,:,3:],2,0))
    g=np.stack(c,axis=2);seen=np.stack(observed,axis=2)
    h,levels0,matched=rates(g,b.win)
    assert np.array_equal(seen,h)
    for col in range(1,9):
        assert np.all(levels0[:,:,col,1:].sum(-1)<=1)
        for t in range(1,10):assert (np.bitwise_count(g[:,:,col,t,None]&g[:,:,col,:t])<=1).all()
    return g,h,levels0,matched
def info(h,c,f):
    w=h>0
    rows=cells(h).sum((0,1))
    count=np.zeros(h.shape[0],'i4');peak=count.copy()
    for t in range(h.shape[1]):
        count=(count+1)*w[:,t];peak=np.maximum(peak,count)
    s=h.shape[0]
    group=rows/s
    return dict(totals=rows,mean=group,own=w.mean()*100,solo=(w&~f).sum()/s,joint=(w|f).mean()*100,game_rate=c.sum()*10/w.size,grade=c.sum((0,1)),longest=int(peak.max()),triple=(w[:,:-2]&w[:,1:-1]&w[:,2:]).sum()/s)
def ci(vals,totaltests):
    n=len(vals);d=vals-vals.mean()
    if np.ptp(vals)==0:return [vals.mean(),None,None,None,None]
    v=d@d
    for j in range(1,5):v+=2*(1-j/5)*(d[j:]@d[:-j])
    err=math.sqrt(max(0,v)/(n*(n-1)))
    a=NormalDist().inv_cdf(.975)*err;b=NormalDist().inv_cdf(1-.025/totaltests)*err
    return [vals.mean(),vals.mean()-a,vals.mean()+a,vals.mean()-b,vals.mean()+b]
def robust(h,u,period,tests,offset=0):
    T=h.shape[1];n=len(h)
    yy=cells(h).astype('i2')-cells(u)
    D=yy.sum(0).astype('i4')
    delta=D.sum(0);cost=D.copy()
    cost[:-1,0]+=D[1:,0];cost[:-1,2]+=D[1:,2]
    gap=delta-cost
    mi=gap.argmin(0)
    C={}
    for j,label in enumerate(metric):
        x=D[:,j]
        if j in (0,2):x=x[1:]
        x=x/n*(100 if j==3 else len(x))
        C[label]=ci(x,tests)
    wins=(gap[:,:2]>0).all(1)
    return dict(delta=delta,low=gap.min(0),round=1105+offset+mi,positive=(gap>0).sum(0),full=wins.sum(),all4=(gap>0).all(1).sum(),weakest=gap.min(0)/n,ci=C,ex1219=gap[114-offset] if offset<=114<offset+T else None),gap
def summarize(tag,names,h,c,f,lock):
    details={};against={};scores=[];comp=[];bounds=[];raw=[]
    for k,label in enumerate(names):
        details[label]={};against[label]={}
        for period,a,b in periods:
            r=info(h[:,a:b,k],c[:,a:b,k],f[:,a:b])
            details[label][period]=r
            scores.append([label,period,len(h),r['own'],*r['totals'],*r['grade'],r['solo'],r['joint'],r['game_rate'],r['longest'],r['triple'],*r['mean']])
            if k<3 or k>8:continue
            against[label][period]={}
            for j,opp in enumerate(names[:3]):
                v,loo=robust(h[:,a:b,k],h[:,a:b,j],period,lock['designs']*3*4*3,a)
                against[label][period][opp]=v
                comp.append([label,period,opp,*v['delta'],*v['low'],*v['round'],*v['positive'],v['full'],v['all4']])
                for s in metric:bounds.append([label,period,opp,s,*v['ci'][s]])
                if period.startswith('최근'):
                    for t,row in enumerate(loo):raw.append([label,period,opp,1105+a+t,*row])
    if tag=='기본':
        for i,q in enumerate(names[:3]):
            for j in range(1,7):
                z=against[names[2+j]]['선발100'][q]
                x=lock['rows'][(j-1)*7]
                assert np.array_equal(x['min'][i],np.minimum(z['delta'],z['low']))
    write(out/(tag+'성적.csv'),['후보','기간','시드수','당첨률',*metric,'5등','4등','3등','2등','1등','단독평균','합산적중률','게임당적중률','최장','3연속평균',*['평균'+z for z in metric]],scores)
    write(out/(tag+'제외비교.csv'),['후보','기간','기준',*[prefix+s for prefix in ['전체차','최저차','최저회차','우세회차'] for s in metric],'핵심동시우세','전체동시우세'],comp)
    write(out/(tag+'한회제외.csv'),['후보','기간','기준','제외회차',*metric],raw)
    write(out/(tag+'구간.csv'),'후보 기간 기준 지표 평균차 95하한 95상한 보정하한 보정상한',bounds)
    save(out/(tag+'성적.json'),dict(when=time.time(),n=len(h),details=details,versus=against))
def original():
    lock=decision();names=keys[:3]+lock['labels']+keys[3:]
    b=Bank(0,True)
    g,h,r,m=per_path(b,lock)
    for k in range(3,9):
        a,c=truecheck(g[:,:,k],b.win)
        assert np.array_equal(a,h[:,:,k]) and np.array_equal(c,r[:,:,k])
    with (out/'최종선택.npz').open('xb') as fp:np.savez_compressed(fp,card=g,h=h,c=r,fixed=b.anchorwin)
    for tag,loc in [('기본',slice(0,71)),('추가',slice(71,81))]:
        old0=read(old/'결과'/('실측.json' if tag=='기본' else '추가실측.json'))['details']
        for j in (0,1,2,9,10):
            for title,a,b0 in periods[:3]:
                x=info(h[loc,a:b0,j],r[loc,a:b0,j],b.anchorwin[loc,a:b0]);orig=old0[names[j]][title]
                assert np.array_equal(x['grade'],orig['grade'])
                assert np.allclose(x['mean'][:3],[orig['pairs'],orig['high'],orig['better']]) and abs(x['own']-orig['own'])<1e-10
        summarize(tag,names,h[loc],r[loc],b.anchorwin[loc],lock)
    rows=[];diagnostic=[]
    for i,name in enumerate(names):
        for ix0,k in enumerate(seeds):
            rows.append([name,k,*[6-int(x) if x else 0 for x in h[ix0,:,i]]])
        s=g[:71,:,i]
        cnt=np.bitwise_count(np.bitwise_or.reduce(s,axis=2))
        interaction=np.bitwise_count(s[...,None]&b.anchor[:71,:,None,:]).mean((2,3))
        for title,a,b0 in periods[:3]:
            diagnostic.append([name,title,m[:71,a:b0,i].mean(),(m[:71,a:b0,i]>=3).mean()*100,cnt[:,a:b0].mean(),60-cnt[:,a:b0].mean(),interaction[:,a:b0].mean()])
    write(out/'최고등수.csv',['방식','시드',*range(1105,1255)],rows)
    write(out/'번호범위.csv','방식 기간 게임당일치수 게임당당첨률 사용번호 재사용 다른두방식과평균공유',diagnostic)
    save(out/'검산완료.json',dict(stamp=stamp(),source=sha('finalscore.py'),file=sha(out/'최종선택.npz'),labels=names,count=g.size))
    print('scored',lock['name'],stamp(),flush=True)
def replicate():
    lock=decision();lines=[];omission=[];rates0=[]
    for k in range(1,7):
        # All 71 main panels, with 21 seed positions excluded from the fresh training bank.
        left=per_path(Bank(k,True),lock)
        while not (path(k+10)/'원본완료.json').is_file():
            if time.time()>end+200:raise TimeoutError(k)
            time.sleep(2)
        pieces=[(probe,left),(idx,per_path(Bank(k+10,True,idx),lock))]
        loc=np.argsort(probe+idx)
        h=np.concatenate([x[1] for _,x in pieces])[loc]
        r=np.concatenate([x[2] for _,x in pieces])[loc]
        assert np.array_equal(np.sort(probe+idx),np.arange(81))
        b=originals()[2]['f']
        for tag,ii in [('기본',np.arange(71)),('추가',np.arange(71,81)),('미선발21',np.array(idx))]:
            for title,a,e in periods[:3]:
                refs=keys[:3]+lock['labels']
                part=h[ii,a:e];cards=r[ii,a:e]
                for j,nm in enumerate(refs):
                    z=info(part[:,:,j],cards[:,:,j],b[ii,a:e])
                    lines.append([k,tag,title,nm,z['own'],*z['totals'],*z['grade'],z['joint']])
                    if j<3:continue
                    for w in range(3):
                        q,_=robust(part[:,:,j],part[:,:,w],title,lock['designs']*36,a)
                        omission.append([k,tag,title,nm,refs[w],*q['delta'],*q['low'],q['full']])
        print('checked',k,stamp(),flush=True)
        rates0.append(fingerprint(h))
        del pieces,left
    write(out/'재생성성적.csv',['원본','시드','기간','방식','당첨률',*metric,'5등','4등','3등','2등','1등','합산당첨률'],lines)
    write(out/'재생성제외.csv',['원본','시드','기간','방식','기준',*['차이'+z for z in metric],*['최저'+z for z in metric],'핵심동시우세'],omission)
    save(out/'재생성결과.json',dict(when=time.time(),raw=lines,omit=omission,proof=rates0))
if __name__=='__main__':
    if sys.argv[1]=='old':original()
    elif sys.argv[1]=='fresh':replicate()
