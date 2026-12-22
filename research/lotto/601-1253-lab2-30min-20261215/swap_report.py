from report import *
from collections import defaultdict
wanted=obj('swap-lock.json')
order=obj('special-lock.json')['ids']
q=wanted['ids'];second=[order.index(i) for i in q]
def summary(panels):
    rows=[]
    for p in panels:
        z=readscore(p)['last'][:,q] if p<=48 else np.load(f'results/extra-{p}.npz')['last'][:,second]
        with np.load(f'results/swap-{p:02d}.npz') as t:
            rows.append((z,metric(t['grade']),t['before'],t['after'],t['slot']))
    old,new,before,after,slot=[np.stack(v) for v in zip(*rows)]
    out={}
    for j,label in enumerate(wanted['labels']):
        stats=[]
        for x,z in ((old,before),(new,after)):
            y=x[:,:,j,:]
            stats.append(dict(games=int(y.sum()),n=y[:,:,0].size,hits=int((y.sum(-1)>0).sum()),pct=(y.sum(-1)>0).mean()*100,
                              grade=y.sum((0,1)).tolist(),fair=z[:,:,j].mean()/81450.6))
        k=(old[:,:,j].sum(-1)>0).astype(float);h=(new[:,:,j].sum(-1)>0).astype(float)
        out[label]=dict(base=stats[0],new=stats[1],delta=interval(h,k),changes=int((slot[:,:,j]>=0).sum()),
                        fair_delta=(after[:,:,j]-before[:,:,j]).mean()/81450.6,panels=panels)
    return out
blocks={}
header=['구간','시작점','교체','묶음 수','적중 묶음','적중률%','5등 이상 게임','5등','4등','3등','2등','1등','공정 추첨 적중 확률%']
rows=[header]
for group,lo,hi in [('비교+반복',9,49),('과거 추가',49,65),('새 시드',65,81)]:
    complete=[p for p in range(lo,hi) if Path(f'results/swap-{p:02d}.npz').is_file()]
    if not complete:continue
    blocks[group]=summary(complete)
    for label,info in blocks[group].items():
        for k,name in [('base','전'),('new','후')]:
            r=info[k]
            rows.append([group,label,name,r['n'],r['hits'],r['pct'],r['games'],*r['grade'],r['fair']])
        print(group,label,len(complete),round(info['fair_delta'],4),round(info['delta']['diff'],3))
save('swap-summary.json',blocks)
table('한장교체',rows)
