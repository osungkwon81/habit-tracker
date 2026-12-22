from grid import *
def tagof(k):
    if k in baseline:return ['10','X','T','T'][baseline.index(k)]
    return origin(k[0])
def times(i):return ('','추가')[i]
def info(i=0):return read(out/(times(i)+'요약.json'))
def score_inputs(i,previous):
    head='원본 평균 표준편차 회차평균간표준편차 이론표준편차 중앙값 하위5% 상위5% 최소 최대 400이상% 선확보수 최근50평균 최근100평균'.split()
    result={t:previous['raw'][t] for t in ['10','X','T']}
    metrics=list(result['T'])
    assert len(metrics)+1==len(head)
    lines=[];rawsum=[]
    for t in common[1:]:
        rows=[]
        for seed in groups[i]:
            f=Path(f'runs/{t}/{seed}.raw')
            assert sha(f)==read(f.with_suffix('.json'))['raw']
            rows.append(np.fromfile(f,'<i4').reshape(150,5))
        grades=np.stack(rows)
        a=grades.sum(-1)
        h=loadset(t,i)['basis']
        dev=np.sqrt(h['second'].mean()/N-mu**2)
        result[t]=dict(mean=a.mean(),sd=a.std(),sdDraw=a.mean(0).std(ddof=1),theory=dev,median=np.median(a),q05=np.percentile(a,5),q95=np.percentile(a,95),low=a.min(),high=a.max(),above400=(a>=400).mean()*100,core=h['keep'].mean(),mean50=a[:,100:].mean(),mean100=a[:,50:].mean())
        for j in range(150):lines.append([t,1105+j,a[:,j].mean(),a[:,j].std(),a[:,j].min(),a[:,j].max(),*grades[:,j].sum(0)])
        rawsum.append([t,*grades.sum((0,1)),*grades.mean((0,1))])
    table(times(i)+'원본회차',['원본 회차 평균 표준편차 최소 최대 5등 4등 3등 2등 1등'.split()]+lines)
    table(times(i)+'원본등수',['원본 5등 4등 3등 2등 1등 평균5등 평균4등 평균3등 평균2등 평균1등'.split()]+rawsum)
    table(times(i)+'원본비교',[head]+[[t,*[r[k] for k in metrics]] for t,r in result.items()])
    return result
def score(p,i):
    waitall(i)
    pre=times(i);n=len(groups[i]);prior=read(prev/('연장/'+pre+'요약.json'))
    inputs=score_inputs(i,prior)
    keys=keylist(p);s,x=games(i,keys);tr=old.truth();v=x['v'].astype('i8')
    d=grade(x['g'],tr);win=d.sum(-1)>0
    fixed=np.bitwise_count(s['anchor']&tr[None,:,0,None]).max(-1)>=3
    union=win|fixed[:,:,None];solo=win&~fixed[:,:,None]
    detail={};brief=[];sections=[];singles=[];seeds=[];series=[];windows=[];risk=[];rv=[]
    for j,k in enumerate(keys):
        vals=v[:,:,j];chg=np.diff(vals,axis=1)
        up=chg.min(-1)>0;fall=chg.max(-1)<0
        w=win[:,:,j];u=union[:,:,j];h=solo[:,:,j]
        z=vals.mean((0,1))*100/N
        parts=vals.reshape(n,3,50,2).mean(2)*100/N
        slope=(np.arange(150)-74.5)*100/np.sum((np.arange(150)-74.5)**2)
        growth=(slope@vals)*100/N
        success=np.diff(parts,axis=1).min((1,2))>0
        freq=d[:,:,j].sum(-1)
        r=dict(prob=z,steps=parts.mean(0),risingSeeds=success.sum(),slope=growth.mean(0),up=up.mean()*100,down=fall.mean()*100,nup=up.sum(),ndown=fall.sum(),bins={},ci={},gamePct=freq.mean()*10,grade=d[:,:,j].sum((0,1)),net={})
        if j<4:
            oldr=prior['details'][k]
            assert np.allclose(z,oldr['mean'],rtol=0,atol=1e-10)
        if i==0 and j>=4:
            a=p['stats'][k]
            assert np.allclose(z,a['avg'],rtol=0,atol=1e-10)
            assert up.sum()==a['rise'] and fall.sum()==a['fall']
        for title,l,b in bands:
            sl=np.s_[:,l:b]
            interval=vals[sl].mean((0,1))*100/N
            g=dict(prob=interval,own=w[sl].mean()*100,solo=h[sl].sum()/n,joint=u[sl].mean()*100,h=w[sl].sum(),b=h[sl].sum(),j=u[sl].sum(),fixed=s['fixed'][sl].mean()*100/N,grades=d[:,:,j][sl].sum((0,1)))
            if j<4:
                oldg=oldr['bins'][title]
                for label in ['h','b','j','grades']:assert np.array_equal(g[label],oldg[label])
            assert g['j']==fixed[sl].sum()+g['b']
            r['bins'][title]=g
            sections.append([k,title,*interval,g['fixed'],interval[1]-g['fixed'],g['h'],g['own'],g['b'],g['solo'],g['j'],g['joint'],*g['grades']])
        for q,seed in enumerate(groups[i]):
            ids=(np.flatnonzero(h[q])+1105)
            singles.append([k,seed,h[q,100:].sum(),h[q,50:].sum(),len(ids),' '.join(map(str,ids))])
            seeds.append([k,seed,*vals[q].mean(0)*100/N,up[q].sum(),fall[q].sum(),*parts[q].ravel(),success[q],*growth[q],w[q].sum(),len(ids),u[q].sum()])
        for t in range(150):series.append([k,1105+t,*vals[:,t].mean(0)*100/N,s['fixed'][:,t].mean()*100/N,w[:,t].sum(),h[:,t].sum(),u[:,t].sum(),*d[:,t,j].sum(0)])
        for idx,label in enumerate(baseline):
            delta=vals-v[:,:,idx]
            r['net'][label]=dict(both=(delta.min(-1)>=0).sum(),better=(delta.min(-1)>0).sum(),higherSeed=(delta.mean(1).min(1)>0).sum(),new=(u&~union[:,:,idx]).sum()/n,lost=(union[:,:,idx]&~u).sum()/n)
            for name,e in [('자체',win),('합산',union),('게임별',d.sum(-1)*.1)]:
                diff=(e[:,:,j].mean(0)-e[:,:,idx].mean(0))*100
                q95=ci(diff,p['counts']['total']*12)
                r['ci'][label+name]=q95
                risk.append([k,label,name,*q95])
        for width in [1,10,30,50]:
            diffs=vals[:,width:]-vals[:,:-width]
            windows.append([k,width,diffs.shape[1]*n,(diffs.min(-1)>0).mean()*100,(diffs.max(-1)<0).mean()*100,*diffs.mean((0,1))*100/N/width])
        tag=tagof(k)
        vr=inputs[tag]
        detail[k]=r
        brief.append([k,tag,vr['mean'],vr['sd'],vr['sdDraw'],*z,r['up'],r['down'],*[r['bins'][title][h0] for title,_,_ in bands[:3] for h0 in ['own','solo','joint']],*r['grade'],r['gamePct']])
        rv.append([k,*r['steps'].T.ravel(),*r['slope'],r['nup'],r['ndown'],success.sum(),r['net'][baseline[2]]['both'],r['net'][baseline[3]]['both']])
    for name,header,body in [
        ('핵심비교','방식 원본 원본평균 표준편차 회차평균간표준편차 자체확률% 합산확률% 동반상승% 동반하락% 50자체% 50단독 50합산% 100자체% 100단독 100합산% 150자체% 150단독 150합산% 5등 4등 3등 2등 1등 게임별5등이상%',brief),
        ('확률변화','방식 초기자체 중기자체 최근자체 초기합산 중기합산 최근합산 자체100회당기울기 합산100회당기울기 동반상승 동반하락 연속상승시드수 P이상 D이상',rv),
        ('구간별','방식 기간 자체확률% 합산확률% 고정확률% 단독확률% 자체횟수 자체적중% 단독횟수 단독평균 합산횟수 합산적중% 5등 4등 3등 2등 1등',sections),
        ('단독회차','방식 시드 50회 100회 150회 회차목록',singles),
        ('시드별','방식 시드 자체확률% 합산확률% 동반상승 동반하락 초기자체 초기합산 중기자체 중기합산 최근자체 최근합산 세구간동반상승 자체기울기 합산기울기 자체당첨 단독당첨 합산당첨',seeds),
        ('회차별','방식 회차 자체확률% 합산확률% 고정확률% 자체횟수 단독횟수 합산횟수 5등 4등 3등 2등 1등',series),
        ('당첨률차이','방식 비교대상 기준 차이%p 하한95 상한95 보정하한 보정상한',risk),
        ('이동평균','방식 폭 전환수 동반상승% 동반하락% 평균자체변화%p 평균합산변화%p',windows)]:
        assert all(len(line)==len(header.split()) for line in body),name
        table(pre+name,[header.split()]+body)
    save(out/(pre+'요약.json'),dict(when=time.time(),plan=sha(out/'후보확정.json'),seeds=n,raw=inputs,details=detail))
    print(i,len(keys),int(time.time()),flush=True)
if __name__=='__main__':
    p=freezeplan()
    for i in range(2):score(p,i)
