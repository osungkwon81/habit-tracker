from labels import *
from rolling import ranges,loadup,exposure
from gate import gated,gname
from statistics import NormalDist
import csv
def table(name,rows):
    with open(name+'.csv','x',encoding='utf-8-sig',newline='') as out:csv.writer(out).writerows(rows)
def pulse(grade):
    return np.stack([(grade.sum(-1)>0),grade.sum(-1)/10,grade[...,1:].sum(-1)/10,(grade[...,1:].sum(-1)>0)],-1).astype(float)
def summary(g):
    n=g.shape[0]*g.shape[1]
    tot=g.sum((0,1),dtype=int);hits=int((g.sum(-1)>0).sum());higher=int((g[...,1:].sum(-1)>0).sum())
    return dict(trials=n,draws=g.shape[1],panels=g.shape[0],hits=hits,pct=hits*100/n,games=int(tot.sum()),grades=tot.tolist(),
        upper=int(tot[1:].sum()),uphits=higher,uppct=higher*100/n,top3=int(tot[2:].sum()),jackrounds=int((g[...,4].sum(0)>0).sum()))
def confidence(a,b):
    z=(pulse(a)-pulse(b)).mean(0)*100
    n=len(z);v=n-1
    def limits(m):
        s=NormalDist().inv_cdf(1-.025/m)
        t=s+(s**3+s)/(4*v)+(5*s**5+16*s**3+3*s)/(96*v*v)
        m=z.mean(0);w=t*z.std(0,ddof=1)/np.sqrt(n)
        return np.stack([m-w,m+w],-1)
    diff=z.mean(0);s=limits(1);corrected=limits(48)
    return {k:dict(delta=float(diff[i]),ci=s[i].tolist(),adjusted=corrected[i].tolist() if i in (0,2) else None)
        for i,k in enumerate(('hit','game','upper','uphits'))}
def cohort(pp,ids):
    subset=[];geodata=[];raw=[];c5=[];mid=[];upper=[];roll=[]
    for p in pp:
        z=scored(p)
        with np.load(f'results/area-{p:02d}.npz') as a:
            aa={k:a[k] for k in a.files}
        main=z['final'][:,ids]
        assert np.array_equal(counts(aa['grades']),main)
        subset.append(main);raw.append(z['raw']);c5.append(z['c5']);mid.append(z['mid'])
        geodata.append(aa)
        alt=loadup(p)
        upper.append(alt['grades'])
        if p>=13:
            lo=13 if p<=36 else 37 if p<=60 else 61
            with np.load(f'results/rolling-{lo}.npz') as shift:
                assert shift['panel'][p-lo]==p
                roll.append(shift['grades'][p-lo]);names=list(shift['names'])
    raw=np.stack(raw)
    tot=raw.sum((0,1),dtype=int)
    modelnames=list(map(code,ids))
    blocks=[np.stack(subset),np.stack(upper)]
    modelnames.extend(ucode(i) for i in range(64))
    if roll:
        modelnames.extend(str(s) for s in names);blocks.append(np.stack(roll))
        modelnames.extend(gname(i) for i in range(48));blocks.append(np.stack([gated(p)['grades'] for p in pp]))
    tests=np.concatenate(blocks,axis=2)
    details={}
    for j,tag in enumerate(modelnames):
        x=summary(tests[:,:,j]);x.update(vs_app=confidence(tests[:,:,j],tests[:,:,0]),vs_old=confidence(tests[:,:,j],tests[:,:,1]),vs_control=confidence(tests[:,:,j],tests[:,:,2]))
        if j<len(ids):
            area=np.concatenate([t['area'][:,j] for t in geodata])
            x.update(fair=(area.mean(0)/81450.60).tolist(),upper_max=int((area[:,1]==113500).sum()),
                span=float(np.concatenate([t['span'][:,j] for t in geodata]).mean()),outside=float(np.concatenate([t['outside'][:,j] for t in geodata]).mean()))
        elif j<len(ids)+64+(16 if roll else 0):
            x.update(fair=[None,113500/81450.60,2350/81450.60],upper_max=x['trials'])
        else:x.update(fair=[None,None,None])
        details[tag]=x
    if roll:
        meta=read('extra-lock.json')
        labels=[ucode(i) for i in meta['ids']]+[gname(meta['gate'])]
        spans=np.concatenate([np.load(f'results/extra-{p:02d}.npz')['areas'] for p in pp])
        for j,k in enumerate(labels):
            details[k].update(fair=(spans[:,j].mean(0)/81450.6).tolist(),upper_max=int((spans[:,j,1]==113500).sum()))
            if j<len(labels)-1:
                key='고정-'+('5' if j<2 else '4')+'등-'+'PV'[j%2]
                assert details[key]['grades']==details[k]['grades']
                details[key]['fair']=details[k]['fair']
    pool=dict(total=tot.tolist(),mean=float(raw.sum(-1).mean()),sd=float(raw.sum(-1).std(ddof=1)),upper=float(raw[...,1:].sum(-1).mean()),
        avg3=float(raw[...,2:].sum(-1).mean()),stage160=np.stack(c5).sum((0,1),dtype=int).tolist(),stage48=np.stack(mid).sum((0,1),dtype=int).tolist())
    return dict(models=details,pool=pool)
def main():
    ids=read('candidates.json')['ids']
    last=min(read(f'{x}-done.json')['last'] for x in ('areas','score','upper','rolling','gate'))
    assert last>=37
    splits={'탐색':range(1,7),'선별':range(7,13),'비교':range(13,37),'추가':range(37,last+1),'합산':range(13,last+1)}
    complete={}
    rows=[['구간','방식','추첨 회차 수','시드 수','전체 묶음','5등 이상 적중 묶음','묶음 비율%','5등 이상 게임','4등 이상 게임','4등 이상 묶음','5등','4등','3등','2등','1등','5등 이상 이론 범위%','4등 이상 이론 범위%','3등 이상 이론 범위%','현행 대비 적중률 차이%p','95% 하한','95% 상한','4등 이상 게임 비율 차이%p','95% 하한','95% 상한']]
    for t,pp in splits.items():
        z=cohort(pp,ids);complete[t]=z
        for label,x in z['models'].items():
            a=x['vs_app']['hit'];b=x['vs_app']['upper']
            rows.append([t,label,x['draws'],x['panels'],x['trials'],x['hits'],x['pct'],x['games'],x['upper'],x['uphits'],*x['grades'],*x['fair'],a['delta'],*a['ci'],b['delta'],*b['ci']])
    save('summary.json',dict(last=last,cases=complete))
    table('직행-비교',rows)
    for tag in ['비교','추가','합산']:
        z=complete[tag]['models'];base=z['현행'];old=z['기존7+3']
        print(tag,base['trials'],'raw',complete[tag]['pool'])
        wins=[(k,v) for k,v in z.items() if v['hits']>base['hits'] and v['upper']>base['upper'] and v['games']>base['games']]
        print('ahead of current',len(wins))
        for k in map(code,ids):
            y=z[k]
            print(k,round(y['pct'],3),y['hits'],y['grades'],y['upper'])
if __name__=='__main__':main()
