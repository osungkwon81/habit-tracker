from rank_pool import *
def canonical(g):
    n,_,m,_=g.shape
    table=np.empty(g.shape[:3],'<u2')
    for i in range(n):
        a=np.sort(g[i],axis=-1)
        for t in range(150):
            x=a[t].view('V80').ravel()
            _,table[i,t]=np.unique(x,return_inverse=True)
    return table
def rawdata(part):
    n=len(groups[int(part=='extra')]);tasks=[];record={}
    for t in order:
        folder=Path('runs')/t
        z=[]
        for u in groups[int(part=='extra')]:
            f=folder/f'{u}.raw';assert sha(f)==read(f.with_suffix('.json'))['scores']
            z.append(np.fromfile(f,'<i4').reshape(150,12))
        a=np.stack(z);r=a[:,:,:5].sum(-1);x=r.mean(0)
        record[t]=dict(mean=r.mean(),sd=r.std(),low=r.min(),high=r.max(),mean50=r[:,100:].mean(),mean100=r[:,50:].mean(),sdByRound=x.std(ddof=1),avgGrade=a[:,:,:5].mean((0,1)),protected=a[:,:,9].mean(),meanUsedSD=np.sqrt(a[:,:,8]/45).mean(),cases=int(r.size))
        tasks.append([t,n,r.mean(),r.std(),r.min(),r.max(),r[:,100:].mean(),r[:,50:].mean(),x.std(ddof=1),*a[:,:,:5].mean((0,1)),a[:,:,9].mean(),np.sqrt(a[:,:,8]/45).mean()])
    return record,[['원본','시드','평균적중게임수','묶음표준편차','최소','최대','최근50회평균','최근100회평균','회차평균간표준편차','평균5등','평균4등','평균3등','평균2등','평균1등','보존한게임수','번호별사용횟수표준편차']]+tasks
def get_detail(p):
    return list(dict.fromkeys(ref+list(p['selected'].values())+[q[k] for q in p['byBank'].values() for k in ['main','common_equal','highest','own_guarded']]))
def score(part,plan):
    n=len(groups[int(part=='extra')])
    pre='' if part=='main' else '추가'
    labels=get_detail(plan)
    scorebanks,raw=rawdata(part)
    src,info,lut,index=combined(part)
    tr=truth()
    fixed=(np.bitwise_count(src['anchor']&tr[None,:,0,None])>=3).any(-1)
    vals=info['v'].copy()
    assert vals[:,:,4:,0].max()==1875065
    z0=info['g']
    canon=canonical(z0)
    assert np.all(vals[:,:,lut['K']:lut['K']+4,0]==1875065)
    gr=grade(z0,tr)
    labels0=selected_h(part,lut,labels)
    pairs=np.arange(n)[:,None],np.arange(150)[None,:]
    many=np.arange(n)[:,None,None],np.arange(150)[None,:,None],labels0
    ng=z0[many]
    fp=canon[many]
    del z0,info
    win=(gr.sum(-1)>0)
    solo=win&~fixed[:,:,None];joint=win|fixed[:,:,None]
    earlier=read(ep/'결과'/(pre+'요약.json'))['data']
    refshots=win[:,:,:4].mean(0)*100
    refjoint=joint[:,:,:4].mean(0)*100
    allrows=[];details={};seen={};sigs={};same={};extras=[];distributions=[];intervals=[];sole=[];traces=[]
    for tag in ['-']+list(order):
        if tag=='-':
            keys=ref;h=np.broadcast_to(np.arange(4,dtype='u2'),(n,150,4))
        else:keys,h,stats=get_h(tag,part,lut)
        for j,key in enumerate(keys):
            idx=(*pairs,h[:,:,j]);sig=hashlib.sha256(canon[idx].tobytes()).hexdigest()
            first=seen.setdefault(sig,key)
            if key not in ref:sigs.setdefault(sig,key)
            if key not in ref and key[2] in 'SB':same.setdefault(sig,key)
            if first!=key and key not in labels:
                allrows.append([key,first,*firstrow[first]])
                continue
            if not allrows:firstrow={}
            y=vals[idx];a=win[idx];b=solo[idx];c=joint[idx]
            assert np.array_equal(c,b|fixed)
            dif=np.diff(y,axis=1)
            up=(dif>0).all(-1);down=(dif<0).all(-1)
            held=up[:,:-1]&(y[:,2:]>y[:,:-2]).all(-1)
            cnt=up.sum();stay=held.sum();avg=y.mean((0,1))*100/N
            if tag!='-':
                r=stats[key];assert (r['up'],r['held'],r['down'])==(cnt,stay,down.sum())
                assert np.allclose(r['delta'],(y-vals[:,:,3]).mean((0,1)),rtol=0,atol=1e-9)
            period={}
            for title,lo,hi in bands:
                sl=(slice(None),slice(lo,hi));m=n*(hi-lo)
                own=a[sl].sum();extra=b[sl].sum();join=c[sl].sum()
                assert join==extra+fixed[sl].sum()
                period[title]=dict(h=own,p=own*100/m,b=extra,solo=extra/n,j=join,jp=join*100/m,prob=y[sl].mean((0,1))*100/N,failure=m-fixed[sl].sum())
            value=[*avg,cnt,100*cnt/(n*149),down.sum(),stay,(dif>=815).all(-1).sum(),*((y>vals[:,:,3]).all(-1).sum(),(y>=vals[:,:,3]).all(-1).sum()),*[period[q]['prob'][z] for z in [0,1] for q in ['초기50','중간50','최근50']],*[period['최근'+str(w)][s] for w in [50,100,150] for s in ('p','solo','jp')]]
            if first==key:firstrow[key]=value
            else:assert np.allclose(value,firstrow[first],atol=1e-8,rtol=0)
            allrows.append([key,first if first!=key else '',*value])
            if key not in labels:continue
            ix=labels.index(key)
            assert np.array_equal(fp[:,:,ix],canon[idx])
            cards=ng[:,:,ix];grades=gr[idx]
            data=dict(mean=avg,up=cnt,when=up.mean()*100,down=down.sum(),held=stay,possible=up[:,:-1].sum(),big=(dif>=815).all(-1).sum(),longest=longest(up),bins=period,ci={},same=(canon[idx]==canon[:,:,3]).sum(),beats=(y>vals[:,:,3]).all(-1).sum(),safe=(y>=vals[:,:,3]).all(-1).sum(),minimum=y.min((0,1))*100/N,maximum=y.max((0,1))*100/N,unique=(np.bitwise_count(np.bitwise_or.reduce(cards,axis=-1))).mean())
            link=0
            for u in range(1,10):link+=np.bitwise_count(cards[:,:,u,None]&cards[:,:,:u]).sum()
            data['shared']=float(link)/(n*150)
            for title,lo,hi in bands:
                q=period[title];q['grades']=grades[:,lo:hi].sum((0,1))
                extras.append([key,title,n,*q['prob'],q['h'],q['p'],q['b'],q['solo'],q['failure'],q['j'],q['jp'],*q['grades']])
            if key in ref:
                for title in period:
                    for attr in ['p','jp','solo','b','j','h','prob','grades']:assert np.allclose(earlier[key]['bins'][title][attr],period[title][attr],rtol=0,atol=1e-8)
                assert earlier[key]['up']==cnt and earlier[key]['carry']==stay
            for i,re in enumerate(ref):
                for fld,o,v in [('자체',a,refshots),('합산',c,refjoint)]:
                    pair=o.mean(0)*100-v[:,i]
                    box=ci(pair,plan['counts']['total']*8)
                    data['ci'][re+fld]=box
                    intervals.append([key,re,fld,*box])
            sources,ct=np.unique(index[h[:,:,j]],return_counts=True)
            data['sources']={str(s):int(x) for s,x in zip(sources,ct)}
            for i,seed in enumerate(groups[int(part=='extra')]):
                rounds=list(np.flatnonzero(b[i])+1105)
                assert len(rounds)==b[i].sum()
                sole.append([key,seed,b[i,100:].sum(),b[i,50:].sum(),len(rounds),a[i].sum(),c[i].sum(),' '.join(map(str,rounds))])
                distributions.append([key,seed,*y[i].mean(0)*100/N,up[i].sum(),held[i].sum(),a[i].sum(),b[i].sum(),c[i].sum(),*(y[i]>vals[i,:,3]).sum(0)])
            for i in range(150):traces.append([key,i+1105,n,*y[:,i].mean(0)*100/N,src['fixed'][:,i].mean()*100/N,a[:,i].sum(),b[:,i].sum(),c[:,i].sum(),*grades[:,i].sum(0)])
            details[key]=data
        print(part,tag,len(seen),time.time(),flush=True)
    assert len(allrows)==plan['counts']['total']+4 and set(labels)==set(details)
    assert (ng>0).all()
    head='방식 동일선발 자체% 합산% 동시상승 동시상승률% 동시하락 유지 양쪽0.01%p이상 S10양쪽초과 S10양쪽이상 초기자체% 중기자체% 최근자체% 초기합산% 중기합산% 최근합산%'.split()
    head+=[str(w)+t for w in (50,100,150) for t in ['회자체적중률%','회단독평균','회합산적중률%']]
    for name,header,body in [
        ('전체설정',head,allrows),
        ('원본적중',raw[0],raw[1:]),
        ('기간별결과','방식 기간 시드수 자체확률% 합산확률% 자체당첨 자체적중률% 단독당첨 단독평균 고정20게임실패 합산당첨 합산적중률% 5등 4등 3등 2등 1등'.split(),extras),
        ('단독당첨회차','방식 시드 최근50회 최근100회 최근150회 자체당첨 합산당첨 단독당첨회차목록'.split(),sole),
        ('회차별','방식 회차 시드수 자체확률% 합산확률% 고정20장확률% 자체적중 단독당첨 합산적중 5등 4등 3등 2등 1등'.split(),traces),
        ('시드별','방식 시드 자체확률% 합산확률% 동시상승 유지 자체적중 단독적중 합산적중 자체개선 합산개선'.split(),distributions),
        ('적중률차이','방식 비교군 지표 적중률차%p 95하한 95상한 보정하한 보정상한'.split(),intervals)]:
        assert all(len(row)==len(header) for row in body),name
        write(pre+name,[header]+body)
    save(result/(pre+'요약.json'),dict(part=part,seeds=n,raw=scorebanks,details=details,time=time.time(),unique=len(sigs),uniqueSafe=len(same)))
    print(part,plan['selected']['main'],len(sigs),details[plan['selected']['main']]['mean'],time.time(),flush=True)
if __name__=='__main__':
    while not (result/'선발확정.json').exists():
        if time.time()>1797596014:raise TimeoutError()
        time.sleep(4)
    p=frozen()
    for part in ['main','extra']:score(part,p)
