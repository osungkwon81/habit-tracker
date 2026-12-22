from metrics import *
from fit import inputs
def growth_cost(sequences):
    change=np.diff(sequences,axis=1)
    assert (change>=0).all()
    return dict(start=sequences[:,0].mean()/81450.6,end=sequences[:,-1].mean()/81450.6,
        steps=(change>0).sum(1).mean(),flat=(change==0).sum(1).mean(),never=((change==0).all(1)).sum(),maxgain=(sequences[:,-1]-sequences[:,0]).max()/81450.6)
def assembled(seq):
    for p in seq:
        ev=read(f'aggregate/{p}.json')
        for k,path in [('fixed',f'fixed/{p}.tsv'),('picked',f'chosen/{p}.bin'),('bank',f'chosen/{p}.pool'),('score',f'aggregate/{p}.npz')]:
            assert sha(path)==ev[k]
    y,z=loadpanels(seq)
    area1=np.stack([area(p) for p in seq])
    f=[];u=[];v=[]
    for j,p in enumerate(seq):
        info=inputs(p)
        with np.load(f'fit/{p}.npz') as item:
            f.append(item['grades']);u.append(item['raw'])
        assert np.array_equal(info['a'][:,0],area1[j,:,-2]) and np.array_equal(info['a'][:,1],area1[j,:,135])
        assert np.array_equal(area1[j,:,0],area1[j,:,2]) and (info['j']>=area1[j,:,0,None]).all()
        v.append(np.stack([info['a'],info['j']],axis=2).reshape(150,4))
    return np.concatenate((y,np.stack(f)),axis=2),np.concatenate((z,np.stack(u)),axis=2),np.concatenate((area1,np.stack(v)),axis=2)
def full_results(seq,root):
    root=Path(root)
    pre=read('locked.json')
    assert pre['at']<read('aggregate/2101.json')['started'] and pre['designHash']==sha('설계구간.csv')
    for f,h in read('schedule.json')['files'].items():assert sha(f)==h
    assert seq==list(range(2101,2101+len(seq)))
    p=len(seq)
    data,raw,areas=assembled(seq)
    root.mkdir()
    info=save_stats(root,data[:,:,:70],raw[:,:,:12],areas[:,:,:141],seq)
    keys=names+['G-fit','K-fit']
    own,fixedhit,solo,joint=marks(data)
    miss=~fixedhit
    assert (solo[:,0:,...]==(joint&miss[...,None])).all()
    blocks=segment_rate(own)
    cov=areas[:,:,1::2]/81450.6;agg=areas[:,:,2::2]/81450.6
    extra=differences(solo.mean(0))*100
    rates2=differences(own.mean(0))*100
    cs=paired(extra,69);cx=paired(rates2,69)
    sd=paired(differences(agg.mean(0)),69)
    cf=slope(own.mean(0)*100,69)
    o,sh=intervals(own),intervals(solo)
    d=differences(o);delta=differences(sh)
    hal=np.stack([differences(solo[k].sum((0,1))) for k in [slice(0,p//2),slice(p//2,p)]])
    cnd=(increasing(o)&increasing(d)&(d[-1]>0)&(delta[-1]>0)&(delta.sum(0)>0))
    qualified=np.where(cnd)[0]
    assert (info['pass1'][3:]==cnd[3:70]).all()
    ranking=info['rank']
    ranked=[i for i in ranking if cnd[i]]
    shortlist=list(dict.fromkeys([2,*pre['picks'],68,70,71,*ranked[:3],ranking[0],int(np.argmax(joint.sum((0,1))[3:])+3),int(np.argmax(agg.mean((0,1))[3:])+3)]))
    panels=[['회차','시드 수','방식','적중 묶음','고정 두 방식 실패','단독 적중','합산 적중','기존 대비 단독 적중 증감','자체 5등','4등','3등','2등','1등','10게임 당첨 범위%','세 방식 합산 당첨 범위%']]
    vector=[['방식','기간','첫 회차','마지막 회차','시드 수','묶음','적중 묶음','적중률%','두 고정 방식 실패','단독 적중','시드당 단독 적중','실패 중 구제율%','합산 적중','합산 적중률%','기존 대비 단독 순증','기존 대비 합산%p','기존보다 단독 적중 많은 회차','동률 회차','적은 회차','5등','4등','3등','2등','1등','이론 자체%','이론 합산%','이론 합산 차이%p','단독 순증 95% 하한%p','상한','69보정 하한','상한','첫 시드군 단독 순증','뒤 시드군 단독 순증','시드당 단독 적중 최소','시드당 단독 적중 최대','시드당 단독 적중 중앙값','회차 상위5% 제외 합산차이%p']]
    stats={}
    for lab,l,r in windows:
        w=slice(l,r);n=p*(r-l)
        m=miss[:,w].sum()
        stats[lab]={'n':n,'miss':m,'base':n-m,'rows':{}}
        dp=paired(extra[w],69)
        dff=paired(rates2[w],69)
        for j,k in enumerate(keys):
            a=own[:,w,j].sum();s=solo[:,w,j].sum();q=joint[:,w,j].sum()
            inc=s-solo[:,w,2].sum()
            assert q==s+n-m
            vals=data[:,w,j].sum((0,1),dtype='i8')
            if j>=2:
                di=extra[w,j];hemi=[int(solo[h,w,j].sum())-int(solo[h,w,2].sum()) for h in [slice(0,p//2),slice(p//2,p)]]
                sub=solo[:,w,j].sum(1)
                cut=np.sort(di)[:-int(np.ceil((r-l)*.05))].mean()
                vector.append([k,lab,1105+l,1104+r,p,n,a,round(100*a/n,6),m,s,round(s/p,5),round(100*s/m,5),q,round(100*q/n,6),inc,round(100*inc/n,6),(di>0).sum(),(di==0).sum(),(di<0).sum(),*vals,round(cov[:,w,j].mean(),7),round(agg[:,w,j].mean(),7),round(agg[:,w,j].mean()-agg[:,w,2].mean(),7),*fmt(dp[j,1:],5),*hemi,sub.min(),sub.max(),np.median(sub),round(cut,5)])
            stats[lab]['rows'][k]=dict(hit=a,pct=100*a/n,solo=s,eq=s/p,conditional=100*s/m,total=q,combined=100*q/n,inc=inc,pp=100*inc/n,grade=vals,ownarea=cov[:,w,j].mean(),area=agg[:,w,j].mean(),coverdiff=agg[:,w,j].mean()-agg[:,w,2].mean(),ci=dp[j],selfci=dff[j])
    for t in range(150):
        for j in range(2,len(keys)):
            panels.append([1105+t,p,keys[j],own[:,t,j].sum(),miss[:,t].sum(),solo[:,t,j].sum(),joint[:,t,j].sum(),solo[:,t,j].sum()-solo[:,t,2].sum(),*data[:,t,j].sum(0,dtype='i8'),round(cov[:,t,j].mean(),7),round(agg[:,t,j].mean(),7)])
    csvout(root/'전체비교.csv',vector);csvout(root/'회차별집계.csv',panels)
    solo_list=[['시드 번호','방식','실패 회차 수','단독 적중 회차 수','단독 적중 회차 번호','세 방식 합산 회차 수']]
    for i,t in enumerate(seq):
        for j in range(2,len(keys)):
            rounds=np.flatnonzero(solo[i,:,j])+1105
            solo_list.append([t,keys[j],miss[i].sum(),len(rounds),' '.join(map(str,rounds)),joint[i,:,j].sum()])
    csvout(root/'단독적중회차.csv',solo_list)
    gains=areas[:,:,-4]
    # A stored shape can always be relabelled. Carry over the best area of an earlier panel
    # as a lower bound on the incumbent, rather than inferring unobserved draw outcomes.
    warmrows=[]
    for panel in range(2001,2017):
        a=selections(panel)[:,69]
        warmrows.append(max(linear_area(t) for t in a))
    warm=np.maximum(gains[:min(len(seq),16)],np.array(warmrows[:min(len(seq),16)])[:,None])
    rlist=[['시드','회차','G 자체 당첨 결과 수','가능한 추첨','G-fit 합산 결과 수','K-fit 자체 결과 수','K-fit 합산 결과 수','G-grow 자체 범위 증가','G-fit 5등 이상 원본','K-fit 5등 이상 원본']]
    for i,panel in enumerate(seq):
        for t in range(150):
            rlist.append([panel,1105+t,gains[i,t],8145060,areas[i,t,-3],areas[i,t,-2],areas[i,t,-1],int(gains[i,t]-gains[i,t-1]) if t else '',raw[i,t,-2].sum(),raw[i,t,-1].sum()])
    csvout(root/'누적배치.csv',rlist)
    extra_info={}
    for j in range(2,len(keys)):
        y=extra[:,j]
        x=own.mean(0)[:,j]*100
        vv=np.stack([own[s,:].mean(0)[:,j].reshape(3,50).mean(1)*100 for s in [slice(0,p//2),slice(p//2,p)]])
        hc=np.stack([cov[:,i:l,j].mean() for _,i,l in bands])
        hj=np.stack([agg[:,i:l,j].mean() for _,i,l in bands])
        extra_info[keys[j]]=dict(hit=blocks[:,j],relative=differences(blocks)[:,j],joint=segment_rate(joint)[:,j],
            delta=delta[:,j],wins=int((y>0).sum()),ties=int((y==0).sum()),loss=int((y<0).sum()),top8=np.sort(y)[:-8].mean(),
            halfOwn=vv,halfSolo=hal[:,j],qualified=bool(cnd[j]),grows=bool(increasing(o[:,j])),relgrows=bool(increasing(d[:,j])),
            area=hc,combined=hj,ownTrend=cf[j],areaDiff=sd[j],realSolo=cs[j],realOwn=cx[j],
            improveBoth=bool((hal[:,j]>0).all()),raw=raw[:,:,bankids[j] if j<70 else j-58].sum(-1).mean(),
            fairNeverLower=int((np.diff(areas[:,:,1+2*j],axis=1)>=0).all(1).sum()),fairGainFinal=hc[-1]-hc[0])
    out=dict(time=time.time(),p=p,seq=seq,details=stats,rank=[keys[i] for i in ranked],recommendationList=[keys[j] for j in shortlist],
        profiles=extra_info,growth=growth_cost(gains),warm=growth_cost(warm),bestSolo=keys[3+int(joint.sum((0,1))[3:].argmax())],
        bestJointArea=keys[3+int(agg.mean((0,1))[3:].argmax())],gateCounts=info['flags'][:,3:].sum(1),
        recentPanelsWithGains=[keys[j] for j in qualified if j>=3 and (hal[:,j]>0).all()])
    save(root/'summary.json',out)
    return out
def linear_area(g):
    # Distinct repeated vertices of degree two, as constructed by G.
    from itertools import combinations
    m=list(map(int,g));pairs=[(i,j) for i in range(10) for j in range(i) if m[i]&m[j]]
    assert len(pairs)==15
    def n(k):
        return sum(all(m[i]&m[j] for i,j in combinations(v,2)) for v in combinations(range(10),k))
    return 1873800+64*n(3)-n(4)
if __name__=='__main__':
    seq=list(range(2101,read('completed.json')['last']+1))
    summary=full_results(seq,'결과')
    print(len(seq),summary['rank'],summary['bestSolo'],summary['bestJointArea'],summary['growth'])
