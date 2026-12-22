from metrics import *
from audit import check_pair
def detail():
    a=pair('main','prediction',test)
    b=pair('reserve','extra',more)
    h=a[:,:,:,9]>=3
    exact=exacts(['main','prediction'],test)
    extra=exacts(['reserve','extra'],more)
    upper=np.concatenate([np.stack([np.fromfile(out/tag/f'{p}.high','<i4').reshape(150,len(getcodes(tag)),2) for p in test]) for tag in ['main','prediction']],2)
    assert upper[:,:,primary.index(2162),0].min()==113500
    assert np.all(exact[:,:,primary.index(101)]==exact[:,:,primary.index(2162)])
    rows=[];grades=[];rare=[];sensitivity=[]
    for k,c in enumerate(primary):
        v=exact[:,:,k]
        ratio=v.mean()/8145060
        info=upper[:,:,k].mean((0,1))
        rows.append([c,names[c],ratio,None,*(info/8145060),10/8145060,a[:,:,k,5].mean(),a[:,:,k,6].mean(),a[:,:,k,7].mean(),extra[:,:,k].mean()/8145060,v.min(),v.max()])
        for width in [50,100,150]:
            for title,d in [('기본 100개',a),('추가 10개',b),('고정 2101 한 개',a[:1])]:
                arr=d[:,-width:,k,:]
                games=arr[:,:,:5].sum((0,1))
                nhit=(arr[:,:,9]>=3)
                up=(arr[:,:,9]>=4)
                grades.append([c,names[c],title,width,nhit.size,nhit.sum(),nhit.mean(),*games,up.sum(),games.sum(),nhit.mean(1).std()])
        for start0 in [0,50,100]:
            z=h[:,start0:start0+50,k].mean()
            diff=h[:,start0:start0+50,k].astype(float)-h[:,start0:start0+50,0].astype(float)
            rest=np.delete(h,np.arange(start0,start0+50),1)
            sensitivity.append([c,names[c],start0+1106,start0+1155,z,100*diff.mean(),rest[:,:,k].mean(),100*(rest[:,:,k].mean()-rest[:,:,0].mean())])
        for sidx,tidx,which in np.argwhere(a[:,:,k,3:5]>0):
            tag='main' if c in getcodes('main') else 'prediction'
            ix=getcodes(tag)
            deck=np.fromfile(out/tag/f'{test[sidx]}.decks','<u8').reshape(150,len(ix),10)[tidx,ix.index(c)]
            game,bonus=truth(tidx+1106,1)
            found=0
            for u,g in enumerate(deck):
                n=(int(g)&int(game[0])).bit_count()
                if n<5:continue
                if n==5 and not int(g)&int(bonus[0]):continue
                if int(n==6)!=which:continue
                found+=1
                rare.append([c,names[c],tidx+1106,test[sidx],u+1,2-which,' '.join(str(j+1) for j in range(45) if int(g)&(1<<j))])
            assert found==a[sidx,tidx,k,3+which]
    for row in rows:
        row[3]=(row[2]-rows[0][2])*100
    table(out/'정확한당첨범위.csv',['번호','방식','5등 이상 확률 평균','균형형 대비 %p','4등 이상','3등 이상','1등','사용한 번호 수 평균','두 게임씩 겹친 번호 수 합계 평균','최대 겹침 수 평균','추가 시드 5등 이상 확률 평균','최소 당첨 범위','최대 당첨 범위'],rows)
    table(out/'시드별비교.csv',['번호','방식','시드','기간','묶음','당첨','당첨률','5등','4등','3등','2등','1등','4등 이상 묶음','당첨 게임 수','시드별 표준편차'],grades)
    table(out/'구간민감도.csv',['번호','방식','시작','끝','당첨 비율','균형형 대비 %p','해당 구간 제외 적중 비율','해당 구간 제외 균형형 대비 %p'],sensitivity)
    table(out/'상위당첨.csv',['번호','방식','회차','시드','추천 순번','등수','조합'],rare)
    save(out/'세부확인.json',dict(time=now(),n=len(primary),rare=rare,odds=rows))
    for row in rows:
        if row[0] in [0,1,100,101,102,1217,2109,2162]:print(row[:8],flush=True)
def older():
    assert Path('old.done').exists()
    result=[]
    for k in range(3):
        seeds=list(range(3301+20*k,3317+20*k))
        ranges=['older'+str(k),'past'+str(k)]
        check_pair(ranges,seeds,505+k*150)
        result.append(pair(*ranges,seeds))
    data=np.concatenate(result,axis=1)
    assert data.shape==(16,450,38,10)
    rows=[]
    for j,c in enumerate(primary):
        for p,q in [(0,150),(150,300),(300,450),(0,450)]:
            z=data[:,p:q,j];rate=(z[:,:,9]>=3).mean()
            rows.append([c,names[c],505+p,504+q,16*(q-p),rate,*z[:,:,:5].sum((0,1))])
    table(out/'이전450회.csv',['번호','방식','시작','끝','묶음','당첨 비율','5등','4등','3등','2등','1등'],rows)
    for a in rows:
        if a[0] in [0,1,100,101,102,1217,2109,2162] and a[4]==7200: print(a[:6])
    save(out/'이전450회.json',dict(finished=now(),basis=digest('oldbase.sha256'),out=digest(out/'이전450회.csv')))
if __name__=='__main__':
    import sys
    if sys.argv[1]=='old':older()
    else:detail()
