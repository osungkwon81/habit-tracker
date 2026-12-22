from select_joint import *
from statistics import NormalDist
factor=100/N
def read(name):return json.loads(Path(name).read_text())
def fetch(tag):
    y=read(tag+'.json')
    assert y['sha']==sha(tag+'.npz') and y['candidates']==names
    seq=y['seq']
    with np.load(tag+'.npz') as data:pick=data['pick'];z=data['counts']
    x,v,g=inputs(seq)
    rr=np.arange(len(seq))[:,None,None];tt=np.arange(150)[None,:,None]
    assert np.array_equal(v[rr,tt,pick],z)
    return x,z,g[rr,tt,pick],pick
def grades(x,g):
    data=np.loadtxt(cov/'draws.tsv',dtype=int)
    assert np.array_equal(data[:,0],np.arange(1,1255))
    assert all(len(set(v[1:]))==7 and min(v[1:])>=1 and max(v[1:])<=45 for v in data)
    bits=np.uint64(1)<<(data[1104:,1:].astype('u8')-1)
    mask=bits[:,:6].sum(1)[None,:,None,None]
    games=np.concatenate([x.reshape(len(x),150,2,10),g],axis=2)
    count=np.bitwise_count(games&mask);bonus=(games&bits[None,:,6,None,None])!=0
    return np.stack([w.sum(-1,dtype='i4') for w in [count==3,count==4,(count==5)&~bonus,(count==5)&bonus,count==6]],-1)
def critical(m):
    n=149;x=NormalDist().inv_cdf(1-.025/m)
    return x+(x**3+x)/(4*n)+(5*x**5+16*x**3+3*x)/(96*n*n)+(3*x**7+19*x**5+17*x**3-15*x)/(384*n**3)
def conf(x):
    mu=x.mean();se=x.std(ddof=1)/np.sqrt(len(x))
    return [mu,mu-critical(1)*se,mu+critical(1)*se,mu-critical(114)*se,mu+critical(114)*se]
def longest(act):
    cur=np.zeros((len(act),len(names)),int);maxrun=cur.copy()
    for i in range(149):
        cur=(cur+1)*act[:,i];maxrun=np.maximum(maxrun,cur)
    return maxrun
def summarize(seq,tag,prefix):
    x,z,g,pick=fetch(tag)
    d=np.diff(z,axis=1);both=(d>0).all(-1);neg=(d<0).all(-1)
    run=longest(both)
    segment=z.reshape(len(z),3,50,len(names),2).mean((0,2))*factor
    all_avg=z.mean((0,1))*factor
    floor=(z>=z[:,:,2:3]).all(-1)
    gain=(z>z[:,:,2:3]).all(-1)
    summary={}
    for i,k in enumerate(names):
        delta=d[:,:,i]
        rises=both[:,:,i]
        wins=rises.sum()
        drop=neg[:,:,i].sum()
        vals=dict(count=wins,down=drop,flat=(delta==0).all(-1).sum(),allflat=(delta>=0).all(-1).sum(),
              ratio=100*rises.mean(),per=wins/len(z),best=run[:,i].max(),avg=run[:,i].mean(),
              arm=(delta>0).sum((0,1)),reduce=(delta<0).sum((0,1)),balance=(delta==0).sum((0,1)),
              safe=floor[:,:,i].sum(),gain=gain[:,:,i].sum(),floor=(z[:,:,i]-z[:,:,2]).min((0,1))*factor,
              full=(rises.all(1)).sum(),neverDown=(delta>=0).all((1,2)).sum(),
              rise01=(delta>=815).all(-1).sum(),rise03=(delta>=2444).all(-1).sum(),rise05=(delta>=4073).all(-1).sum(),
              jump=delta[rises].mean(0)*factor if wins else [0,0],decline=delta[neg[:,:,i]].mean(0)*factor if drop else [0,0],
              first=z[:,0,i].mean(0)*factor,last=z[:,-1,i].mean(0)*factor,segments=segment[:,i],mean=all_avg[i],
              delta=all_avg[i]-all_avg[2],recent=((rises[:,0:49].sum()),rises[:,49:99].sum(),rises[:,99:].sum()),
              trend=(np.diff(segment[:,i],axis=0)>0).all(),
              bins={},ci={})
        summary[k]=vals
    def order(c):return sorted(c,key=lambda i:(-int(summary[names[i]]['count']),-summary[names[i]]['mean'][1],i))
    candidates=range(3,len(names))
    ranking=order(i for i in candidates if floor[:,:,i].all())
    locked=order(i for i in candidates if summary[names[i]]['reduce'][0]==0)
    anyrank=order(candidates)
    assert len(ranking)>=10
    strict=[names[i] for i in candidates if both[:,:,i].all()]
    result=dict(candidates=names,primary=[names[i] for i in ranking],locked=[names[i] for i in locked],
            anyrank=[names[i] for i in anyrank],strict=strict,n=len(seq),top=names[ranking[0]],data=summary)
    if tag=='main':
        save('확률기준선발.json',{k:v for k,v in result.items() if k!='data'})
    gr=grades(x,g)
    iswin=gr.sum(-1)>0;h=iswin[:,:,2:];miss=~iswin[:,:,:2].any(-1)
    solo=h&miss[:,:,None];allwin=h|~miss[:,:,None]
    assert np.array_equal(allwin.astype(int)-solo,(~miss)[:,:,None]+np.zeros_like(h,dtype=int))
    for p0 in range(3):
        for q in range(3):
            oldlab=names[p0]
            i=[100,50,0][q]
            oldpath=prev/'결과'/('전체비교.csv' if tag=='main' else '추가전체비교.csv')
            with oldpath.open(encoding='utf-8-sig') as fd:
                ref=next(r for r in csv.reader(fd) if r[0]==oldlab and r[1]=='최근'+str(150-i))
            assert [int(ref[j]) for j in [5,8,11]]==[mat[:,i:,p0].sum() for mat in [h,solo,allwin]]
            assert list(map(int,ref[16:21]))==gr[:,i:,p0+2].sum((0,1)).tolist()
            assert np.allclose(z[:,i:,p0].mean((0,1))*factor,[float(v) for v in ref[13:15]],atol=1e-7,rtol=0)
    result['bestcombined']=names[max(candidates,key=lambda i:allwin[:,:,i].sum())]
    result['bestprob']=names[max(candidates,key=lambda i:all_avg[i,1])]
    result['bestactual']=names[max(candidates,key=lambda i:h[:,:,i].sum())]
    periods=[('최근50',100,150),('최근100',50,150),('최근150',0,150),('초기50',0,50),('중간50',50,100)]
    rows=[['방식','기간','시드 수','묶음','자체 당첨 묶음','자체 적중률%','고정20장 실패','단독 당첨','단독 시드평균','실패 중 구제율%','세 방식 당첨','합산 적중률%','자체 계산 확률%','합산 계산 확률%','5등','4등','3등','2등','1등']]
    transitions=[['방식','전환','동시 상승','비율%','시드당 동시 상승','두 값 모두 0.01%p 이상 상승','두 값 모두 0.03%p 이상 상승','두 값 모두 0.05%p 이상 상승','동시 하락','모두 유지 또는 상승','둘 다 동일','최장 연속 상승','시드별 최장 평균','자체 상승','자체 유지','자체 하락','합산 상승','합산 유지','합산 하락','동시 상승 때 평균 자체 상승폭%p','합산 상승폭%p','동시 하락 때 자체 변화%p','합산 변화%p','R32 대비 둘 다 비열위인 묶음','R32 대비 둘 다 우위인 묶음','초기 동시 상승','중간 동시 상승','최근 동시 상승','전회차 모두 상승한 시드 수','전회차 두 확률 하락 없는 시드 수']]
    details=[['시드','방식','최근50회 단독','최근100회 단독','최근150회 단독','두 고정 방식 실패','세 방식 합산','단독 적중 회차 번호','두 확률 동시 상승 횟수','최장 연속 상승']]
    cis=[['방식','기준','관측 지표','차이%p','95% 하한','95% 상한','114개 보정 하한','114개 보정 상한']]
    source=[['방식','선발 원형','묶음 수']]
    bydraw=[['방식','회차','자체 계산 확률%','합산 계산 확률%','동시 상승 시드','동시 하락 시드','자체 적중','두 고정 방식 실패','단독 적중','세 방식 적중']]
    for i,k in enumerate(names):
        u=summary[k]
        transitions.append([k,len(z)*149,u['count'],u['ratio'],u['per'],u['rise01'],u['rise03'],u['rise05'],u['down'],u['allflat'],u['flat'],u['best'],u['avg'],*[u[y][j] for j in range(2) for y in ['arm','balance','reduce']],*u['jump'],*u['decline'],u['safe'],u['gain'],*u['recent'],u['full'],u['neverDown']])
        for j in np.unique(pick[:,:,i]):source.append([k,src[j],(pick[:,:,i]==j).sum()])
        for label,l,r in periods:
            b=solo[:,l:r,i].sum();m=miss[:,l:r].sum();n=len(seq)*(r-l);v=h[:,l:r,i].sum();j=allwin[:,l:r,i].sum()
            a=z[:,l:r,i].mean((0,1))*factor;grade=gr[:,l:r,i+2].sum((0,1))
            u['bins'][label]=dict(h=v,p=100*v/n,solo=b/len(seq),b=b,m=m,j=j,jp=100*j/n,grade=grade,prob=a)
            rows.append([k,label,len(seq),n,v,100*v/n,m,b,b/len(seq),100*b/m,j,100*j/n,*a,*grade])
        for j,p in enumerate(seq):
            mask=solo[j,:,i]
            details.append([p,k,mask[100:].sum(),mask[50:].sum(),mask.sum(),miss[j].sum(),allwin[j,:,i].sum(),' '.join(str(q+1105) for q in np.where(mask)[0]),both[j,:,i].sum(),run[j,i]])
        for t in range(150):
            bydraw.append([k,t+1105,*(z[:,t,i].mean(0)*factor),both[:,t-1,i].sum() if t else '',neg[:,t-1,i].sum() if t else '',h[:,t,i].sum(),miss[:,t].sum(),solo[:,t,i].sum(),allwin[:,t,i].sum()])
        for j,k0 in enumerate(BASE):
            for label,mat in [('자체',h),('합산',allwin)]:
                delta=(mat[:,:,i].mean(0)-mat[:,:,j].mean(0))*100
                ci=conf(delta);u['ci'][k0+label]=ci;cis.append([k,k0,label,*ci])
    for label,table in [('전체비교',rows),('확률전환',transitions),('단독당첨회차',details),('회차별',bydraw),('선발비중',source),('구간추정',cis)]:write(prefix+label,table)
    save(out/(prefix+'요약.json'),result)
    print(tag,result['top'],result['anyrank'][:3],result['locked'][:3],result['bestcombined'],result['bestprob'],flush=True)
if __name__=='__main__':
    summarize(group1,'main','')
    summarize(group2,'extra','추가')
