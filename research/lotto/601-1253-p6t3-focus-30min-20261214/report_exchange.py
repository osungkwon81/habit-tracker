from exchange import *
def run():
    stamp=json.loads((HERE/'exchange-lock.json').read_text())
    for k,v in stamp['files'].items():assert digest(HERE/k)==v
    assert digest(WORK/'exchange.cpp')==stamp['src']
    titles=['G3 + '+labels[j] for j in key]
    names=[t+' / '+('앞 5장 고정' if pin else '전체')+f' / {step}회' for t in titles[:3] for pin in (0,5) for step in (1,2,3,10)]+['G3 + Q / 전체 / 1회']
    table=[['구간','설정','묶음수','원본평균','원본표준편차','당첨묶음','당첨률%','5등','4등','3등','2등','1등','공정추첨 적중범위%','M021 보존게임','평균 교체수','교체 전만 당첨','교체 후만 당첨','공정추첨 상승%p','게임당 적중률%','사용번호수','게임당 일치수']]
    intervals=[['설정','비교','차이 %p','95하한','95상한','100개보정 하한','100개보정 상한']]
    for section,tags in GROUPS.items():
        x=load_group(tags,True,key)
        z=defaultdict(list)
        for tag in tags:
            with np.load(HERE/(tag+'-exchange.npz')) as d:
                for k in d.files:z[k].append(d[k])
        d={k:np.concatenate(v) for k,v in z.items()}
        assert np.array_equal(x['refrounds'],d['rounds'])
        match,size=stats(d['games'],d['grades'],d['fair'],d['rounds'])
        hit=(d['grades']>0).any(-1)
        raw=x['rawall'][:,2]
        for j,name in enumerate(names):
            h=hit[:,j];before=x['hit'][:,j//8];delta=d['fair'][:,j]-x['fair'][:,j//8];g=d['grades'][:,j]
            assert (delta>=0).all()
            table.append([section,name,len(h),raw.mean(),raw.std(ddof=1),int(h.sum()),h.mean()*100,*[int((g==v).sum()) for v in [5,4,3,2,1]],d['fair'][:,j].mean()*100/D,d['kept'][:,j].mean(),d['count'][:,j].mean(),int((before&~h).sum()),int((h&~before).sum()),delta.mean()*100/D,(g>0).mean()*100,size[:,j].mean(),match[:,j].mean()])
        if section=='기본 24시드':
            sig={name:hashlib.sha256(np.sort(d['games'][:,j]).tobytes()).hexdigest() for j,name in enumerate(names)}
            with (HERE/'교체-distinct.json').open('x') as f:json.dump(sig,f,ensure_ascii=False)
            model=np.concatenate([hit,x['refhit'][:,0,None],x['hit']],axis=1).reshape(-1,253,30).mean(0)*100
            rng=np.random.default_rng(202612146)
            b=np.empty((360000,30),'f4')
            for v in range(0,len(b),1000):
                ii=rng.integers(0,253,(1000,253))+np.arange(1000)[:,None]*253
                w=np.bincount(ii.ravel(),minlength=253000).reshape(1000,253)
                b[v:v+1000]=w@model/253
            for j,name in enumerate(names):
                for k in sorted(set([25,26,29,26+j//8])):
                    lo,hi,adjlo,adjhi=np.quantile(b[:,j]-b[:,k],[.025,.975,.00025,.99975])
                    intervals.append([name,'현행' if k==25 else titles[k-26],*(np.round([(model[:,j]-model[:,k]).mean(),lo,hi,adjlo,adjhi],6))])
            print('full',len(sig),'distinct',len(set(sig.values())),flush=True)
    rows_csv('교체비교',table);rows_csv('교체구간추정',intervals)
if __name__=='__main__':run()
