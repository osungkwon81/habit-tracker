from observed import *
from statistics import NormalDist
def uncertainty(x):
 n=len(x);d=x-x.mean()
 if np.max(d)==np.min(d):return [x.mean(),None,None,None,None,0]
 S=d@d
 for h in range(1,5):S+=2*(1-h/5)*(d[h:]@d[:-h])
 se=math.sqrt(max(0,S)/(n*(n-1)))
 a=1.95996398454*se;b=NormalDist().inv_cdf(1-.025/(5857*3))*se
 return [x.mean(),x.mean()-a,x.mean()+a,x.mean()-b,x.mean()+b,int(np.count_nonzero(x))]
def run():
 m,v,indices=loadmenu();s,ref=allrefs();u=actual();p=freeze()
 keys=m['keys'];sourced=np.load('state/upper.npy')
 cols=list(range(len(keys)))
 # Additional independent draw numbers are not generated here.
 ps=[(k,2*j,2*j+1,g) for j,(k,g) in enumerate(zip(keys,m['gates']))]
 policy=read('선발등록.json')
 trial=read(out/'선정확정.json')
 prov=[];pr=[]
 temps=['Z','W','R','F','E','C']
 for mode,lo,hi in [('',0,71),('추가',71,81)]:
    r=wait(out/(mode+'실측.json'),115)['details']
    raw=expected(s[lo:hi],v['v'][lo:hi].reshape(hi-lo,150,-1,2),ps)
    observed=u['v'][lo:hi].mean((0,1))*100/N
    for j,g in enumerate(m['gates']):
        if not g:assert np.allclose(raw[j,:2],observed[j],atol=1e-9,rtol=0)
    sel=u['src'][lo:hi];chosen=u['action'][lo:hi]
    selected=v['g'][lo:hi][tuple(np.ogrid[:hi-lo,:150,:len(keys)])+(chosen,)]
    keep=(selected[...,None]==ref['g'][lo:hi,:,4,None,None,:]).any(-1).sum(-1)
    report={};ranges=[];summary=[];delta=[];changes=[];src=[]
    for j,k in enumerate(keys):
        z0=r[k]['최근150']
        report[k]=dict(model=raw[j],actual=z0,changes={},margin={})
        n0=hi-lo
        ranges.append([k,*raw[j],100*raw[j,2]/raw[j,3],*observed[j],z0['pairs']])
        if j>=8:
            vgroup=[(sel[:,:,j]<4).sum()]+[((sel[:,:,j]>=4+48*i)&(sel[:,:,j]<4+48*(i+1))).sum() for i in range(5)]
            assert sum(vgroup)==n0*150
            src.append([k,keep[:,:,j].mean(),*vgroup])
        for tag,start0,end0 in windows:
            h=u['h'][lo:hi,start0:end0]
            wins=h>0;tops=h>=2;joins=wins|u['f'][lo:hi,start0:end0,None]
            seq=wins[:,1:]&wins[:,:-1];up=wins[:,:-1]&(h[:,1:]>h[:,:-1])
            report[k]['margin'][tag]={}
            for q in [4,0,5,7]:
                intervals={}
                for name,y in [('연속쌍',seq),('4등이상',tops),('등수상승',up),('자체',wins),('합산',joins)]:
                    diff=y[:,:,j].mean(0)-y[:,:,q].mean(0)
                    a=uncertainty(diff*(100 if name in ['자체','합산'] else len(diff)))
                    intervals[name]=a;delta.append([k,keys[q],tag,name,*a])
                report[k]['margin'][tag][keys[q]]=intervals
        first=v[:,:,j,0]['v'];then=v[:,:,j,1]['v'];active=chosen[:,:,j].astype(bool)
        alt=then[lo:hi]-first[lo:hi]
        z1,u1=alt[active].mean(0)*100/N if active.any() else (0.,0.)
        same=(np.sort(v['g'][lo:hi,:,j,0])==np.sort(v['g'][lo:hi,:,j,1])).all(-1)
        diff=(active&~same).sum()
        changes.append([k,active.sum(),diff,z1,u1,int(u['action'][lo:hi,:,j].sum())])
        report[k]['changes']=dict(active=active.sum(),diff=diff,a=z1,j=u1)
        summary.append([k,*z0['pr'],z0['pairs'],z0['high'],z0['better'],z0['own'],z0['solo'],z0['joint'],*z0['grade'],*[r[k][f'최근{period}'][h0] for period in (50,100,150) for h0 in ['pairs','high','better']]])
    table(mode+'고정모형','방식 모형자체 모형합산 모형연속쌍 직전당첨 전환수 직전당첨전환 직후확률 과거자체확률 과거합산확률 과거연속쌍',ranges)
    table(mode+'차이구간','방식 기준 기간 지표 차이 95하한 95상한 보정하한 보정상한 차이발생회차',delta)
    table(mode+'전환내역','방식 전환조건충족 실제변경 직후자체증감 직후합산증감 전환수',changes)
    table(mode+'경로','방식 Z유지게임수 기준4종 재배치 일부교체 다중교환 공유쌍조정 결합개선',src)
    table(mode+'핵심비교','방식 자체확률 합산확률 연속쌍 상위 등수상승 자체적중 단독 합산 5등 4등 3등 2등 1등 50연속 50상위 50상승 100연속 100상위 100상승 150연속 150상위 150상승',summary)
    save(out/(mode+'비교.json'),dict(when=time.time(),data=report))
 for tag in sources0:
    x,y=fetch(tag)
    for lo,hi,sid in [(0,71,'기본'),(71,81,'추가')]:
        a=y[lo:hi].sum(-1)
        avg=y[lo:hi].mean((0,1))
        core=x['basis']['keep'][lo:hi].mean()
        prov.append([sid,tag,a.mean(),a.std(),a.mean(0).std(ddof=1),core,*avg])
        v0=x['options']['v'][lo:hi];start=4 if tag=='united' else 0
        better=v0[:,:,start:]-ref['v'][lo:hi,:,4,None]
        p0=((better.min(-1)>=0)&(better.max(-1)>0)).any(2)
        pr.append([sid,tag,p0.sum(),p0.mean()*100,*v0.max(2).mean((0,1))*100/N])
 table('원본별','시드군 원본 평균 표준편차 회차평균편차 우선보존 평균5등 평균4등 평균3등 평균2등 평균1등',prov)
 table('방식별가능범위','시드군 원본 개선묶음 개선가능비율 자체최대만선택 합산최대만선택',pr)
 print('analysis',time.time())
sources0=['wheel','repair','forge','steps','crest','united']
if __name__=='__main__':run()
