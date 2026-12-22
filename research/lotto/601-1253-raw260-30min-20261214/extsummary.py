from extcalc import *
from audit_run import check_set,brute
from report import saveCsv
from collections import OrderedDict
def gather(tags,extra):
    data=[];raw=[];stage=[]
    var=None
    for tag in tags:
        p,lo,hi,_=EXT[tag]
        base=HERE/('early-ref.npz' if tag=='early' else f'ref{p}.npz')
        with np.load(base) as d,np.load(HERE/(tag+'-pools.npz')) as q:
            r=d['rounds']
            assert np.array_equal(r,q['rounds'])
            assert np.array_equal(q['raw'][:,0].sum(-1),d['raw'])
            raw.append(q['raw']);stage.append(q['stage'])
            if 'var' in q.files:var=q['var']
            labels=['현행 균형형','기존 B032 + M021','기존 B032 + Z1','앱 균등 자동']
            partial=OrderedDict()
            for j,title in enumerate(labels):
                partial[title]=(d['grades'][:,j],d['fair'][:,j],d['games'][:,j],d['stage'][:,int(j>0)],0)
            for suffix in (['-results','-extra'] if extra else ['-results']):
                with np.load(HERE/(tag+suffix+'.npz')) as result:
                    cases=result['cases']
                    assert np.array_equal(result['rounds'],r)
                    mat,g,f=result['games'],result['grades'],result['fair']
                    poolStage=q['stage'].sum(-1)
                    for v,k in enumerate(cases.tolist()):
                        for m in range(3 if k%4>=2 else 2):
                            title=namex(k,m);assert title not in partial
                            partial[title]=(g[:,v,m],f[:,v,m],mat[:,v,m],poolStage[:,k],k//4)
            current={}
            current['labels']=list(partial)
            current['rawkey']=[v[4] for v in partial.values()]
            for j,key in enumerate(['g','f','game','s']):
                current[key]=np.stack([v[j] for v in partial.values()],axis=1)
            current['r']=r
            assert np.all(current['f']>0)
            data.append(current)
    for v in data:assert v['labels']==data[0]['labels']
    x={k:np.concatenate([v[k] for v in data]) for k in ['g','f','game','s','r']}
    x.update(labels=data[0]['labels'],rawkey=data[0]['rawkey'],rawgrade=np.concatenate(raw),stagegrade=np.concatenate(stage),var=var)
    g=x['g'];x['hit']=(g>0).any(-1);x['size']=np.bitwise_count(np.bitwise_or.reduce(x['game'],axis=-1))
    x['match']=np.bitwise_count(x['game']&WIN[x['r']-1,None,None]).mean(-1)
    x['raw']=x['rawgrade'].sum(-1)
    return x
def describe(x,label,mask,main,best):
    out=[]
    for j,title in enumerate(x['labels']):
        if j<4:role='대조'
        elif title==namex(27,2):role='설계 우선'
        elif title in best:role='구간 선발'
        elif title in main:role='사전 지정'
        else:role='추가 탐색'
        g=x['g'][mask,j];h=x['hit'][mask,j]
        raw=x['raw'][mask,x['rawkey'][j]];s=x['s'][mask,j];area=x['f'][mask,j]/D
        out.append([label,title,role,len(g),'' if j==3 else round(raw.mean(),5),'' if j==3 else round(s.mean(),5),
                    int(h.sum()),round(h.mean()*100,6),*[(g==i).sum() for i in [5,4,3,2,1]],
                    round((g>0).mean()*100,6),round(area.mean()*100,6),round(x['size'][mask,j].mean(),5),
                    round(x['match'][mask,j].mean(),5),round((h.mean()-x['hit'][mask,0].mean())*100,6)])
    return out
def intervals(x,stem):
    params=[]
    # Pair at the draw level first, preserving all fixed-seed dependence.
    for j in range(1,8):params.append((f'P{j}','현행 균형형','원본 개수',x['raw'][:,j].astype(float)-x['raw'][:,0]))
    for j,title in enumerate(x['labels']):
        for k in (range(3) if j>=4 else [0]):
            if j==k:continue
            d=(x['hit'][:,j].astype(float)-x['hit'][:,k])*100
            params.append((title,x['labels'][k],'최종 %p',d))
    arr=np.stack([v[3].reshape(-1,253).mean(0) for v in params],axis=1)
    rng=np.random.default_rng(2026121402)
    estimates=np.empty((250000,arr.shape[1]),dtype='f4')
    base=np.arange(1000)[:,None]*253
    for j in range(0,len(estimates),1000):
        idx=rng.integers(0,253,(1000,253))
        w=np.bincount((base+idx).ravel(),minlength=253000).reshape(1000,253)
        estimates[j:j+1000]=w@arr/253
    probs=[.025,.975,.025/248,1-.025/248]
    conf=np.quantile(estimates,probs,axis=0).T
    sensitivity=[]
    for j in range(50):
        idx=((rng.integers(0,253,(1000,32,1))+np.arange(8))%253).reshape(1000,-1)[:,:253]
        w=np.bincount((base+idx).ravel(),minlength=253000).reshape(1000,253)
        sensitivity.append(w@arr/253)
    alt=np.quantile(np.concatenate(sensitivity),[.025,.975],axis=0).T
    rows=[['방법','기준','단위','평균차','95하한','95상한','248보정하한','248보정상한','8회블록하한','8회블록상한']]
    for i,(title,b,kind,d) in enumerate(params):
        rows.append([title,b,kind,*np.round([d.mean(),*conf[i],*alt[i]],6)])
    saveCsv(stem+'구간추정',rows)
    return rows
def audit(x,stem):
    g=x['game']
    n=check_set(g,x['g'],x['r'])
    assert x['var'] is not None
    assert (x['f']>0).all()
    samples=[];fair=[]
    for j,t in enumerate(x['labels']):
        if j<4:continue
        if t.startswith(('P4','P5','P6','P7')) and t.endswith('+ Q'):
            assert (x['f'][:,j]==AREAK).all() and (x['size'][:,j]==45).all()
            assert all((np.bitwise_count(g[:,j,i]&g[:,j,k])<=1).all() for i in range(10) for k in range(i))
        for m in [0,1]:
            pos=(413*j+23+1961*m)%len(g)
            samples.append(g[pos,j]);fair.append(x['f'][pos,j])
    brute(samples,fair)
    return [n,len(fair)]
def raw_table(x,where):
    out=[]
    r=x['raw']
    draw_count=len(np.unique(x['r']))
    for j in range(8):
        val=r[:,j]
        by=val.reshape(-1,draw_count).mean(0)
        out.append([where,'P'+str(j),*np.round([val.mean(),val.std(ddof=1),by.std(ddof=1),
                    *np.quantile(by,[.1,.5,.9]),(val>=400).mean()*100,
                    np.sqrt(x['var'][:,j].mean()),*x['rawgrade'][:,j].mean(0)],6)])
    return out
def write_summary(extra):
    stem='확장전체' if extra else '확장주요'
    t=time.monotonic()
    locked=json.loads((HERE/'extended-lock.json').read_text())
    targets=[namex(k,m) for m,k in enumerate(locked['best'])]
    presets=[namex(k,m) for k in locked['compare'] for m in range(3)]
    x=gather([f'x{p}' for p in P],extra)
    previous=gather(['early'],extra)
    assert x['labels']==previous['labels']
    assert len(x['labels'])==(84 if extra else 4+sum(2+int(k%4>=2) for k in locked['compare']))
    table=[['구간','방법','단계','10게임 묶음 수','원본 평균','260개 평균','당첨 묶음','당첨률%','5등','4등','3등','2등','1등','게임당 당첨률%','공정추첨 적중범위%','사용 번호 수','게임당 일치 수','현행 차이%p']]
    periods=[('전체',slice(None)),('시드2',slice(253)),('시드2~5',slice(1012)),
             ('시드74~93',slice(1012,None)),('1001~1126',x['r']<=1126),('1127~1253',x['r']>=1127)]
    for label,ix in periods:table+=describe(x,label,ix,presets,targets)
    table+=describe(previous,'321~600',slice(None),presets,targets)
    saveCsv(stem+'성적',table)
    raw=[['구간','원본','평균','전체 표준편차','회차별시드평균 표준편차','하위10%','중앙값','상위10%','400개이상 비율%','공정추첨 표준편차','5등평균','4등평균','3등평균','2등평균','1등평균']]
    raw+=raw_table(x,'1001~1253')+raw_table(previous,'321~600')
    saveCsv(stem+'원본',raw)
    per=[['총합','방법','구간','5등','4등','3등','2등','1등']]
    for j,title in enumerate(x['labels']):
        if j==3:continue
        if j>=4:
            k=int(title[1])*4+int(title[3])
            per.append([len(x['r']),title,'원본',*x['rawgrade'][:,k//4].sum(0)])
            per.append([len(x['r']),title,'후보',*x['stagegrade'][:,k].sum(0)])
        per.append([len(x['r']),title,'최종',*num(x['g'][:,j]).sum(0)])
    saveCsv(stem+'단계',per)
    if not extra:
        checks=[audit(x,stem),audit(previous,stem)]
    else:
        # Validate the 19 remaining experimental settings separately.
        check=[]
        for z in [x,previous]:
            ix=np.array([j for j,t in enumerate(z['labels']) if j<4 or t not in presets])
            view={k:z[k][:,ix] for k in ['g','game','f','size']}
            view.update(labels=[z['labels'][i] for i in ix],var=z['var'],r=z['r'])
            check.append(audit(view,stem))
        checks=check
    ci=intervals(x,stem)
    auditinfo={'primary':targets,'checked':[{'graded':n,'exhaustive':m} for n,m in checks],'actualRoles':len(x['labels'])-4}
    with (HERE/(stem+'검산.json')).open('x') as f:json.dump(auditinfo,f,indent=1,ensure_ascii=False)
    listed=[v for v in table if v[0]=='전체']
    selected=[v for v in listed if v[2] in ['대조','설계 우선','구간 선발']]
    selected.append(max(listed[4:],key=lambda z:z[7]))
    for v in selected:print(v[1],*v[4:13],v[14])
    for v in raw[1:9]:print(v[1],v[2],v[3],v[9])
    print('Done',stem,'elapsed',round(time.monotonic()-t,1),time.strftime('%H:%M:%S'),flush=True)
if __name__=='__main__':write_summary(sys.argv[2]=='all')
