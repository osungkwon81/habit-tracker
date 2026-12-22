from guard_run import *
from collections import defaultdict
from math import sqrt
import os
PRIMARY=[f'x{n}' for n in P]
GROUPS={'기본 24시드':PRIMARY,'추가 8시드':EXTRA,'이전 321~600':['early']}
records=['현행 균형형','기존 B032 + M021','기존 B032 + Z1','앱 균등 자동']
def lock_data():
    selected=[]
    for filename in ['lock.json','guard-lock.json']:
        d=json.loads((HERE/filename).read_text())
        for k,h in d['sources'].items():assert digest(HERE/k)==h
        selected.append(d)
    return selected
def reference(tag):
    if tag in EXTRA:return np.load(HERE/f'ref{EXT[tag][0]}.npz')
    return ref(tag)
def load_group(tags,guard,topics=None):
    output=defaultdict(list)
    for tag in tags:
        file=HERE/(tag+('-guard.npz' if guard else '.npz'))
        with np.load(file) as data,reference(tag) as old:
            n=len(old['rounds']);assert np.array_equal(data['rounds'],old['rounds'])
            for k in ('rounds','raw','stage','games','grades','fair'):
                output['ref'+k].append(old[k])
            for k in ('var','raw','grades','fair','games','kept' if guard else 'sub'):
                a=data[k]
                if k in ('grades','fair','games','kept'):
                    a=a.reshape((n,-1,10) if k in ('games','grades') else (n,-1))
                    if topics is not None:a=a[:,topics]
                output[k].append(a)
            if guard:
                with np.load(HERE/(tag+'.npz')) as d:
                    output['sub'].append(d['sub'][:,0,0])
                    output['base'].append(d['raw'][:,0])
                    output['basevar'].append(d['var'][:,0])
    x={k:np.concatenate(v) for k,v in output.items()}
    x['rawall']=x['raw'].sum(-1)
    x['hit']=(x['grades']>0).any(-1)
    x['refhit']=(x['refgrades']>0).any(-1)
    return x
def stats(games,grades,area,r):
    assert (np.bitwise_count(games)==6).all()
    assert ((np.diff(np.sort(games),axis=-1)>0)).all()
    # Grade against the individual ball numbers independently of the mask scorer.
    numbers=DRAWS[r-1,1:].astype('u8')
    shape=(len(games),)+(1,)*(games.ndim-1)
    matches=np.zeros_like(games,'u1')
    for k in range(6):matches+=((games>>(numbers[:,k]-1).reshape(shape))&1).astype('u1')
    bonus=((games>>(numbers[:,6]-1).reshape(shape))&1)>0
    expected=np.select([matches==6,(matches==5)&bonus,matches==5,matches==4,matches==3],[1,2,3,4,5],0)
    assert np.array_equal(expected,grades)
    return matches.mean(-1),np.bitwise_count(np.bitwise_or.reduce(games,axis=-1))
def metrics(x,guard,mask,section,locked):
    data=[]
    n=len(x['refrounds'][mask])
    def summarize(name,status,raw,sub,var,g,f,size,mean,kept=''):
        h=(g>0).any(-1)
        data.append([section,name,status,n,round(raw.mean(),5) if raw is not None else '',round(raw.std(ddof=1),5) if raw is not None else '',
            round(sub.mean(),5) if sub is not None else '',int(h.sum()),round(100*h.mean(),6),
            *[(g==j).sum().item() for j in [5,4,3,2,1]],round((g>0).mean()*100,5),
            round(f.mean()*100/D,6),round(size.mean(),5),round(mean.mean(),5),round(sqrt(var.mean()),5) if var is not None else '',kept])
    for j,name in enumerate(records):
        summarize(name,'기준',x['refraw'][mask] if j<3 else None,x['refstage'][mask,int(j>0)] if j<3 else None,None,
                  x['refgrades'][mask,j],x['reffair'][mask,j],x['refsize'][mask,j],x['refmatch'][mask,j])
    for j in range(x['grades'].shape[1]):
        kept=''
        if guard:
            role='선발' if j==locked[1]['winner'] else '중점' if j==25 else '기준' if j in (5,11) else '탐색'
            a=2;name='G3 + '+labels[j];sub=x['sub'][mask].sum(-1)
            kept=round(x['kept'][mask,j].mean(),5)
        else:
            a,b,m=cs[j]
            name=title(cs[j])
            role='선발' if name in locked[0]['labels'] else '기준' if j in (0,3) else '중점' if cs[j] in [(3,0,0),(3,0,3)] else '탐색'
            sub=x['sub'][mask,a,b].sum(-1)
        summarize(name,role,x['rawall'][mask,a],sub,x['var'][mask,a],x['grades'][mask,j],x['fair'][mask,j],
                  x['size'][mask,j],x['match'][mask,j],kept)
    return data
def raw_summary(x,guard,section):
    vals=x['rawall']
    sd=x['var']
    ids=['A'+str(i) for i in range(6)]
    if guard:
        vals=np.column_stack((x['base'].sum(-1),vals))
        sd=np.column_stack((x['basevar'],sd))
        ids=['P6','G1','G2','G3']
    out=[]
    n=len(np.unique(x['refrounds']))
    for j,key in enumerate(['현행',*ids]):
        u=(x['refraw'] if not j else vals[:,j-1]).astype(float)
        v=u.reshape(-1,n).mean(0)
        out.append([section,key,round(u.mean(),6),round(u.std(ddof=1),6),round(v.std(ddof=1),6),*np.round(np.quantile(u,[.01,.10,.50,.90,.99]),3),
                u.min(),u.max(),round(np.sqrt(sd[:,j-1].mean()),6) if j else '',round(100*(u<270).mean(),6)])
    return out
def bootstrap(x,guard,which):
    # Compute paired differences from the same draw and resample entire draws.
    m=x['hit'].shape[1]
    lines=[];labels_view=['G3 + '+q for q in labels] if guard else list(map(title,cs))
    model=np.concatenate([x['hit'],x['refhit'][:,0:1]],axis=1).reshape(-1,253,m+1).mean(0)*100
    base=np.stack([model[:,m],model[:,5 if guard else 0],model[:,11 if guard else 3]],axis=1)
    # Only the same fixed contrasts are shown on the fresh seed sensitivity run.
    factor=120 if guard else 762
    if guard:
        raw=x['rawall'].astype(float)-x['base'].sum(-1)[:,None].astype(float)
    else:
        raw=x['rawall'].astype(float)-x['rawall'][:,0,None].astype(float)
    r=raw.reshape(-1,253,raw.shape[-1]).mean(0)
    picks=which
    a=np.concatenate((model[:,picks],base,r),axis=1);off=len(picks)
    rng=np.random.default_rng(202612145)
    reps=300000 if guard else 600000
    boot=np.empty((reps,a.shape[1]),'f4')
    for v in range(0,reps,1000):
        random=rng.integers(0,253,(1000,253))
        weight=np.bincount((random+np.arange(1000)[:,None]*253).ravel(),minlength=253000).reshape(1000,253)
        boot[v:v+1000]=weight@a/253
    namebase=['현행','P6T3 + M021','P6T3 + Q']
    def entry(name,basis,unit,difference,values):
        interval=np.quantile(values,[.025,.975,.025/factor,1-.025/factor])
        lines.append([name,basis,unit,*np.round([difference.mean(),*interval],6)])
    for t,j in enumerate(picks):
        for k in range(3):
            entry(labels_view[j],namebase[k],'적중률 %p',a[:,t]-a[:,off+k],boot[:,t]-boot[:,off+k])
    for j in range(r.shape[1]):entry(('G'+str(j+1) if guard else 'A'+str(j)),'P6','원본 평균 개수',r[:,j],boot[:,off+3+j])
    return lines
def process(guard):
    frozen=lock_data()
    stem='보존' if guard else '기본'
    table=[['구간','설정','유형','묶음수','원본평균','원본표준편차','후보평균','당첨묶음','당첨률%','5등','4등','3등','2등','1등','게임당 적중률%','공정추첨 적중범위%','사용번호 수','게임당 일치 수','공정추첨 원본 표준편차','M021 보존게임']]
    raw=[['구간','원본','평균','묶음 표준편차','회차별시드평균 표준편차','하위1%','하위10%','중앙값','상위10%','상위1%','최소','최대','공정추첨 표준편차','270개 미만 비율%']]
    stages=[['구간','설정','단계','5등','4등','3등','2등','1등']]
    rare=[['구간','방법','시드','회차','등수','순서']]
    audit=[];lead=[];focus=[]
    for section,tags in GROUPS.items():
        x=load_group(tags,guard);rr=x['refrounds']
        x['match'],x['size']=stats(x['games'],x['grades'],x['fair'],rr)
        x['refmatch'],x['refsize']=stats(x['refgames'],x['refgrades'],x['reffair'],rr)
        n=len(rr)
        scores=metrics(x,guard,slice(None),section,frozen)
        raw+=raw_summary(x,guard,section)
        table+=scores
        cols=x['games'].shape[1]
        # Count distinct setting outputs, ignoring within-draw ticket order.
        if section=='기본 24시드':
            signatures=[hashlib.sha256(np.sort(x['games'][:,j]).tobytes()).hexdigest() for j in range(cols)]
            eligible=[j for j in range(cols) if scores[j+4][5]<scores[4][5] and scores[j+4][18]<scores[4][18]] if not guard else list(range(cols))
            top=sorted(eligible,key=lambda j:(-scores[j+4][7],-scores[j+4][15],j))[:3]
            focus=list(dict.fromkeys([j for j in range(cols) if scores[4+j][2]!='탐색']+top))
            lead=[scores[4+j][1] for j in top]
            print('top',lead,'unique',len(set(signatures)),flush=True)
            with (HERE/(stem+'-distinct.json')).open('x') as f:json.dump(dict(zip([r[1] for r in scores[4:]],signatures)),f,ensure_ascii=False)
            for name,mask in [('시드2',slice(253)),('1001~1126',rr<=1126),('1127~1253',rr>=1127)]:
                table+=metrics(x,guard,mask,name,frozen)
            checks=bootstrap(x,guard,focus)
            rows_csv(stem+'구간추정',[['대상','비교','지표','차이','95하한','95상한','보정하한','보정상한'],*checks])
        if section=='추가 8시드':
            table+=metrics(x,guard,slice(253),'시드94',frozen)
        for j,score in enumerate(scores[4:]):
            if guard:
                rawtotal=x['raw'][:,2];st=x['sub']
            else:
                a,b,m=cs[j];rawtotal=x['raw'][:,a];st=x['sub'][:,a,b]
            for step,value in [('원본',rawtotal.sum(0)),('후보',st.sum(0)),('최종',num(x['grades'][:,j]).sum(0))]:
                stages.append([section,score[1],step,*value])
        rows,ids,tickets=np.where((x['grades']==1)|(x['grades']==2))
        panels=[panel for tag in tags for panel in range(EXT[tag][0],EXT[tag][0]+4)]
        for i,j,k in zip(rows,ids,tickets):
            rare.append([section,scores[4+j][1],panels[i//(n//len(panels))],rr[i],x['grades'][i,j,k],k+1])
        for v in scores[:4]+[scores[4+i] for i in focus]:
            print(section,v[1],v[4],v[5],v[7],v[8],v[9:14],v[15],flush=True)
        audit.append([section,int(x['grades'].size),int(n)])
        del x
    rows_csv(stem+'비교',table);rows_csv(stem+'원본',raw);rows_csv(stem+'단계별당첨',stages);rows_csv(stem+'상위등수',rare)
    print('checked',audit,time.strftime('%H:%M:%S'),flush=True)
if __name__=='__main__':process(sys.argv[2]=='guard')
