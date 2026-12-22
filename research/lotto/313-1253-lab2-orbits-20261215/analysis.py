from distribution import *
import os
root=Path.cwd()
sys.path.insert(0,str(src.absolute()))
try:
    os.chdir(src)
    from stats import confidence
finally:
    os.chdir(root)
def get(seq):
    x=[load(i) for i in seq]
    r=np.stack([o['raw'] for o in x])
    final=np.stack([o['counts'].reshape(-1,len(cases),5) for o in x])
    control=np.stack([o['controls'] for o in x])
    a=np.concatenate([final,control[:,:,:2]],axis=2)
    return a,r
def calc(c,raw,labels):
    n=c.shape[0]*c.shape[1]
    h=(c.sum(-1)>0).sum((0,1))
    tot=c.sum((0,1),dtype=int)
    high=tot[:,1:].sum(-1)
    hits4=(c[...,1:].sum(-1)>0).sum((0,1))
    score=((h-h[-2])/sqrt(.23*.77)+(high-high[-2])/sqrt(.01394))/n
    s={}
    for i,name in enumerate(labels):
        s[name]=dict(trials=n,hits=h[i],pct=h[i]*100/n,grades=tot[i],games=tot[i].sum(),upper=high[i],uphits=hits4[i],score=score[i])
    pools={}
    for i,pool in enumerate(P):
        y=raw[:,:,i];u=y.sum(-1);v=y[...,1:].sum(-1)
        pools[pool]=dict(mean=u.mean(),sd=u.std(ddof=1),mean4=v.mean(),sd4=v.std(ddof=1),q=np.quantile(u,[0,.1,.5,.9,1]),
            pct3=100*(y[...,2:].sum(-1)>0).mean(),grades=y.sum((0,1),dtype=int))
    return dict(models=s,pools=pools)
def primary(a,b):
    out=confidence(a,b)
    for k in ['hit','upper','game']:
        for field in ('ci','adjusted'):
            if out[k][field] is not None:out[k][field]=[float(u) for u in out[k][field]]
    return out
def main():
    fixed=read('fixed.json')['codes']
    post=list(dict.fromkeys(read('best.json')['codes'].values()))
    ids=fixed+post
    headline=['현행','7+3','C-무작위','C-P21','C-V21']+ids+['R5-균등분산','R5-P21','R5-V21']
    labels=cases+['현행','7+3']
    last=read('complete.json')['last'];assert last==72
    family={}
    rawrows=[['구간','원본','5등 이상 평균','표준편차','최소','10%','중앙값','90%','최대','4등 이상 평균','4등 이상 표준편차','3등 이상 적중 묶음%','5등','4등','3등','2등','1등']]
    columns=['구간','방식','묶음 수','당첨 묶음','적중률%','당첨 게임','4등 이상 게임','4등 이상 묶음','5등','4등','3등','2등','1등','종합점수']
    rows=[columns];selected=[columns]
    stats=[['방법','대상','구분','차이%p','95%하한','95%상한','보정 하한','보정 상한']]
    intervals={}
    for name,seq in [('탐색',range(1,7)),('선별',range(7,13)),('비교',range(13,37)),('추가',range(37,73)),('합산',range(13,73))]:
        a,r=get(seq)
        out=calc(a,r,labels);family[name]=out
        for k,v in out['pools'].items():
            rawrows.append([name,k,v['mean'],v['sd'],*v['q'],v['mean4'],v['sd4'],v['pct3'],*v['grades']])
        def row(k):
            v=out['models'][k]
            return [name,k,v['trials'],v['hits'],v['pct'],v['games'],v['upper'],v['uphits'],*v['grades'],v['score']]
        rows.extend(row(k) for k in labels)
        selected.extend(row(k) for k in headline)
        if name=='합산':
            for i,k in enumerate(labels[:-2]):
                v=a[:,:,i]
                if i%68:assert out['models'][k]['upper']==out['models'][k]['uphits']
                intervals[k]={}
                for j,t in ((-2,'현행'),(-1,'7+3'),(68*(i//68),'같은 원본 무작위')):
                    ci=primary(v,a[:,:,j]);intervals[k][t]=ci
                    if k in fixed:
                        for key in ('hit','upper'):
                            d=ci[key];stats.append([k,t,key,d['delta'],*d['ci'],*d['adjusted']])
                if k in headline:print(k,round(out['models'][k]['pct'],3),out['models'][k]['grades'],np.round(intervals[k]['현행']['hit']['ci'],2))
        del a,r
    table('원본-과거회차',rawrows);table('회차비교-748',rows);table('주요비교',selected);table('고정후보차이',stats)
    save('observed.json',family);save('comparisons.json',intervals)
    print('보정 후 양수',sum(d[-2]>0 for d in stats[1:]))
    for key in ('탐색','선별','합산'):
        z=family[key]['models']
        print(key,[(i,round(z[i]['pct'],2),int(z[i]['upper'])) for i in ['현행','7+3']+post])
    among=[t for t in cases if S[cases.index(t)%68] not in S[:4]]
    allhits=[]
    for p in range(1,last+1):
        block=load(p)
        for t,g in zip(*np.where(block['raw'][:,:,4])):
            names=[cases[g*68+j] for j in np.where(block['counts'][t,g,:,4])[0]]
            allhits.append([p,int(block['draws'][t]),P[g],int(block['top'][t,g])+1,len(names),' '.join(names)])
    table('원본과-최종1등',[['시드 순번','회차','원본','원본 1등 위치','선발한 방법 수','1등 생존 목록']]+allhits)
    for k in ['비교','추가','합산']:
        z=family[k]['models'];jack=[name for name in among if z[name]['grades'][-1]]
        winners=[max(among,key=lambda name:z[name][metric]) for metric in ['hits','upper','score']]
        print(k,'1등 방법 수',len(jack),'적중·4등·종합 최고',winners)
if __name__=='__main__':main()
