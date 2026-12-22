from metrics import *
from collections import Counter
def main():
    a,c=totals()
    h=c.any(-1)
    assert np.array_equal(h[:,:,:38],a[:,:,:,9]>=3)
    panels=[]
    for p,start in enumerate([1106,1156,1206]):
        end=start+49
        panels.append(h[:,start-1106:end-1105].mean((0,1)))
    focus=[0,1,101,2162,1311,2282]
    head=['번호','방식','구분','집계','최근 회차 수','시작','끝','당첨 묶음','전체 묶음','당첨률','5등','4등','3등','2등','1등','4등 이상 묶음','5등 이상 게임 합계']
    rows=[]
    moredata=pair('reserve','extra',more)[:,:,:,:5]
    for scope,data in [('100가지 반복',c),('첫 고정 시드 2101',c[:1]),('추가 10가지 반복',moredata)]:
        for w in [50,100,150]:
            for code in focus:
                j=keys.index(code)
                if j>=data.shape[2]: continue
                v=data[:,-w:,j];prizes=v.sum((0,1));hits=v.any(2)
                rows.append([code,names[code],classes(code),scope,w,1256-w,1255,hits.sum(),hits.size,f'{hits.mean():.2%}',*prizes,v[:,:,1:].any(2).sum(),prizes.sum()])
    table(out/'핵심비교.csv',head,rows)
    summary=[];jackpots=[]
    for j,code in enumerate(keys):
        row=[code,classes(code),names[code]]
        for w in [50,100,150]:
            x=h[:,-w:,j].sum(1)
            row.extend([int(x.min()),np.median(x),int(x.max())])
            for k in range(2):
                d=x.astype(int)-h[:,-w:,k].sum(1)
                row.extend([int((d>0).sum()),int((d==0).sum()),int((d<0).sum())])
        row.extend([p[j] for p in panels])
        summary.append(row)
        for seed,r,rank in np.argwhere(c[:,:,j,3:]):
            jackpots.append([code,names[code],classes(code),1106+r,test[seed],2-rank,c[seed,r,j,rank+3]])
    bands=['번호','구분','방식']+[str(w)+'회 '+v for w in [50,100,150] for v in ['최소','중앙','최대','균형형 대비 우세','균형형 대비 동률','균형형 대비 열세','무작위 대비 우세','무작위 대비 동률','무작위 대비 열세']]+['1106~1155','1156~1205','1206~1255']

    table(out/'시드별우세.csv',bands,summary)
    table(out/'전체상위당첨.csv',['번호','방식','구분','회차','시드','등수','게임 수'],jackpots)
    first=[tuple(map(int,r[3:5])) for r in jackpots if r[5]==1]
    print('first entries and unique draw/seed, unique round',len(first),len(set(first)),len(set(p[0] for p in first)))
    print([k for k,v in Counter(first).items() if v>1])
    for code in focus:
        y=summary[keys.index(code)]
        print(code,y[-12:-3],y[-3:])
    for n in [50,100,150]:
        pct=h[:,-n:].mean((0,1))
        print(n,'top registered and all',keys[2+np.argmax(pct[2:38])],keys[2+np.argmax(pct[2:])],int(np.sum(pct[2:]>max(pct[:2]))))
    save(out/'핵심기록.json',dict(time=now(),first=len(first),distinct=len(set(first)),historical=len(set(p[0] for p in first)),files={f:digest(out/f) for f in ['핵심비교.csv','시드별우세.csv','전체상위당첨.csv']}))
if __name__=='__main__':main()
