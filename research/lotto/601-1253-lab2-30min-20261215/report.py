from labels import *
from direct import labels as dr
from statistics import NormalDist
import csv,sys
oname=['탐색','선별','비교','반복','비교+반복','과거 추가','새 시드']
def table(name,rows):
    with open(name+'.csv','x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerows(rows)
def stack(arr):
    return {k:np.stack([s[k] for s in arr]) for k in arr[0]}
def data(panels,ids):
    basic,extra=[],[]
    constant=fixed()
    for p in panels:
        if p<=48:
            z=readscore(p)
            with np.load(f'results/cover-{p:02d}.npz') as cv:
                assert np.array_equal(metric(cv['grades']),z['last'][:,constant])
                cover=np.full((len(z['round']),len(ids)),-1,dtype=int)
                cover[:,:len(constant)]=cv['area']
                span=np.zeros_like(cover)
                span[:,:len(constant)]=cv['spans']
            if len(ids)>len(constant):
                with np.load(f'results/post-{p:02d}.npz') as post:
                    cover[:,len(constant):]=post['area']
                    span[:,len(constant):]=post['spans']
            for field,den in [('first',80),('mid',10),('last',1)]:
                z[field]=z[field][:,[i//den if i!=K or den==1 else 0 for i in ids]]
                if den>1:z[field][:,1]=0
            z.update(area=cover,span=span)
        else:
            with np.load(f'results/extra-{p}.npz') as f:z={k:f[k] for k in f.files if k!='picks'}
        basic.append(z)
        with np.load(f'results/direct-{p:02d}.npz') as f:
            extra.append(dict(last=metric(f['grades']),area=f['area'],span=f['span']))
    return stack(basic),stack(extra)
def evalsets(u,area,span,raw):
    hit=(u.sum(-1)>0);records=hit.size
    out=dict(hits=int(hit.sum()),n=records,pct=100*hit.mean(),games=int(u.sum()),per_game=10*u.sum()/records,grades=u.sum((0,1)).tolist(),
        unique_rounds=len(hit[0]),seeds=len(hit),one_rounds=int(np.sum(u[:,:,4].sum(0)>0)))
    if np.min(area)>=0:out.update(exact=area.mean()/81450.6,span=span.mean())
    if raw is not None:
        out.update(raw=raw.sum((0,1)).tolist(),avg=raw.sum(-1).mean(),sd=raw.sum(-1).std(ddof=1))
    return out
def interval(a,b,multiplicity=32):
    d=(a-b).mean(0)*100
    se=d.std(ddof=1)/np.sqrt(len(d));v=len(d)-1
    def limits(budget):
        z=NormalDist().inv_cdf(1-.025/budget)
        t=z+(z**3+z)/(4*v)+(5*z**5+16*z**3+3*z)/(96*v*v)
        return [d.mean()-t*se,d.mean()+t*se]
    return dict(diff=d.mean(),unadjusted=limits(1),adjusted=limits(multiplicity))
def summarize(panels,ids):
    z,alt=data(panels,ids)
    labs=[case(i) for i in ids]+['직행 '+s for s in dr]
    joined={k:np.concatenate([z[k],alt[k]],axis=2) for k in ('last','area','span')}
    u=joined['last']
    hits=(u.sum(-1)>0).astype(float);winrate=u.sum(-1)/10
    result={}
    for j,name in enumerate(labs):
        x=evalsets(u[:,:,j],joined['area'][:,:,j],joined['span'][:,:,j],z['raw'])
        if 0<=j<len(ids) and ids[j]!=K:
            x['first']=z['first'][:,:,j].sum((0,1)).tolist()
            x['mid']=z['mid'][:,:,j].sum((0,1)).tolist()
            x['first_mean']=z['first'][:,:,j].sum(-1).mean()
            x['mid_mean']=z['mid'][:,:,j].sum(-1).mean()
        for k,ref in enumerate(['vs_app','vs_random']):
            x[ref]=dict(hit=interval(hits[:,:,j],hits[:,:,k]),game=interval(winrate[:,:,j],winrate[:,:,k]),
                        gains=int(((hits[:,:,j]>0)&(hits[:,:,k]==0)).sum()),losses=int(((hits[:,:,j]==0)&(hits[:,:,k]>0)).sum()))
        result[name]=x
    return result
def allcases():
    ids=list(range(N)); rows=[];firsts=[]
    detail=[]
    for tag,pp in [('탐색',range(1,5)),('선별',range(5,9)),('비교',range(9,25)),('반복',range(25,49))]:
        n=0;h=np.zeros(N,dtype=int);u=np.zeros((N,5),int);w=np.zeros(A,int);g=np.zeros(A*B,int)
        for p in pp:
            z=readscore(p);n+=len(z['round'])
            v=z['last']
            h+=(v.sum(-1)>0).sum(0);u+=v.sum(0,dtype=int)
            w+=z['first'][:,:,4].sum(0,dtype=int);g+=z['mid'][:,:,4].sum(0,dtype=int)
            for k in np.flatnonzero(z['raw'][:,4]):
                rr=int(z['round'][k])
                f,m,t=[np.flatnonzero(z[field][k,:,4]) for field in ('first','mid','last')]
                firsts.append([tag,p,rr,str(int(z['seed'][k])),len(f),len(m),len(t),' / '.join(case(int(i)) for i in t)])
                for i in t:detail.append([rr,p,case(int(i)),*desc(int(i))])
        rows.append((n,h,u,w,g))
    table('1등-경로',[['구간','시드','회차','생성시드','160개 생존 방식 수(32)','48개 생존 방식 수(256)','최종 생존 방식 수(대조 포함)','최종 케이스']]+firsts)
    table('1등-케이스',[['회차','시드','케이스','160선발','48선발','10선발']]+detail)
    s,h,u,w,g=[x+y for x,y in zip(rows[2],rows[3])]
    header=['케이스','160개','48개','최종 10게임','탐색 적중률%','선별 적중률%','비교 적중률%','반복 적중률%','비교+반복 적중 수','분모','적중률%','종합 5등 이상 게임','5등','4등','3등','2등','1등','160개에 남은 1등','48개에 남은 1등']
    def row(i):
        return [case(i),*desc(i),*[100*r[1][i]/r[0] for r in rows],h[i],s,100*h[i]/s,u[i].sum(),*u[i],w[i//80] if i<K else '',g[i//10] if i<K else '']
    table('전체-케이스',[header]+[row(i) for i in ids])
    return firsts
def store_summary(report):
    save('summary.json',report)
    stats=[['구간','케이스','시드 수','회차 수','적중 묶음','전체 묶음','적중률%','당첨 게임','5등','4등','3등','2등','1등','공정 적중 확률%','평균 사용 번호 수','원본 평균','160개 평균','48개 평균','원본 1등','160개 1등','48개 1등','현행과 적중률 차이%p','95% 하한','95% 상한','32비교 보정 하한(고정 8개)','32비교 보정 상한(고정 8개)']]
    plan=[case(i) for i in fixed()[2:]]
    for tag,all in report.items():
        for key,x in all.items():
            diff=x['vs_app']['hit']
            stats.append([tag,key,x['seeds'],x['unique_rounds'],x['hits'],x['n'],x['pct'],x['games'],*x['grades'],x.get('exact',''),x.get('span',''),x['avg'],x.get('first_mean',''),x.get('mid_mean',''),x['raw'][4],x.get('first',['']*5)[4],x.get('mid',['']*5)[4],diff['diff'],*diff['unadjusted'],*(diff['adjusted'] if key in plan and tag=='비교+반복' else ['',''])])
    table('단계별-비교',stats)
if __name__=='__main__':
    ids=obj('special-lock.json')['ids']
    groups=[range(1,5),range(5,9),range(9,25),range(25,49),range(9,49)]
    for start in (49,65):
        groups.append([p for p in range(start,start+16) if Path(f'results/extra-{p}.npz').is_file()])
    report={tag:summarize(group,ids) for tag,group in zip(oname,groups) if group}
    lst=allcases()
    store_summary(report)
    print('jackpots',len(lst),len(set(e[2] for e in lst if e[6]>0)))
    for tag,all in list(report.items())[4:]:
        for key,x in all.items():print(tag,key,x['hits'],x['n'],round(x['pct'],3),x['grades'],round(x.get('exact',-1),4))
