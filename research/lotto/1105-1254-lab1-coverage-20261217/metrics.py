from preselect import *
from statistics import NormalDist
from areas import area
windows=[('최근50',100,150),('최근100',50,150),('최근150',0,150),('첫50',0,50),('중간50',50,100)]
bands=[('첫50',0,50),('중간50',50,100),('최근50',100,150)]
ranges=[(1105+i,1104+j) for _,i,j in bands]
def paired(d,k=67):
    # Paired t intervals, 3rd-order expansion for the critical value.
    n=len(d)
    def crit(m):
        z=NormalDist().inv_cdf(1-.025/m);v=n-1
        return z+(z**3+z)/(4*v)+(5*z**5+16*z**3+3*z)/(96*v*v)+(3*z**7+19*z**5+17*z**3-15*z)/(384*v**3)
    m=d.mean(axis=0);e=d.std(axis=0,ddof=1)/np.sqrt(n)
    return np.stack([m,m-crit(1)*e,m+crit(1)*e,m-crit(k)*e,m+crit(k)*e],axis=-1)
def slope(y,k=67):
    # Point change per 50 draws. Heteroskedasticity-robust linear fit for descriptive trend.
    n=len(y);x=(np.arange(n)-(n-1)/2)/50
    b=(x@y)/(x@x)
    r=y-y.mean(0)-x[:,None]*b
    h=1/n+x*x/(x@x)
    se=np.linalg.norm(r*(x/(1-h))[:,None],axis=0)/(x@x)
    w=NormalDist().inv_cdf(1-.025/k)
    return np.stack([b,b-1.96*se,b+1.96*se,b-w*se,b+w*se],axis=-1)
def intervals(z):
    return np.stack([z[:,i:j].sum((0,1),dtype='i8') for _,i,j in bands])
def differences(z):
    z=z.astype(float)
    return z-z[...,2,None]
def segment_rate(z):
    return intervals(z)*100/(50*len(z))
def increasing(s):
    return (s[1]>s[0])&(s[2]>s[1])
def assess(grades):
    p=len(grades)
    own,both,solo,anywin=marks(grades)
    hits=intervals(own)
    sh=intervals(solo)
    delta=differences(hits)
    extra=differences(sh)
    f=[increasing(hits),increasing(delta),delta[-1]>0,extra[-1]>0,extra.sum(0)>0]
    flags=np.stack(f)
    pass1=np.all(flags,axis=0);pass1[:3]=False
    halves=[slice(0,p//2),slice(p//2,p)]
    split=np.stack([differences(solo[s].sum((0,1))) for s in halves])
    pass2=pass1&(split>0).all(0)
    groups=np.stack([differences(segment_rate(own[s])) for s in halves])
    byround=differences(solo.mean(0))*100
    worst=np.sort(byround,axis=0)[:-8].mean(0)
    margin=np.minimum(extra[-1]*3,extra.sum(0))
    rank=sorted(range(3,len(names)),key=lambda i:(-int(pass1[i]),-int(pass2[i]),-margin[i],-extra[:,i].sum(),i))
    return dict(flags=flags,pass1=pass1,pass2=pass2,split=split,splitOwn=groups,worst=worst,rank=rank,margin=margin*100/(150*p),delta=delta,extra=extra)
def robust(y,period=10,reps=6000):
    # Fixed-length circular block bootstrap of 150 paired differences
    n=len(y);assert n%period==0
    rng=np.random.default_rng(0x4350323631323137+period)
    start=rng.integers(0,n,(reps,n//period))
    idx=(start[...,None]+np.arange(period))%n
    weights=np.zeros((reps,n))
    np.add.at(weights,(np.arange(reps)[:,None],idx.reshape(reps,n)),1/n)
    v=weights@y
    diff=v-y.mean(0)
    se=diff.std(0,ddof=1)
    t=np.abs(diff)/np.where(se>0,se,np.inf)
    crit=np.quantile(t[:,3:].max(1),.95)
    return np.stack([*np.quantile(v,[.025,.975],axis=0),y.mean(0)-crit*se,y.mean(0)+crit*se],axis=-1)
def gates(grade):
    a=assess(grade);p=len(grade)
    own,both,solo,anywin=marks(grade)
    h=segment_rate(own);s=segment_rate(solo)
    firstdiff=differences(own.mean(0))*100
    sd=differences(solo.mean(0))*100
    return a,h,s,firstdiff,sd
def fmt(x,d=3):
    return np.round(x,d).tolist()
def vectors(z):
    return np.concatenate([paired(z),slope(z),robust(z,10),robust(z,25)],axis=1)
def save_stats(root,grade,raw,areas,seq):
    n=len(grade);assert len(seq)==n
    own,both,solo,joint=marks(grade)
    a,h,s,first,sd=gates(grade)
    extra=differences(s)
    singles=areas[:,:,1::2]/81450.6;unions=areas[:,:,2::2]/81450.6
    assert np.all(np.diff(areas[:,:,-2],axis=1)>=0)
    assert (unions[:,:,2:]>=areas[:,:,:1]/81450.6).all()
    assert (a['extra']==intervals(joint)-intervals(joint)[:,2,None]).all()
    assert np.isclose(areas[:,:,0]/81450.6,unions[:,:,0]).all()
    pre=read('locked.json')
    detail=[['구간','시작','끝','방식','시드','묶음 수','자체 적중','자체%','고정 두 방식 실패','단독','시드당 단독','동시 실패 중 구제%','합산','합산%','자체 차이%p','합산 차이%p','단독 순증','자체 5등','4등','3등','2등','1등','자체 당첨 범위%','합산 당첨 범위%','합산 범위 차이%p','단독 추가한 묶음','단독 잃은 묶음','자체 당첨 회차율 차이 95%하한','상한','합산 당첨 회차율 차이 95%하한','상한','합산 67개 보정 하한','상한']]
    seedrows=[['시드 번호','구간','방식','시드당 회차 수','자체 적중 회차','두 방식 동시 실패','단독 적중 회차','합산 적중 회차','5등','4등','3등','2등','1등']]
    for lab,l,r in windows:
        count=n*(r-l)
        v=slice(l,r)
        miss=(~both[:,v]).sum()
        x=own[:,v].sum((0,1));u=solo[:,v].sum((0,1));y=joint[:,v].sum((0,1))
        sx=own[:,v].sum(1);su=solo[:,v].sum(1);sy=joint[:,v].sum(1)
        sg=grade[:,v].sum(1,dtype='i8')
        add=(solo[:,v]&~solo[:,v,2,None]).sum((0,1));lost=(~solo[:,v]&solo[:,v,2,None]).sum((0,1))
        ci=paired(sd[v]);cx=paired(first[v])
        theoretical=singles[:,v].mean((0,1));total=unions[:,v].mean((0,1))
        assert np.array_equal(add-lost,u-u[2])
        for j,k in enumerate(names):
            if j<2:continue
            detail.append([lab,1105+l,1104+r,k,n,count,x[j],round(100*x[j]/count,6),miss,u[j],round(u[j]/n,5),round(100*u[j]/miss,6),y[j],round(100*y[j]/count,6),round(100*(x[j]-x[2])/count,6),round(100*(y[j]-y[2])/count,6),u[j]-u[2],*sg[:,j].sum(0),round(theoretical[j],7),round(total[j],7),round(total[j]-total[2],7),add[j],lost[j],*fmt(cx[j,1:3],6),*fmt(ci[j,1:],6)])
            for i,p in enumerate(seq):
                seedrows.append([p,lab,k,r-l,sx[i,j],int((~both[i,v]).sum()),su[i,j],sy[i,j],*sg[i,j]])
    csvout(root/'구간별비교.csv',detail);csvout(root/'시드별회차수.csv',seedrows)
    cv=[['방식','설계구간 고정','초기 적중%','중기 적중%','최근 적중%','초기 자체 차이%p','중기 자체 차이%p','최근 자체 차이%p','초기 합산 차이%p','중기 합산 차이%p','최근 합산 차이%p','자체 연속 상승','자체 격차 연속 상승','최근 자체 우위','최근 단독 우위','전체 단독 우위','모두 충족','시드 절반 모두 단독 우위 포함','첫 시드군 단독 순증','뒤 시드군 단독 순증','상위 8회 제외 합산 차이%p','전체와 최근 차이 중 최솟값%p','기존 대비 합산 우세 회차','동률','열세','10게임 당첨 범위 연속 상승','합산 범위 연속 상승']]
    th=np.stack([singles[:,i:j].mean((0,1)) for _,i,j in bands])
    tj=np.stack([unions[:,i:j].mean((0,1)) for _,i,j in bands])
    for i in [2]+a['rank']:
        cv.append([names[i],int(i in pre['picks']),*fmt(h[:,i]),*fmt(differences(h)[:,i]),*fmt(extra[:,i]),*a['flags'][:,i].astype(int),int(a['pass1'][i]),int(a['pass2'][i]),*a['split'][:,i],round(a['worst'][i],5),round(a['margin'][i],5),*((sd[:,i]*v>0).sum() if v else (sd[:,i]==0).sum() for v in [1,0,-1]),int(increasing(th)[i]),int(increasing(tj)[i])])
    csvout(root/'상승조건.csv',cv)
    conf=[['방식','지표','차이%p','회차별 하한95','상한95','67보정 하한','상한','50회당 변화량','추세 하한 HC3','상한','추세 67보정 하한','상한','10회 블록 하한','상한','10회 동시 하한','상한','25회 블록 하한','상한','25회 동시 하한','상한']]
    for desc,y in [('자체',first),('합산',sd),('자체 절대값',100*own.mean(0)),('합산 당첨 범위',differences(unions.mean(0)))]:
        stat=vectors(y)
        for j in range(2,len(names)):conf.append([names[j],desc,*fmt(stat[j],6)])
    csvout(root/'회차별불확실성.csv',conf)
    bank=[['원본','평균 5등 이상','표준편차','하위10%','4등 2게임 이하 비율%','3등 이상 한 장 이상%','1등','4등 평균','5등 평균']]
    for i,name in enumerate(['균형형','실험실2','기존']+list(families)+['G']):
        v=raw[:,:,i];q=v.sum(-1)
        bank.append([name,round(q.mean(),3),round(q.std(),3),np.quantile(q,.1),round(100*(v[:,:,1]<=2).mean(),3),round(100*(v[:,:,2:].sum(-1)>0).mean(),3),v[:,:,-1].sum(),round(v[:,:,1].mean(),3),round(v[:,:,0].mean(),3)])
    csvout(root/'원본진단.csv',bank)
    return a
