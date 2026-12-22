from performance import *
def run():
    lock=locked();labels=lock['labels']
    names=refs+[labels[1],lock['winner']]
    assert names[-1]=='J-032-107-02'
    cases=[];sources=[];perfect=[]
    episode=[];audit=[]
    for k in trials+hold:
        b=panel(k,True)
        if k==0:
            with np.load(out/'고정게임.npz') as src:
                decks=src['deck'][:71,:,[0,1,2,3,5,7]]
        else:
            # Verify the upper-grade overlap on the exact regenerated choices.
            samples=[repeat(j,b)[0][:71] for j in (2,4)]
            decks=np.concatenate([b.ref[:71,:,:4],np.stack(samples,2)],2)
        scores=rank(decks,b.win);best=scores.max(3)
        check=read(f'cache/eval{k}.json')['rows']
        for i,n in enumerate(names):
            full=[r for r in check if r[1:4]==['기본','최근150',n]][0]
            counts=[int((scores[:,:,i]==g).sum()) for g in range(1,6)]
            assert full[10:15]==counts
            for s,t,j in np.argwhere(scores[:,:,i]>=3):
                rnk=6-int(scores[s,t,i,j])
                partners=[nm for j0,nm in enumerate(names) if j0!=i and decks[s,t,i,j] in decks[s,t,j0]]
                perfect.append([k,n,int(s+2101),int(t+1105),rnk,','.join(partners)])
        pre=shift(best[:,:,5])
        X=np.array([[29,1,11],[13,1,5]])[(pre==1).astype(int)]
        menu=b.cards[np.arange(71)[:,None,None],np.arange(150)[None,:,None],X]
        same=(np.sort(menu,axis=-1)==np.sort(decks[:,:,5],axis=-1)[:,:,None,:]).all(3)
        for label,a,t in periods[:3]:
            src=menu[:,a:t].reshape(71,t-a,30)
            assert (decks[:,a:t,5,:,None]==src[:,:,None,:]).any(-1).all()
            fromSame=same[:,a:t].any(-1)
            sources.append([k,label,100*fromSame.mean(),100*(pre[:,a:t]==1).mean()])
            for j in (4,5):
                s=decks[:,a:t,j];q=scores[:,a:t,j]
                v=decks[:,a:t,:4].reshape(71,t-a,40)
                share=(s[:,:,:,None]==v[:,:,None,:]).any(-1)
                cases.append([k,label,names[j],100*share.mean(),*[(q>=z).sum() for z in (1,2,3)],*[((q>=z)&share).sum() for z in (1,2,3)]])
                seq=best[:,a:t,j]
                last=seq[:,:-1];today=seq[:,1:]
                for c,ref in enumerate(refs):
                    delta=eng.cells(seq).sum(0,dtype='i4')-eng.cells(best[:,a:t,c]).sum(0,dtype='i4')
                    both=delta.sum(0);remove=delta.copy();remove[:-1,::2]+=delta[1:,::2]
                    deficit=both-remove
                    episode.append([k,label,names[j],ref,delta.tolist()])
                    audit.append([k,label,names[j],ref,*both,*deficit.min(0)])
        print(k,len(perfect),stamp(),flush=True)
    write(out/'상위등수중복.csv','원본 방식 시드 회차 등수 동일게임다른방식',perfect)
    write(out/'선택중복.csv','원본 기간 방식 중복률 5등이상 4등이상 3등이상 중복5등이상 중복4등이상 중복3등이상',cases)
    write(out/'조합구성.csv','원본 기간 부모하나그대로 직전5등',sources)
    data=read(out/'통합.json')['diffs']
    for k,p,j,f,*stats in audit:
        line=next(r for r in data if r[:5]==[k,'기본',p,j,f])
        assert stats==line[5:13]
    values=[]
    for gs,title in [([1,2,3,4],'신규4'),(hold,'이전6')]:
        for tag,a,b0 in periods[:3]:
            for cand in names[4:]:
                for ref in refs:
                    runs=np.array([r[4] for r in episode if r[0] in gs and r[1:4]==[tag,cand,ref]])
                    avg=runs.mean(0)
                    for j,m in enumerate(metric):
                        xx=avg[int(j in [0,2]):,j]/71
                        ci=interval(xx*(100 if j==3 else len(xx)),lock['designs']*48)
                        values.append([title,tag,cand,ref,m,*ci])
    write(out/'재생성구간.csv','구분 기간 후보 기준 지표 차이 하한 상한 보정하한 보정상한',values)
    save(out/'추가확인.json',dict(when=time.time(),source=sha('overlap.py'),cmp=len(audit),perfect=perfect,shared=cases,by=sources,intervals=values))
if __name__=='__main__':run()
