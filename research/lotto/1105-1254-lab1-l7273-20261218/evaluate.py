from rank import *
from statistics import NormalDist
def critical(k):
    z=NormalDist().inv_cdf(1-.025/k);df=149
    return z+(z**3+z)/(4*df)+(5*z**5+16*z**3+3*z)/(96*df**2)+(3*z**7+19*z**5+17*z**3-15*z)/(384*df**3)
def ci(pair,k):
    avg=pair.mean();se=pair.std(ddof=1)/np.sqrt(150)
    a=se*critical(1);b=se*critical(k)
    return [avg,avg-a,avg+a,avg-b,avg+b]
def grade(g,truth):
    z=np.bitwise_count(g&truth[None,:,0,None,None])
    bonus=(g&truth[None,:,1,None,None])!=0
    return np.stack([(z==3).sum(-1),(z==4).sum(-1),((z==5)&~bonus).sum(-1),((z==5)&bonus).sum(-1),(z==6).sum(-1)],axis=-1).astype('u1')
def gettruth():
    filename=cov/'draws.tsv'
    assert sha(filename)==read('실험등록.json')['inputs'][str(filename)]
    raw=np.loadtxt(filename,int)
    assert np.array_equal(raw[:,0],np.arange(1,1255)) and all(len(set(r[1:]))==7 for r in raw)
    assert raw[:,1:].min()==1 and raw[:,1:].max()==45
    b=np.uint64(1)<<(raw[1104:,1:].astype('u8')-1)
    return np.stack([b[:,:6].sum(-1),b[:,6]],axis=1)
bands=[('최근50',100,150),('최근100',50,150),('최근150',0,150),('초기50',0,50),('중간50',50,100)]
def longest(a):
    lengths=np.zeros(len(a),int);c=lengths.copy()
    for t in range(a.shape[1]):
        c=(c+1)*a[:,t];lengths=np.maximum(lengths,c)
    return lengths.max()
def paths(g):
    codes0=np.empty(g.shape[:3],'u1')
    for i in range(len(g)):
        for t in range(150):
            keys=np.sort(g[i,t],axis=1)
            codes0[i,t]=np.unique(keys,axis=0,return_inverse=True)[1].reshape(-1)
    return codes0
def metrics(part,plan):
    tags=plan['tags']
    keys,h,record,proof=compiled(tags,part)
    if part=='main':assert proof==plan['source']
    prefix0='' if part=='main' else '추가'
    s,v,g=stages(tags[-1],part)
    n=len(s['seq']);x=s['x'];a=s['fixed']
    tr=gettruth()
    fixed=grade(x.reshape(n,150,2,10),tr)
    failure=(fixed.sum((2,3))==0)
    gr=grade(g,tr)
    own=gr.sum(-1)>0;solo=own&failure[:,:,None];joint=own|~failure[:,:,None]
    re=measures(g)
    uniq=paths(g)
    ids=np.arange(n)[:,None],np.arange(150)[None,:]
    qc=uniq[(*ids,h[:,:,3])]
    qd=uniq[(*ids,h[:,:,4])]
    firstSeen={};alias={}
    out={};proofs=[];actual=[];curves=[];citable=[];tracks=[]
    ref_own=own[:,:,:5].mean(0)*100
    ref_joint=joint[:,:,:5].mean(0)*100
    for j,key in enumerate(keys):
        p=h[:,:,j]
        ident=uniq[(*ids,p)].tobytes()
        if j>=5 and ident in firstSeen:
            alias[key]=firstSeen[ident]
            out[key]=out[alias[key]]
            continue
        if j>=5:firstSeen[ident]=key
        ix=(*ids,p);z=v[ix];m=re[ix]
        diff=np.diff(z,axis=1)
        rise=(diff>0).all(-1);fall=(diff<0).all(-1)
        hold=rise[:,:-1]&(z[:,2:]>z[:,:-2]).all(-1)
        persistent=rise[:,:-3].copy()
        for t in (2,3,4):persistent&=(z[:,t:146+t]>z[:,:146]).all(-1)
        step=(diff>=815).all(-1);freq=(diff>0).sum((0,1))
        u=own[ix];l=solo[ix];y=joint[ix];hist=gr[ix]
        assert np.array_equal(y.astype('i4')-l,(~failure).astype('i4'))
        gap=z[:,:,1]-a;raw=np.diff(gap,axis=1)
        mean=z.mean((0,1))*100/N
        ab=(z>=v[:,:,3]).all(-1);gt=(z>v[:,:,3]).all(-1)
        row=dict(k=m[:,:,0].mean(),u=m[:,:,1].mean(),minimum=m[:,:,0].min(),same=(uniq[ix]==qc).sum(),same73=(uniq[ix]==qd).sum(),
            safe=ab.sum(),better=gt.sum(),ok73=(z>=v[:,:,4]).all(-1).sum(),both=(z>v[:,:,3:5].max(2)).all(-1).sum(),
            mean=mean,first=z[:,0].mean(0)*100/N,last=z[:,-1].mean(0)*100/N,
            add=gap.mean()*100/N,up=rise.sum(),when=rise.mean()*100,down=fall.sum(),downrate=fall.mean()*100,
            stay=(diff>=0).all(-1).sum(),big=step.sum(),carry=hold.sum(),possible=rise[:,:-1].sum(),
            p3=persistent.sum(),poss3=rise[:,:-3].sum(),peak=longest(rise),
            falls=(diff<0).sum((0,1)),rises=freq,anchor_up=(rise&(np.diff(a,axis=1)>0)).sum(),
            lift=((raw>0)&(diff[:,:,0]>0)).sum(),depth=diff[rise].mean(0)*100/N if rise.any() else [0,0],
            bins={},ci={})
        for label,lo,hi in bands:
            S=(slice(None),slice(lo,hi))
            count=n*(hi-lo);miss=failure[S].sum();gradecount=hist[S].sum((0,1))
            prob=z[S].mean((0,1))*100/N
            row['bins'][label]=dict(prob=prob,add=gap[S].mean()*100/N,h=u[S].sum(),p=u[S].mean()*100,b=l[S].sum(),solo=l[S].sum()/n,m=miss,within=l[S].sum()*100/miss,
                j=y[S].sum(),jp=y[S].mean()*100,grades=gradecount,game=gradecount.sum()*10/count)
        if j>=5:
            r=record[key]
            assert row['up']==r['up'] and row['carry']==r['held']
            assert abs(row['mean'][1]-r['joint']*100/N)<1e-8
            assert (row['safe']==n*150 and not(key.startswith('Z-') and key[3] in '56'))==r['eligible']
        for pos,name in enumerate(codes):
            for field,raw0,ref0 in [('자체',u,ref_own),('합산',y,ref_joint)]:
                pair=raw0.mean(0)*100-ref0[:,pos]
                row['ci'][name+field]=ci(pair,len(record)*5*2)
        out[key]=row
    print(part,'unique',len(firstSeen),'seconds',int(time.time()),flush=True)
    for key,row in out.items():
        for lab,b in row['bins'].items():
            actual.append([key,lab,n,b['h'],b['p'],b['m'],b['b'],b['solo'],b['within'],b['j'],b['jp'],*b['prob'],b['add'],*b['grades'],b['game']])
        for q,w in row['ci'].items():proofs.append([key,q,*w])
        curves.append([key,alias.get(key,''),row['k'],row['u'],row['minimum'],row['same'],row['same73'],row['safe'],row['better'],row['ok73'],row['both'],*row['mean'],row['add'],n*149,row['up'],row['when'],row['down'],row['downrate'],row['big'],row['carry'],row['possible'],row['p3'],row['poss3'],row['peak'],*row['falls'],*row['first'],*row['last'],row['anchor_up'],row['lift'],*row['depth']])
    prior=lb.table(prefix/'결과'/(prefix0+'전체비교.csv'))
    for r in prior[1:]:
        if r[0] in codes:
            cur=out[r[0]]['bins'][r[1]]
            assert [cur['h'],cur['b'],cur['j']]==[int(r[i]) for i in (4,7,10)]
            assert np.array_equal(cur['grades'],np.array(r[14:19],int))
            assert np.allclose(cur['prob'],np.array(r[12:14],float),rtol=0,atol=1e-6)
    olddata=read(prefix/'결과'/(prefix0+'요약.json'))['data']
    for key in codes:
        b=out[key];ref=olddata[key]
        assert [b['up'],b['down'],b['carry'],b['big']]==[ref['count'],ref['down'],ref['held'],ref['up01']]
    obs=read('결과/관측참고.json') if part=='extra' else dict(top=max(record,key=lambda k:out[k]['bins']['최근150']['jp']),eligible_top=max((k for k in record if record[k]['eligible']),key=lambda k:out[k]['bins']['최근150']['jp']))
    if part=='main':save('결과/관측참고.json',obs)
    details=list(dict.fromkeys(codes+list(plan['chosen'].values())+list(obs.values())))
    detail={}
    for key in details:
        j=keys.index(key);p=h[:,:,j];ix=(*ids,p);z=v[ix]
        u=own[ix];l=solo[ix];y=joint[ix];hist=gr[ix]
        detail[key]={}
        for i,seed in enumerate(s['seq']):
            rounds=(np.where(l[i])[0]+1105).tolist()
            assert len(rounds)==l[i].sum()
            detail[key][str(seed)]=rounds
            citable.append([key,seed,l[i,100:].sum(),l[i,50:].sum(),l[i].sum(),failure[i].sum(),y[i].sum(),' '.join(map(str,rounds))])
        for i in range(150):
            tracks.append([key,i+1105,n,*list(z[:,i].mean(0)*100/N),a[:,i].mean()*100/N,(z[:,i,1]-a[:,i]).mean()*100/N,u[:,i].sum(),l[:,i].sum(),y[:,i].sum(),*hist[:,i].sum(0)])
    save(result/(prefix0+'단독.json'),detail)
    save(result/(prefix0+'요약.json'),dict(count=n,unique=len(firstSeen),aliases=alias,data=out,time=time.time()))
    crit=len(record)*10
    for title,header,rows in [
        ('기간별비교','설정 구간 시드 자체당첨 자체적중률% 두방식실패 단독당첨 단독평균 조건부적중률% 합산당첨 합산적중률% 자체계산% 합산계산% 추가범위%p 5등 4등 3등 2등 1등 게임당적중률%',actual),
        ('확률변화','설정 동일선발 L2유지 L72유지 L2최소 L72동일 L73동일 L72이상 L72초과 L73이상 양쪽모두초과 자체% 합산% 추가범위%p 전환 동반상승 동반상승률% 동반하락 동반하락률% 양쪽0.01%p상승 다음도유지 유지대상 3회유지 3회대상 연속최장 자체하락 합산하락 최초자체% 최초합산% 마지막자체% 마지막합산% 고정도상승 자체와단독상승 자체상승평균폭%p 합산상승평균폭%p',curves),
        ('관측차이',f'설정 기준 평균차%p 95%하한 95%상한 보정{crit}하한 보정{crit}상한',proofs),
        ('단독당첨회차','방식 시드 최근50 최근100 최근150 고정실패 합산적중 단독회차목록',citable),
        ('회차별','방식 회차 시드 자체% 합산% 고정20장% 추가범위%p 자체적중 단독적중 합산적중 5등 4등 3등 2등 1등',tracks)]:
        assert all(len(r)==len(header.split()) for r in rows),title
        write(prefix0+title,[header.split()]+rows)
    print(part,obs,out[plan['chosen']['main']]['mean'],time.time(),flush=True)
if __name__=='__main__':
    plan=read('결과/선발확정.json')
    for p in ['main','extra']:metrics(p,plan)
