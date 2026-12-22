from hz_pick import *
def score(i,p):
    pref=['','추가'][i]
    n=len(groups[i]);keys=base+p['keys'];s,x=games(i,p,keys)
    prior=read(td/'결과'/(pref+'요약.json'))
    raw={t:prior['raw'][t] for t in ['10','G','H','Z','D']}
    for tag in 'ABC':
        batches=[]
        for k in groups[i]:
            file=Path(f'runs/{tag}/{k}.raw')
            assert sha(file)==read(file.with_suffix('.json'))['grade']
            batches.append(np.fromfile(file,'i4').reshape(150,5).sum(-1))
        a=np.stack(batches);q=get(tag,i)[1]
        raw[tag]=dict(mean=a.mean(),sd=a.std(),sdDraw=a.mean(0).std(ddof=1),theory=q['sd'],median=np.median(a),low=a.min(),high=a.max(),above400=(a>=400).mean()*100)
    table(pref+'원본비교',['원본 평균 표준편차 회차평균간표준편차 이론표준편차 중앙값 최소 최대 400개이상%'.split()]+[[k,*[r[m] for m in 'mean sd sdDraw theory median low high above400'.split()]] for k,r in raw.items()])
    tr=old.truth();d=grade(x['g'],tr);w=d.sum(-1)>0
    fixed=np.bitwise_count(s['anchor']&tr[None,:,0,None]).max(-1)>=3
    solo=w&~fixed[:,:,None];join=w|fixed[:,:,None]
    detail={};brief=[];ranges=[];sole=[];series=[];trend=[];risk=[]
    for j,k in enumerate(keys):
        v=x['v'][:,:,j].astype('i8')
        diff=np.diff(v,axis=1);up=diff.min(-1)>0;down=diff.max(-1)<0
        z=v.reshape(n,3,50,2).mean(2)*100/N
        movement=np.diff(z,axis=1).min((1,2))>0
        a=dict(prob=v.mean((0,1))*100/N,steps=z.mean(0),rise=up.mean()*100,fall=down.mean()*100,up=up.sum(),down=down.sum(),seq=movement.sum(),bins={},grade=d[:,:,j].sum((0,1)),ci={})
        if j<3:assert np.allclose(a['prob'],prior['details'][k]['prob'],rtol=0,atol=1e-10)
        elif not i:assert np.allclose(a['prob'],p['stats'][k]['avg'],rtol=0,atol=1e-10)
        for title,l,r in bands:
            a0=w[:,l:r,j];h=solo[:,l:r,j];u=join[:,l:r,j]
            b=dict(prob=v[:,l:r].mean((0,1))*100/N,own=a0.mean()*100,solo=h.sum()/n,joint=u.mean()*100,fixed=s['fixed'][:,l:r].mean()*100/N,h=a0.sum(),b=h.sum(),j=u.sum(),grades=d[:,l:r,j].sum((0,1)))
            if j<3:
                for m in ['h','b','j','grades']:assert np.array_equal(b[m],prior['details'][k]['bins'][title][m])
            assert u.sum()==fixed[:,l:r].sum()+h.sum()
            a['bins'][title]=b
            ranges.append([k,title,*b['prob'],b['fixed'],b['prob'][1]-b['fixed'],b['own'],b['solo'],b['joint'],*b['grades']])
        for h,seed in enumerate(groups[i]):
            ids=np.flatnonzero(solo[h,:,j])+1105
            sole.append([k,seed,(ids>=1205).sum(),(ids>=1155).sum(),len(ids),' '.join(map(str,ids))])
        for t in range(150):
            series.append([k,1105+t,*v[:,t].mean(0)*100/N,w[:,t,j].sum(),solo[:,t,j].sum(),join[:,t,j].sum()])
        for b,label in enumerate(base):
            for var,arr in [('자체',w),('합산',join),('게임당',d.sum(-1)/10.)]:
                delta=100*(arr[:,:,j].mean(0)-arr[:,:,b].mean(0))
                vals=ci(delta,p['counts']['trials']*9)
                risk.append([k,label,var,*vals]);a['ci'][label+var]=vals
        tag='10' if j==0 else k[0]
        detail[k]=a
        brief.append([k,tag,raw[tag]['mean'],raw[tag]['sd'],raw[tag]['sdDraw'],*a['prob'],a['rise'],a['fall'],*[a['bins'][b][c] for b,_,_ in bands[:3] for c in ('own','solo','joint')],*a['grade']])
        trend.append([k,*a['steps'].T.ravel(),a['up'],a['down'],a['seq']])
    for label,header,body in [('핵심비교','방식 원본 원본평균 표준편차 회차평균간표준편차 자체확률% 합산확률% 동반상승% 동반하락% 50자체% 50단독 50합산% 100자체% 100단독 100합산% 150자체% 150단독 150합산% 5등 4등 3등 2등 1등',brief),('단독회차','방식 시드 최근50 최근100 최근150 회차목록',sole),('확률변화','방식 초기자체 중기자체 최근자체 초기합산 중기합산 최근합산 상승 하락 세구간상승시드수',trend),('구간별','방식 기간 자체확률 합산확률 고정확률 단독확률 자체실적% 단독횟수 합산실적% 5등 4등 3등 2등 1등',ranges),('회차별','방식 회차 자체확률 합산확률 자체적중 단독적중 합산적중',series),('차이구간','방식 기준 구분 차이%p 하한95 상한95 보정하한 보정상한',risk)]:
        assert all(len(h)==len(header.split()) for h in body)
        table(pref+label,[header.split()]+body)
    save(out/(pref+'요약.json'),dict(time=time.time(),seeds=n,plan=sha(out/'후보확정.json'),raw=raw,details=detail))
    print(i,len(keys),p['goals'],int(time.time()),flush=True)
if __name__=='__main__':
    p=plan()
    for i in (0,1):score(i,p)
