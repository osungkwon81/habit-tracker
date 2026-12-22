from diagnostics import *
def split():
    with np.load('results/halves.npz') as f:
        g=f['grades']
        p,r=f['rows'].T
    last=int(p.max())
    head=[['구간','원본 구성','조합 수','5등 이상 평균','5등 이상 표준편차','5등 이상 하위 10%','4등 이상 평균','4등 이상 표준편차','4등 이상 하위 10%','5등','4등','3등','2등','1등','10개 동일 원본 무작위 시 5등 이상 묶음 기대%','4등 이상 묶음 기대%']]
    meta={}
    for tag,a,b in [('탐색',1,6),('선별',7,12),('기본 비교',13,36),('추가',37,last),('합산',13,last)]:
        take=(p>=a)&(p<=b);v=g[take].reshape(b-a+1,-1,2,5)
        meta[tag]={}
        for title,size,x in [('기존',6000,v[:,:,0]),('보강',6000,v[:,:,1]),('전체',12000,v.sum(2))]:
            stat=[];base=[]
            for i in (0,1):
                raw=x[...,i:].sum(-1)
                stat+=[float(raw.mean()),float(raw.std(ddof=1)),float(np.quantile(raw,.1))]
                chance=1-np.prod(1-raw[...,None]/(size-np.arange(10)),axis=-1)
                base.append(float(chance.mean()*100))
            scores=x.sum((0,1))
            head.append([tag,title,size,*stat,*scores,*base])
            meta[tag][title]=dict(summary=stat,grades=scores.tolist(),batch=base)
        meta[tag]['보강-기존']=[estimate(v[:,:,1,k:].sum(-1)-v[:,:,0,k:].sum(-1)) for k in [0,1]]
    table('원본-두그룹',head)
    print(meta['합산'])
    save('halves.json',meta)
if __name__=='__main__':split()
