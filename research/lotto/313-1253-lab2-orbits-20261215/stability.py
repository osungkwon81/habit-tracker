from distribution import *
from analysis import confidence
def compare():
    folders=read('observed.json')
    groups=['탐색','선별','비교','추가']
    fields=['hits','upper']
    choices=[c for c in cases if all(folders[g]['models'][c][k]>folders[g]['models']['현행'][k] for k in fields for g in groups)]
    columns=[['방식','구간','적중차이 %p','4등이상 게임 차이','적중 회차 시드 평균 승','동','패','보정 전 95% 하한','보정 전 95% 상한','4등 이상 게임 비율 차이 %p','보정 전 95% 하한','보정 전 95% 상한']]
    ids=list(dict.fromkeys(choices+read('fixed.json')['codes']+list(read('best.json')['codes'].values())+['H-F52-6A','C-F52-6A','C-G52-3A','R7-F52-6A','C-V21']))
    indices=[cases.index(n) for n in ids]
    keep={}
    for label,seq in zip(groups+['합산'],[range(1,7),range(7,13),range(13,37),range(37,73),range(13,73)]):
        keep[label]={}
        parts=[load(p) for p in seq]
        y=np.stack([z['counts'].reshape(len(z['draws']),748,5)[:,indices] for z in parts])
        base=np.stack([z['controls'][:,0] for z in parts])
        for i,n in enumerate(ids):
            c=y[:,:,i]
            d=confidence(c,base)
            diff=((c.sum(-1)>0).astype(int)-(base.sum(-1)>0)).sum(0)
            signs=[int((np.sign(diff)==k).sum()) for k in (1,0,-1)]
            delta4=c[...,1:].sum(dtype=int)-base[...,1:].sum(dtype=int)
            columns.append([n,label,d['hit']['delta'],delta4,*signs,*d['hit']['ci'],d['upper']['delta'],*d['upper']['ci']])
            keep[label][n]=dict(hit=d['hit'],upper=d['upper'],gain4=delta4,signs=signs)
    table('기간별-현행대비',columns)
    ring=cases.index('R6-F52-6A');rows=[['실제 추첨 회차','비교 시드 수','현행 적중 묶음','7+3 적중 묶음','R6 균등 적중 묶음','R6-F52-6A 적중 묶음','현행 4등 이상','7+3 4등 이상','R6 균등 4등 이상','R6-F52-6A 4등 이상']]
    series=[]
    for section in [range(1,7),range(7,13),range(13,73)]:
        stats=[]
        for p in section:
            z=load(p)
            grades=np.concatenate((z['controls'][:,:2],z['counts'].reshape(len(z['draws']),748,5)[:,[cases.index('R6-무작위'),ring]]),axis=1)
            stats.append(np.stack((grades.sum(-1)>0,grades[...,1:].sum(-1)/10),axis=-1))
        data=np.stack(stats)
        series.append(data.mean(0))
        for t,u in zip(z['draws'],data.sum(0)):rows.append([t,len(section),*u[:,0].astype(int),*np.rint(u[:,1]*10).astype(int)])
    table('R6-회차별',rows)
    x=np.concatenate(series);assert len(x)==941
    results={}
    for stage,b in [('313~1253회',x),('1001~1253회',series[-1])]:
        delta=100*(b[:,-1]-b[:,0])
        n=len(b)
        rng=np.random.default_rng(0x52365354)
        means=[]
        for z in range(80):
            starts=rng.integers(0,n,(250,(n+12)//13))
            batch=(starts[:,:,None]+np.arange(13))%n
            means.append(delta[batch.reshape(250,-1)[:,:n]].mean(1))
        bounds=np.quantile(np.concatenate(means),[.025,.975],axis=0)
        results[stage]=dict(averages=100*b.mean(0),gain=delta.mean(0),block13=bounds,median=np.median(delta,axis=0))
    save('consistency.json',dict(four=choices,areas=keep,robust=results))
    print('four',choices)
    print(results)
if __name__=='__main__':compare()
