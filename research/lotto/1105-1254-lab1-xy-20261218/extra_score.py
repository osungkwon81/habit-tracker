from extra_pick import *
def evalraw(plan,i,pre):
    prev=summary(i)['raw'];seq=groups[i]
    rows=[];d={};counts=[]
    for t in ['10','W','X','Y',*plan['tags']]:
        arr=[]
        for j,k in enumerate(seq):
            if t=='10':g=np.loadtxt(cov/('extra' if i else '')/f'fixed/{k}.tsv',dtype='u8')[:,-4:].sum(-1)
            else:
                f=Path('runs')/('ref' if t in 'WX' else t)/f'{k}.raw'
                assert sha(f)==read(f.with_suffix('.json'))['scores']
                g=np.fromfile(f,'i4').reshape(150,-1,5)[:,int(t=='X')].sum(-1)
            arr.append(g)
        a=np.stack(arr)
        if t in prev:
            sigma=prev[t]['theory'];core=prev[t]['reserve']
            assert abs(a.mean()-prev[t]['mean'])<1e-10 and abs(a.std()-prev[t]['sd'])<1e-10
        else:
            y=load(t,i)['basis'];sigma=np.sqrt(y['second'].mean()/N-mu**2);core=y['keep'].mean()
            if not i:assert abs(sigma-plan['sd'][t])<1e-10
        obj=dict(mean=a.mean(),sd=a.std(),sdDraw=a.mean(0).std(ddof=1),theory=sigma,median=np.median(a),q05=np.percentile(a,5),q95=np.percentile(a,95),low=a.min(),high=a.max(),above400=100*(a>=400).mean(),core=core,mean50=a[:,100:].mean(),mean100=a[:,50:].mean())
        d[t]=obj;rows.append([t,*obj.values()])
        for p in range(150):counts.append([t,p+1105,a[:,p].mean(),a[:,p].std(),a[:,p].min(),a[:,p].max()])
    extended(pre+'원본비교',['원본 평균 표준편차 회차평균간표준편차 이론표준편차 중앙값 하위5% 상위5% 최소 최대 400개이상% 선확보평균 최근50평균 최근100평균'.split()]+rows)
    extended(pre+'원본회차',['원본 회차 평균 표준편차 최소 최대'.split()]+counts)
    return d
def evaluate_more(plan,i):
    pre=['','추가'][i];keys=finalists(plan);n=len(groups[i])
    q=summary(i)
    raw=evalraw(plan,i,pre)
    s,x=getnew(keys,i);v=x['v'].astype('i8')
    tr=old.truth();grades=grade(x['g'],tr)
    yes=grades.sum(-1)>0
    fixed=np.bitwise_count(s['anchor']&tr[None,:,0,None]).max(-1)>=3
    union=yes|fixed[:,:,None];solo=yes&~fixed[:,:,None]
    summaryRows=[];curve=[];sole=[];differences=[];period=[];timeline=[];seed=[];data={}
    for j,k in enumerate(keys):
        z=v[:,:,j];diff=np.diff(z,axis=1)
        up=(diff>0).all(-1);fall=(diff<0).all(-1)
        h=yes[:,:,j];b=solo[:,:,j];c=union[:,:,j]
        delta=z-v[:,:,4]
        cum=z.cumsum(1);cd=cum[:,1:]*np.arange(1,150)[None,:,None]-cum[:,:-1]*np.arange(2,151)[None,:,None]
        summary0=dict(mean=z.mean((0,1))*100/N,delta=delta.mean((0,1))*100/N,up=up.sum(),down=fall.sum(),when=up.mean()*100,fall=fall.mean()*100,cum=(cd>0).all(-1).mean()*100,ncheck=(delta>=0).all(-1).sum(),nboth=(delta>0).all(-1).sum(),nseeds=(delta.mean(1)>0).all(-1).sum(),x1=(z>=v[:,:,3]).all(-1).sum(),x1both=(z>v[:,:,3]).all(-1).sum(),sameN=np.all(np.sort(x['g'][:,:,j],axis=-1)==np.sort(x['g'][:,:,4],axis=-1),axis=-1).sum(),bins={},ci={})
        if j<8:r=q['details'][k]
        else:r=readset(k[0],i)[1]['rows'][k]
        assert np.allclose(summary0['mean'],r['mean'],rtol=0,atol=1e-10)
        assert summary0['up']==r['up']
        if j>=8:assert all(summary0[u]==r[u] for u in ['down','x1','ncheck','nboth'])
        for title,l,e in bands:
            cut=np.s_[:,l:e]
            y=dict(prob=z[cut].mean((0,1))*100/N,fixed=s['fixed'][cut].mean()*100/N,
                own=h[cut].mean()*100,solo=b[cut].sum()/n,joint=c[cut].mean()*100,
                h=h[cut].sum(),b=b[cut].sum(),j=c[cut].sum(),miss=(~fixed[cut]).sum(),grades=grades[:,:,j][cut].sum((0,1)))
            assert y['j']==n*(e-l)-y['miss']+y['b']
            y['added']=y['prob'][1]-y['fixed']
            if j<8:
                previous=r['bins'][title]
                for m in ['h','b','j','grades']:assert np.array_equal(y[m],previous[m])
            summary0['bins'][title]=y
            period.append([k,title,n,*y['prob'],y['fixed'],y['added'],y['h'],y['own'],y['b'],y['solo'],y['miss'],y['j'],y['joint'],*y['grades']])
        for idx,p in enumerate(groups[i]):
            ids=np.flatnonzero(b[idx])+1105
            sole.append([k,p,b[idx,100:].sum(),b[idx,50:].sum(),len(ids),h[idx].sum(),c[idx].sum(),' '.join(map(str,ids))])
            seed.append([k,p,*z[idx].mean(0)*100/N,*delta[idx].mean(0)*100/N,up[idx].sum(),fall[idx].sum(),h[idx].sum(),len(ids),c[idx].sum()])
        for t in range(150):timeline.append([k,t+1105,*z[:,t].mean(0)*100/N,s['fixed'][:,t].mean()*100/N,h[:,t].sum(),b[:,t].sum(),c[:,t].sum(),*grades[:,t,j].sum(0)])
        for l in range(6):
            for u,w in [('자체',yes),('합산',union)]:
                effect=100*(w[:,:,j].mean(0)-w[:,:,l].mean(0))
                interval=ci(effect,11760*8+plan['counts']['all']*12)
                summary0['ci'][keys[l]+u]=interval;differences.append([k,keys[l],u,*interval])
        terms=np.array([summary0['bins'][u]['prob'] for u in ['초기50','중간50','최근50']])
        summary0['trend']=bool((np.diff(terms,axis=0)>0).all())
        a=summary0
        curve.append([k,*a['mean'],*a['delta'],a['up'],a['down'],149*n,a['when'],a['fall'],a['cum'],a['ncheck'],a['nboth'],a['nseeds'],a['x1'],a['x1both'],a['sameN'],*terms.T.ravel(),a['trend']])
        name=tagof(k)
        summaryRows.append([k,name,raw[name]['mean'],raw[name]['sd'],raw[name]['sdDraw'],*a['mean'],a['when'],a['fall'],*[a['bins']['최근'+str(w)][m] for w in (50,100,150) for m in ['own','solo','joint']],*a['bins']['최근150']['grades']])
        data[k]=summary0
    extended(pre+'핵심비교',['방식 원본 원본평균 원본표준편차 회차평균간표준편차 자체확률% 합산확률% 동반상승% 동반하락% 50자체% 50단독 50합산% 100자체% 100단독 100합산% 150자체% 150단독 150합산% 5등 4등 3등 2등 1등'.split()]+summaryRows)
    extended(pre+'확률변화',['방식 자체% 합산% N대비자체%p N대비합산%p 동반상승 동반하락 전환수 동반상승% 동반하락% 누적평균동반상승% N두값이상 N두값초과 N두평균초과시드 X01두값이상 X01두값초과 N동일선발 초기자체% 중간자체% 최근자체% 초기합산% 중간합산% 최근합산% 계속상승'.split()]+curve)
    extended(pre+'구간별성적',['방식 기간 시드 자체% 합산% 고정확률% 단독확률% 자체당첨 자체적중률% 단독회차건수 단독평균 고정20실패 합산회차건수 합산적중률% 5등 4등 3등 2등 1등'.split()]+period)
    extended(pre+'단독회차',['방식 시드 최근50 최근100 최근150 자체적중 합산적중 단독회차목록'.split()]+sole)
    extended(pre+'시드별',['방식 시드 자체확률% 합산확률% N대비자체%p N대비합산%p 동반상승 동반하락 자체적중 단독적중 합산적중'.split()]+seed)
    extended(pre+'회차별',['방식 회차 자체확률% 합산확률% 고정확률% 자체적중 단독적중 합산적중 5등 4등 3등 2등 1등'.split()]+timeline)
    extended(pre+'적중률차이',['방식 기준 지표 차이%p 하한95 상한95 보정하한 보정상한'.split()]+differences)
    save(ext/(pre+'요약.json'),dict(time=time.time(),seeds=n,raw=raw,details=data,plan=sha(ext/'후보확정.json')))
    print(i,n,len(keys),time.time(),flush=True)
def info(i=0):return read(ext/(['','추가'][i]+'요약.json'))
if __name__=='__main__':
    p=waitExt()
    for i in range(2):evaluate_more(p,i)
