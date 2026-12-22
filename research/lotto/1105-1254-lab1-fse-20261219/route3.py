from sources import *
def design():
    groups=[[28,29,1,5],[28,6,4,1,11,12],[29,4,20,22,13,16],[28,3,1,14,17,26],[13,1,5,29],[13,12,20,23,28],[5,16,1,21,24,29],[1,18,25,26,11,12,28,29]]
    hands=[(g,t,m,f) for g in range(8) for t in [12,32,150] for m in range(4) for f in range(2)]
    rules=[(f'I-{x:03}-{y:03}-{z:02}',x,y,z) for x in range(96) for y in range(96,192) for z in range(10)]
    return dict(name='미당첨 길이에 따른 선택과 회복 성적',goal='F·S·E가 과거 비슷한 상태에서 다음 회차에 보인 당첨, 4등 이상, 회복을 평가해 두 후보 묶음을 만든다. 연속 미당첨 길이·균형형과 실험실2의 직전 결과에 따라 다시 도전하는 시점을 바꾼다.',hands=hands,groups=groups,rules=rules,history=['해당 선택지 이력','F의 상태를 기준으로 한 이력'],method=['상태 일치 적중과 상위 등수','상위 적중과 등수 상승','최근 적중 편중 억제','상태별 적중률과 전 구간 성적을 혼합'],gate=['첫 미당첨','처음 두 번의 미당첨','연속 미당첨 홀수 번째','두 번 이상','세 번 이상','모든 미당첨','네 번째마다 기본 복귀','고정 두 방식도 동시 실패 또는 두 번 이상','직전 미당첨과 F도 실패','두 번과 세 번 미당첨'])
def build(b,d,who=None):
    use=range(len(d['hands'])) if who is None else {ix for i in who for ix in d['rules'][i][1:3]}
    cards=[None]*len(d['hands'])
    winner=(b.h>0).astype('i4');high=(b.h>=2).astype('i4')
    rise=(shift(b.h)>0)&(b.h>shift(b.h))
    memory={}
    for ix in use:
        g,t,method,f=d['hands'][ix]
        prev=shift(winner[:,:,-1:] if f else winner)
        key=(t,f,g>=4)
        if key not in memory:
            event=(prev==int(g<4)).astype('i4')
            event[:,0]=0
            allwins=roll(winner,t)
            counted=roll(event,t)
            w=roll(winner*event,t);u=roll(high*event,t)
            v=roll(high,t);z=roll(rise*event,t)
            prior=(allwins+2)/(np.minimum(t,np.arange(b.length)[None,:,None])+8)
            memory[key]=[3*w+7*u+allwins,9*u+4*z+w+2*v,-2*allwins-w+6*u+2*v,(w+6*prior+4*u+v)/(counted+6)]
        group=np.array(d['groups'][g])
        a=np.argmax(memory[key][method][:,:,group],axis=2)
        cards[ix]=take(b.cards,group[a])
    return cards,{}
def route(b,h,arr,flags):
    a,z,g=arr.T
    n,t=b.shape
    dry=np.zeros((n,len(a)),'i2')
    result=np.zeros((n,t,len(a)),'u1')
    pick=np.zeros_like(result,dtype='u2')
    by=np.arange(n)[:,None]
    cols=[np.where(g==i)[0] for i in range(10)]
    for j in range(t):
        use=np.zeros_like(dry,dtype=bool)
        if j:
            for i,loc in enumerate(cols):
                if not len(loc):continue
                val=dry[:,loc]
                if i==0:q=val==1
                elif i==1:q=(val>=1)&(val<=2)
                elif i==2:q=val%2==1
                elif i==3:q=val>=2
                elif i==4:q=val>=3
                elif i==5:q=val>0
                elif i==6:q=val%4>0
                elif i==7:q=(val>1)|((val==1)&~b.anchorwin[:,j-1,None])
                elif i==8:q=(val>0)&(b.r[:,j-1,1,None]==0)
                else:q=(val>=2)&(val<=3)
                use[:,loc]=q
        idx=np.where(use,z,a)
        grade=h[by,j,idx]
        result[:,j]=grade;pick[:,j]=idx
        dry=(dry+1)*(grade==0)
    return result,pick
