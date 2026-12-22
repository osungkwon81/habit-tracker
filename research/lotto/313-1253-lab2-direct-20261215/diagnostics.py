from stats import *
from math import comb
def p_hit(total):
    return 1-np.prod(1-total[...,None].astype(float)/(12000-np.arange(10)),axis=-1)
def estimate(x):
    y=x.mean(axis=0)
    assert y.ndim==1
    d=y.mean();w=1.970*y.std(ddof=1)/np.sqrt(len(y))
    return [float(t) for t in [d,d-w,d+w]]
def main():
    info=read('summary.json');last=info['last']
    parts={'탐색':range(1,7),'선별':range(7,13),'비교':range(13,37),'추가':range(37,last+1),'합산':range(13,last+1)}
    out=[['구간','구분','신호','설명','묶음별 당첨작 포착률 평균%','전체 당첨작 중 포착률%','12000개 게임당 당첨률%','상위 1200개 게임당 당첨률%','차이%p','95% 하한','95% 상한','당첨작 적은 하위 25% 내 포착률%','상위 25% 내 포착률%']]
    baseline={};secondary={};stage=[['구간','단계','크기','5등 이상 평균','4등 이상 평균','3등 이상 평균','5등','4등','3등','2등','1등']]
    for name,pp in parts.items():
        arrays=[scored(p) for p in pp]
        raw=np.stack([a['raw'] for a in arrays]).astype('i8')
        slots=[('원본',12000,raw),('현행 1차',160,np.stack([a['c5'] for a in arrays])),('현행 2차',48,np.stack([a['mid'] for a in arrays]))]
        ids=read('candidates.json')['ids']
        final=np.stack([a['final'][:,ids] for a in arrays])
        for i,k in enumerate(ids): slots.append((code(k),10,final[:,:,i]))
        for k,size,g in slots:
            stage.append([name,k,size,*[g[...,j:].sum(-1).mean() for j in range(3)],*g.sum((0,1),dtype=int)])
        share=np.stack([loadup(p)['share'] for p in pp])
        ref={}
        for k,t in enumerate(['5등 이상','4등 이상']):
            total=raw[...,k:].sum(-1)
            estimated=p_hit(total)
            ref[t]=dict(rate=float(total.mean()/120),batch=float(estimated.mean()*100),hits=float(estimated.sum()),games=float(total.sum()/1200))
            use=share[:,:,k]
            got=use*total[...,None]
            assert np.max(abs(np.rint(got)-got))<1e-7
            lo,hi=np.quantile(total,[.25,.75])
            for j in range(32):
                y=np.rint(got[...,j])
                out.append([name,t,j,signals[j],100*use[...,j].mean(),100*y.sum()/total.sum(),total.mean()/120,y.mean()/12,
                    *estimate(y/12-total/120),100*use[...,j][total<=lo].mean(),100*use[...,j][total>=hi].mean()])
        baseline[name]=ref
        if name=='합산':
            for i,k in enumerate(ids):
                cnt=final[:,:,i].astype(int)
                secondary[code(k)]={'승무패':[]}
                for name2,agg in [('5등 이상',(cnt.sum(-1)>0)),('4등 이상',(cnt[...,1:].sum(-1)>0))]:
                    base=raw[...,0 if name2=='5등 이상' else 1:].sum(-1)
                    secondary[code(k)][name2]=estimate((agg-p_hit(base))*100)
                hit=((cnt.sum(-1)>0).astype(int)-(final[:,:,0].sum(-1)>0)).sum(0)
                secondary[code(k)]['승무패']=[int(np.sum(np.sign(hit)==x)) for x in (1,0,-1)]
    table('점수-실효성',out);table('단계별-당첨',stage)
    cases=comb(45,6)
    win=[comb(6,3)*comb(39,3),comb(6,4)*comb(39,2),6*38,6,1]
    save('diagnostics.json',dict(same_pool=baseline,vs_pool=secondary,fair_per_game=win,fair_raw_mean=sum(win)*12000/cases,expected=[n*10*len(parts['합산'])*253/cases for n in win]))
    print('무복원 기대',baseline['합산'])
    print('기대', [round(n*10*len(parts['합산'])*253/cases,4) for n in win])
    for row in out[1:]:
        if row[0]=='합산' and row[2] in (17,24):print(*row[:3],*(round(q,4) for q in row[4:]))
if __name__=='__main__':main()
