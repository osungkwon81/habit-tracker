from statistics_report import *
from restart_run import reload_test
def compare():
    meta(0,"ablation/inputs.json")
    grades,pr,fa,*_=readall(morepanels)
    counter=[];cv=[]
    for p in morepanels:
        meta(p,f'ablation/{p}.json')
        z=reload_test(p)
        assert np.array_equal(z['r'][:1],refined(p)[:1])
        g=np.concatenate([z[k]['games'] for k in 'msr'],axis=1)
        v=np.concatenate([z[k]['wins'] for k in 'msr'],axis=1)
        counter.append(grade(g));cv.append(v)
    g2=np.stack(counter);v2=np.stack(cv)
    assert np.array_equal(g2[:,0],grades[:,0,2:]) and np.array_equal(v2[:,0],pr[:,0])
    assert np.array_equal(g2[:,:,[0,2]],grades[:,:,[2,4]]) and np.array_equal(v2[:,:,[0,2]],pr[:,:,[0,2]])
    fixed=grades[:,:,:2].sum((2,3))>0
    a=grades[:,:,2:].sum(-1)>0;b=g2.sum(-1)>0
    rows=[['방식','기간','누적 자체확률%','초기화 자체확률%','자체 차이%p','자체 앞선 묶음','같음','뒤진 묶음','누적 합산확률%','초기화 합산확률%','합산 차이%p','합산 앞선 묶음','같음','뒤진 묶음','누적 자체 적중률%','초기화 자체 적중률%','누적 단독 평균','초기화 단독 평균','누적 합산 실적%','초기화 합산 실적%']]
    details={k:{} for k in allnames}
    for label,l,r in windows:
        for j,key in enumerate(allnames):
            v=pr[:,l:r,j,:];ref=v2[:,l:r,j,:];d=v-ref
            value=[]
            for k in range(2):
                q=d[:,:,k]
                value.extend([v[:,:,k].mean()*factor,ref[:,:,k].mean()*factor,q.mean()*factor,(q>0).sum(),(q==0).sum(),(q<0).sum()])
            h=a[:,l:r,j];i=b[:,l:r,j];f=fixed[:,l:r]
            value.extend([h.mean()*100,i.mean()*100,(h&~f).sum()/len(h),(i&~f).sum()/len(h),(h|f).mean()*100,(i|f).mean()*100])
            rows.append([key,label,*[round(float(v),9) if n in {0,1,2,6,7,8,12,13,14,15,16,17} else int(v) for n,v in enumerate(value)]])
            details[key][label]=value
    writer('누적대초기화',rows)
    save_report('누적효과',details)
def feasibility(seq,tag):
    # Offline oracle bound, not a generation policy. Reachable outcomes at every date.
    # A state can extend any previous trajectory that is smaller in every required dimension.
    _,pr,_,_,_,_=readall(seq)
    out=[['시드','기준','조건','150회 모두 가능','시작부터 가능한 최대 연속 회차','막힌 첫 회차','연속 유지 시 최대 상승 횟수']]
    for p,z in zip(seq,pr):
        for dims,label in [([0],'자체'),([1],'합산'),([0,1],'자체와 합산 동시')]:
            a=z[:,:,dims]
            for growth in (True,False):
                cur=np.zeros(len(allnames),dtype=int)
                stopped=150
                for t in range(1,150):
                    delta=a[t][None,:,:]-a[t-1][:,None,:]
                    move=(delta>0).all(-1)
                    transfer=move if growth else (delta>=0).all(-1)
                    possible=transfer&(cur[:,None]>=0)
                    cur=np.where(possible,cur[:,None]+move,-1).max(0)
                    if np.all(cur<0):
                        stopped=t;break
                out.append([p,label,'매회 상승' if growth else '하락 없음',int(stopped==150),stopped,1105+stopped if stopped<150 else '',int(cur.max()) if stopped==150 else ''])
    writer(tag+'전환가능성',out)
if __name__=='__main__':
    for seq,tag in [(mainpanels,''),(morepanels,'추가')]:
        while not Path(f'refined/{seq[-1]}.json').exists() and time.time()<1797513620:time.sleep(4)
        feasibility(seq,tag)
        print(seq[0],'trajectory checked',flush=True)
    while not Path('ablation/3010.json').exists() and time.time()<1797513650:time.sleep(3)
    compare()
    print('counterfactual checked',flush=True)
