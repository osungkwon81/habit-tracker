from design import *
from prepare import csv,cov
prev=old
from statistics import NormalDist
def critical(m):
    z=NormalDist().inv_cdf(1-.025/m);df=149
    return z+(z**3+z)/(4*df)+(5*z**5+16*z**3+3*z)/(96*df**2)+(3*z**7+19*z**5+17*z**3-15*z)/(384*df**3)
def interval(y):
    m=y.mean(0);s=y.std(axis=0,ddof=1)/np.sqrt(len(y))
    return np.stack([m,m-s*critical(1),m+s*critical(1),m-s*critical(184),m+s*critical(184)],axis=-1)
def table(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.reader(f))
def fetch(key):
    meta=read(key+'.json')
    path=key+'.npz'
    assert meta['hash']==sha(path)
    with np.load(path) as file:sel=file['pick'];z=file['area']
    seq,x,v,g,_=inputs(key)
    coord=(np.arange(len(x))[:,None,None],np.arange(150)[None,:,None],sel)
    assert np.array_equal(v[coord],z)
    return meta,x,z,g[coord],sel
def grade(g):
    draws=np.loadtxt(cov/'draws.tsv',dtype=int)
    assert np.array_equal(draws[:,0],np.arange(1,1255)) and all(len(set(row[1:]))==7 for row in draws)
    nums=np.uint64(1)<<(draws[1104:,1:].astype('u8')-1)
    cnt=np.bitwise_count(g&nums[:,:6].sum(1)[None,:,None,None]);bonus=(g&nums[None,:,6,None,None])!=0
    return np.stack([q.sum(-1,dtype='i4') for q in (cnt==3,cnt==4,(cnt==5)&~bonus,(cnt==5)&bonus,cnt==6)],axis=-1)
def longest(x):
    cur=np.zeros((len(x),len(names)),dtype=int);best=cur.copy()
    for i in range(x.shape[1]):cur=(cur+1)*x[:,i];best=np.maximum(cur,best)
    return best
windows=[('최근50',100,150),('최근100',50,150),('최근150',0,150),('초기50',0,50),('중간50',50,100)]
def process(key,prefix):
    meta,x,z,g,sel=fetch(key)
    seq=meta['seq'];n=len(seq)
    f=grade(x.reshape(n,150,2,10))
    miss=~(f.sum((2,3))>0)
    gr=grade(g);h=gr.sum(-1)>0;solo=miss[:,:,None]&h;joint=h|(~miss[:,:,None])
    assert np.array_equal(joint.astype(int)-solo,(~miss)[:,:,None]+np.zeros_like(h,dtype=int))
    d=np.diff(z,axis=1);up=(d>0).all(-1);down=(d<0).all(-1)
    held=up[:,:-1]&((z[:,2:]>z[:,:-2]).all(-1))
    persistent=up[:,:-3].copy()
    for t in (2,3,4):persistent&=(z[:,t:t+146]>z[:,:146]).all(-1)
    peak=longest(up)
    vs=(z>=z[:,:,2:3]).all(-1);vsr=(z>=z[:,:,1:2]).all(-1)
    ts=(z>z[:,:,2:3]).all(-1)
    bothRef=vs&(z>=z[:,:,3:4]).all(-1)
    reuse=(g[:,:,:,:,None]==g[:,:,3,None,None,:]).any(-1).sum(-1)
    vmean=z.mean((0,1))*factor
    tabs=[['방식','기간','시드','묶음','자체 당첨','자체 적중률%','두 방식 실패','단독','단독 평균','구제율%','세 방식 당첨','합산 적중률%','자체 확률%','합산 확률%','5등','4등','3등','2등','1등']]
    trans=[['방식','전환','동시 상승','시드당 상승','동시 하락','0.01%p 동시 상승','최장 연속','상승 다음도 유지','유지 평가 대상','상승 뒤 3회 유지','3회 유지 대상','자체 하락','합산 하락','자체 첫 평균%','자체 끝 평균%','합산 첫 평균%','합산 끝 평균%','B4보다 둘 다 같거나 높음','B4보다 둘 다 높음','R32보다 둘 다 같거나 높음','B4와 L2 모두 충족','L2 게임 유지 평균','초기 상승','중간 상승','최근 상승']]
    detail=[['시드','방식','최근50 단독','최근100 단독','최근150 단독','두 방식 실패','합산 적중','단독 당첨 회차','동시 상승','동시 하락','최장 연속','다음도 유지']]
    bydraw=[['방식','회차','시드','자체 계산 확률%','합산 계산 확률%','동시 상승 시드','동시 하락 시드','자체 적중','두 방식 실패','단독 적중','합산 적중']]
    intervalrows=[['방식','기준','지표','평균 차이%p','95% 하한','95% 상한','184비교 보정 하한','184비교 보정 상한','앞 시드군','뒤 시드군']]
    freq=[['방식','원형','묶음 수']]
    out={}
    for i,k in enumerate(names):
        changes=up[:,:,i];lost=down[:,:,i];r=reuse[:,:,i];own=z[:,:,i]
        first=own[:,0].mean(0)*factor;last=own[:,-1].mean(0)*factor
        zt=(d[:,:,i]<0).sum((0,1));allwin=changes.sum();l=lost.sum();nxt=held[:,:,i].sum()
        row=dict(count=allwin,per=allwin/n,down=l,held=nxt,possible=changes[:,:-1].sum(),p3=persistent[:,:,i].sum(),poss3=changes[:,:-3].sum(),length=peak[:,i].max(),up01=(d[:,:,i]>=815).all(-1).sum(),falls=zt,first=first,last=last,mean=vmean[i],safe=vs[:,:,i].sum(),better=ts[:,:,i].sum(),ref=vsr[:,:,i].sum(),dual=bothRef[:,:,i].sum(),use=r.mean(),bins={},ci={})
        trans.append([k,n*149,allwin,allwin/n,l,row['up01'],row['length'],nxt,row['possible'],row['p3'],row['poss3'],*zt,first[0],last[0],first[1],last[1],row['safe'],row['better'],row['ref'],row['dual'],r.mean(),changes[:,:49].sum(),changes[:,49:99].sum(),changes[:,99:].sum()])
        for b in np.unique(sel[:,:,i]):freq.append([k,pool[b],(sel[:,:,i]==b).sum()])
        for label,left,right in windows:
            ss=(slice(None),slice(left,right),i)
            a=h[ss].sum();b=solo[ss].sum();c=joint[ss].sum()
            cnt=n*(right-left);m=miss[:,left:right].sum()
            prob=z[ss].mean((0,1))*factor;w=gr[ss].sum((0,1))
            row['bins'][label]=dict(h=a,p=a*100/cnt,b=b,m=m,solo=b/n,j=c,jp=c*100/cnt,prob=prob,grades=w)
            tabs.append([k,label,n,cnt,a,100*a/cnt,m,b,b/n,b*100/m,c,100*c/cnt,*prob,*w])
        for j,p in enumerate(seq):
            mask=solo[j,:,i]
            detail.append([p,k,mask[100:].sum(),mask[50:].sum(),mask.sum(),miss[j].sum(),joint[j,:,i].sum(),' '.join(map(str,1105+np.where(mask)[0])),changes[j].sum(),lost[j].sum(),peak[j,i],held[j,:,i].sum()])
        for j in range(150):
            bydraw.append([k,1105+j,n,*(own[:,j].mean(0)*factor),changes[:,j-1].sum() if j else '',lost[:,j-1].sum() if j else '',h[:,j,i].sum(),miss[:,j].sum(),solo[:,j,i].sum(),joint[:,j,i].sum()])
        for j,rk in enumerate(base):
            for measure,mat in [('자체',h),('합산',joint)]:
                pair=(mat[:,:,i].astype(int)-mat[:,:,j])*100
                ci=[*interval(pair.mean(0)),*[q.mean() for q in np.array_split(pair,2,axis=0)]]
                row['ci'][rk+measure]=ci
                intervalrows.append([k,rk,measure,*ci])
        out[k]=row
    prior=table(prev/'결과'/(prefix+'전체비교.csv'))
    for v in prior[1:]:
        if v[0] in base:
            u=out[v[0]]['bins'][v[1]]
            assert [u[p] for p in ['h','b','j']]==[int(v[q]) for q in [4,7,10]]
            assert np.allclose(u['prob'],[float(l) for l in v[12:14]],rtol=0,atol=1e-6)
            assert np.array_equal(u['grades'],list(map(int,v[14:19])))
    for name,rows in [('전체비교',tabs),('확률변화',trans),('단독당첨회차',detail),('회차별',bydraw),('선발구성',freq),('관측차이',intervalrows)]:
        assert len(set(map(len,rows)))==1
        write(prefix+name,rows)
    best=dict(choose=meta['winner'],up=max(names[4:],key=lambda k:out[k]['count']),held=max(names[4:],key=lambda k:out[k]['held']),union=max(names[4:],key=lambda k:out[k]['mean'][1]),joint=max(names[4:],key=lambda k:out[k]['bins']['최근150']['jp']),own=max(names[4:],key=lambda k:out[k]['bins']['최근150']['p']))
    save(root/(prefix+'요약.json'),dict(seq=seq,best=best,data=out))
    print(key,best,'unique_paths',len({v.tobytes() for v in np.moveaxis(sel[:,:,4:],2,0)}),int(time.time()),flush=True)
if __name__=='__main__':
    for key,prefix in [('main',''),('extra','추가')]:
        while not Path(key+'.json').exists() and time.time()<1797515865:time.sleep(1)
        process(key,prefix)
