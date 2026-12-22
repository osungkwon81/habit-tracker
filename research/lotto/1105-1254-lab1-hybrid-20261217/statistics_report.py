from refine import *
allnames=names+extra+refined_names
from statistics import NormalDist
import csv
from collections import Counter
from math import sqrt
N=8145060
factor=100/N
root=Path("결과")
mainpanels=list(range(2101,2172))
morepanels=list(range(3001,3011))
def writer(name,rows):
    with (root/(name+'.csv')).open('x',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerows(rows)
def readall(seq):
    scores=[];pr=[];anchors=[];raw=[];fallback=[];choose=[]
    for p in seq:
        m=load(p);s=secondary(p);u=refined(p)
        meta(p,f'refined/{p}.json')
        with np.load(f'runs/{p}.npz') as a,np.load(f'secondary/{p}.npz') as b,np.load(f'refined/{p}.npz') as c:
            scores.append(np.concatenate([a['grade'],b['grade'],c['grade']],1))
            pr.append(np.concatenate([m['wins'],s['wins'],u['wins']],1))
            anchors.append(a['anchor'])
            raw.append(np.concatenate([a['raw'],b['raw'][:,None],c['raw'][:,None]],1))
            choose.append(np.concatenate([m['choice'],s['choice'],u['choice'][:,:3]],1))
            fallback.append(np.concatenate([m['fallback'],s['fallback']],1))
    return [np.stack(t) for t in [scores,pr,anchors,raw,fallback,choose]]
def intervals(d):
    # Paired difference of round means. Student criticals via normal expansion at df>=49.
    n=d.shape[0]
    def crit(k):
        z=NormalDist().inv_cdf(1-.025/k);v=n-1
        return z+(z**3+z)/(4*v)+(5*z**5+16*z**3+3*z)/(96*v*v)+(3*z**7+19*z**5+17*z**3-15*z)/(384*v**3)
    m=d.mean(axis=0);e=d.std(axis=0,ddof=1)/np.sqrt(n)
    return np.stack([m,m-crit(1)*e,m+crit(1)*e,m-crit(51*3)*e,m+crit(51*3)*e],axis=-1)
def rank(z):
    avg=z.mean((0,1))
    dif=np.diff(z,axis=1)
    out=[]
    for group in [range(3,29),range(29,44),range(44,54),range(3,54)]:
        good=[i for i in group if (dif[:,:,i,0]>=0).all() and (dif[:,:,i,0]>0).any() and avg[i,0]>=avg[2,0]]
        order=sorted(good,key=lambda i:-avg[i,1])
        out.append([allnames[i] for i in order])
    return out
windows=[('최근50',100,150),('최근100',50,150),('최근150',0,150),('초기50',0,50),('중간50',50,100)]
def pack(seq,prefix,record=True):
    grades,z,f,raw,fall,choice=readall(seq)
    assert grades.shape==(len(seq),150,56,5) and z.shape==(len(seq),150,54,2)
    hits=grades.sum(-1)>0;single=hits[:,:,2:];fixedhit=hits[:,:,:2].any(-1)
    solo=single&~fixedhit[:,:,None];joint=single|fixedhit[:,:,None]
    assert np.array_equal(joint.astype(int)-solo,fixedhit[:,:,None]+np.zeros_like(solo,dtype=int))
    d=np.diff(z,axis=1)
    start=z[:,0].mean(axis=0)*factor;end=z[:,-1].mean(axis=0)*factor
    counts=np.stack([(d>0).sum((0,1)),(d==0).sum((0,1)),(d<0).sum((0,1))],-1)
    assert (counts.sum(-1)==len(seq)*149).all()
    ok=rank(z)
    rows=[['방식','기간','회차','시드','묶음','자체 적중','자체 적중률%','두 방식 실패','단독 횟수','단독 시드평균 회차','두 방식 실패 중 구제율%','합산 적중','합산 적중률%','자체 계산 확률%','합산 계산 확률%','두 방식 실패 시 조건부 계산 확률%','5등','4등','3등','2등','1등','기존 대비 합산 차이%p','G-fit 대비 합산 차이%p','D-V 대비 합산 차이%p']]
    trends=[['방식','단위','전체 평균%','처음%','마지막%','차이%p','1105~1154%','1155~1204%','1205~1254%','전체 전환','상승','유지','하락','매회 상승 시드','하락 없는 시드','기존보다 높음','G-fit보다 높음','D-V보다 높음','기존보다 낮음','G-fit보다 낮음','D-V보다 낮음']]
    groups=[['방식','기준','항목','관측 차이%p','95% 하한','95% 상한','153비교 보정 하한','153비교 보정 상한','앞 시드군 평균%p','뒤 시드군 평균%p','유리한 8회 제외%p','불리한 8회 제외%p','앞선 회차','같은 회차','뒤진 회차']]
    detail=[['시드','방식','최근50 단독','최근100 단독','최근150 단독','고정 두 방식 실패','세 방식 합산','1105~1254 단독 당첨 회차 번호']]
    profiles=[['방식','기준','같은 회차 두 확률 모두 상승','두 확률 모두 같거나 상승','둘 다 하락','당첨 확률 차이 평균%p','합산 확률 차이 평균%p','합산 차이 5%지점','합산 차이 중앙값','합산 차이 95%지점']]
    data={k:dict(name=k,periods={},evidence={},trace={},compare={}) for k in allnames}
    for label,l,r in windows:
        ss=(slice(None),slice(l,r))
        h=single[ss].sum((0,1));j=joint[ss].sum((0,1));b=solo[ss].sum((0,1))
        n=len(seq)*(r-l);miss=n-fixedhit[ss].sum()
        ag=grades[ss][:,:,2:].sum((0,1)).astype(int)
        v=z[ss].mean((0,1))*factor
        cond=(z[ss][:,:,:,1]-f[ss][:,:,None]).sum((0,1))*100/(N-f[ss]).sum()
        assert (j-b==n-miss).all()
        for i,k in enumerate(allnames):
            res=[*ag[i]]
            item=dict(n=n,h=int(h[i]),p=100*h[i]/n,b=int(b[i]),solo=b[i]/len(seq),miss=int(miss),conditional=100*b[i]/miss,
                      j=int(j[i]),jp=100*j[i]/n,own=v[i,0],union=v[i,1],pc=cond[i],grade=res)
            data[k]['periods'][label]=item
            rows.append([k,label,f'{1105+l}~{1104+r}',len(seq),n,h[i],round(item['p'],6),miss,b[i],round(b[i]/len(seq),6),round(item['conditional'],6),j[i],round(item['jp'],6),*np.round(v[i],8),round(cond[i],8),*res,*np.round((j[i].astype(float)-j[:3].astype(float))*100/n,6)])
    for mode,api in [('자체',single),('합산',joint)]:
        y=api.mean(0)*100
        for ref in range(3):
            diff=y-y[:,ref,None];ci=intervals(diff);dd=np.sort(diff,axis=0)
            for i,k in enumerate(allnames):
                a,b=np.array_split(api,2,axis=0)
                ed=[100*(t[:,:,i].mean()-t[:,:,ref].mean()) for t in (a,b)]
                cand=[*ci[i],*ed,dd[:-8,i].mean(),dd[8:,i].mean()]
                n=[int((diff[:,i]>0).sum()),int((diff[:,i]==0).sum()),int((diff[:,i]<0).sum())]
                groups.append([k,allnames[ref],mode,*np.round(cand,6),*n])
                data[k]['evidence'][mode+allnames[ref]]=[*cand,*n]
    avg=z.mean((0,1))*factor
    for i,k in enumerate(allnames):
        for h,label in enumerate(['자체','합산']):
            arr=z[:,:,i,h];cc=counts[i,h]
            vs=z[:,:,:3,h]
            higher=(arr[:,:,None]>vs).sum((0,1));lower=(arr[:,:,None]<vs).sum((0,1))
            lo=int((d[:,:,i,h]>0).all(1).sum());nh=int((d[:,:,i,h]>=0).all(1).sum())
            means=[p.mean()*factor for p in np.split(arr,3,axis=1)]
            trends.append([k,label,*np.round([avg[i,h],start[i,h],end[i,h],end[i,h]-start[i,h],*means],8),len(seq)*149,*cc,lo,nh,*higher,*lower])
            data[k]['trace'][label]=dict(start=start[i,h],end=end[i,h],segments=means,up=cc[0],flat=cc[1],down=cc[2],strict=lo,noLoss=nh)
        for ref in range(3):
            delta=z[:,:,i]-z[:,:,ref]
            both=[(delta>0).all(-1).sum(),(delta>=0).all(-1).sum(),(delta<0).all(-1).sum()]
            deltaP=delta.mean((0,1))*factor
            q=np.percentile(delta[:,:,1],[5,50,95])*factor
            profiles.append([k,allnames[ref],*both,*np.round(deltaP,8),*np.round(q,8)])
            data[k]['compare'][allnames[ref]]=[*both,*deltaP,*q]
        for j,p in enumerate(seq):
            mask=solo[j,:,i];ids=(np.where(mask)[0]+1105).tolist()
            detail.append([p,k,mask[100:].sum(),mask[50:].sum(),len(ids),150-fixedhit[j].sum(),joint[j,:,i].sum(),' '.join(map(str,ids))])
    orig=[['원본','원본 5등 이상 평균','표준편차','하위10%','중앙값','상위10%','5등 평균','4등 평균','3등 총합','2등 총합','1등 총합']]
    for i,tag in enumerate(['T','M','A','R']):
        y=raw[:,:,i];q=y.sum(axis=2)
        orig.append([tag,q.mean(),q.std(),*np.percentile(q,[10,50,90]),*y.mean((0,1))[:2],*y.sum((0,1))[2:]])
    selected=[['방식','선발 원천','묶음 수']]
    for i,tag in enumerate(['E-Max','E-Sum','E-Up','E-D','E-G','A-Max','A-Up','A-D','A-G','R-Free','R-D','R-Step']):
        source=names if i<5 else (extra[:11] if i<9 else refined_names[:7])+['G-fit','D-V']
        for j,n in Counter(choice[:,:,i].ravel()).most_common():selected.append([tag,source[j],n])
    fallback=dict(zip(['E-Up','E-D','E-G','A-Max','A-Up','A-D','A-G'],fall.sum((0,1))))
    best={kind:allnames[np.argmax(value)] for kind,value in [('own',avg[:,0]),('union',avg[:,1]),('actual',single.sum((0,1))),('actual30',joint.sum((0,1)))]}
    answer=dict(seq=seq,order=ok,best=best,data=data,fallback=fallback,anchor=dict(p=f.mean()*factor,actual=fixedhit.mean()*100))
    if record:
        if not prefix:checkbase(answer)
        for k,v in [('전체비교',rows),('직전회차확률',trends),('불확실성',groups),('단독당첨회차',detail),('같은회차확률',profiles),('원본분포',orig),('최종선발구성',selected)]:
            writer(prefix+k,v)
        per=[['방식','회차','시드 수','자체 확률%','합산 확률%','자체 적중','두 방식 실패','단독 적중','합산 적중']]
        for i,name in enumerate(allnames):
            for t in range(150):
                per.append([name,t+1105,len(seq),*np.round(z[:,t,i].mean(0)*factor,8),single[:,t,i].sum(),(~fixedhit[:,t]).sum(),solo[:,t,i].sum(),joint[:,t,i].sum()])
        writer(prefix+'회차별',per)
        save_report(prefix+'요약',answer)
    return answer
def save_report(tag,data):
    with (root/(tag+'.json')).open('x') as f:json.dump(data,f,ensure_ascii=False,default=lambda v:v.tolist(),separators=(',',':'))
def checkbase(ans):
    data=ans['data']
    with (OLD/'결과/전체비교.csv').open(encoding='utf-8-sig') as fp:
        for row in list(csv.reader(fp))[1:]:
            if row[0] in base and row[1] in data[row[0]]['periods']:
                cur=data[row[0]]['periods'][row[1]]
                for j,key in [(6,'h'),(9,'b'),(12,'j')]:
                    assert int(row[j])==cur[key],(row,key)
                assert np.allclose([float(row[24]),float(row[25])],[cur['own'],cur['union']],rtol=0,atol=1e-5)
                assert list(map(int,row[19:24]))==cur['grade']
if __name__=='__main__':
    for seq,prefix in [(mainpanels,''),(morepanels,'추가')]:
        while not Path(f'refined/{seq[-1]}.json').exists() and time.time()<1797513640:time.sleep(3)
        ans=pack(seq,prefix)
        print(prefix,ans['best'],[q[:2] for q in ans['order']],ans['fallback'],flush=True)
