from runext import *
from math import comb
def diagnose():
    # The matching count k is computed only on frozen outputs after scoring.
    base=np.concatenate([np.load(HERE/f'ref{p}.npz')['raw'] for p in P]).reshape(-1,253)
    ref=np.concatenate([np.load(HERE/f'ref{p}.npz')['grades'] for p in P]).reshape(-1,253,4,10)
    hit=(ref>0).any(-1)
    k=[];weights=[]
    for r in range(1001,1254):
        row=np.fromfile(WORK/f'2-{r}.bin',POOL)[0]
        focus=int(row['focus'])
        assert all(focus==int(np.fromfile(WORK/f'{i}-{r}.bin',POOL)[0]['focus']) for i in (74,93))
        k.append((focus&int(WIN[r-1])).bit_count())
        weights.append(np.bincount(np.bitwise_count(row['features']['mask']&np.uint64(focus)),minlength=7))
    k=np.asarray(k)
    by=[['핵심군 일치 수','추첨 회차','균등 추첨 기대 회차','원본 평균','전체 원본 적중 중 기여율%','현행 당첨률%','M021 당첨률%','Z1 당첨률%','앱 자동 당첨률%']]
    for j in range(7):
        n=int((k==j).sum())
        expected=comb(15,j)*comb(30,6-j)/8145060*253
        a=base[:,k==j];b=hit[:,k==j]
        by.append([j,n,round(expected,4),round(a.mean(),4) if n else '',round(100*a.sum()/base.sum(),4),*([round(x,4) for x in 100*b.mean((0,1))] if n else ['']*4)])
    with (HERE/'핵심번호별진단.csv').open('x',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(by)
    avg=base.mean(0)
    assert len(avg)==253
    summary={'ticket_mix':np.mean(weights,axis=0).tolist(),'above4':int((k>=4).sum()),
             'pct':(100*base[:,k>=4].sum()/base.sum()),'below200':int((avg<200).sum()),
             'belowMedianFair':int((avg<286).sum()),'hitBelow':(hit[:,k<4].mean((0,1))*100).tolist(),
             'hitAbove':(hit[:,k>=4].mean((0,1))*100).tolist(),'mean_below':base[:,k<4].mean(),'mean_above':base[:,k>=4].mean()}
    with (HERE/'focus.json').open('x') as f:json.dump(summary,f,indent=2)
    print(json.dumps(summary))
if __name__=='__main__':diagnose()
