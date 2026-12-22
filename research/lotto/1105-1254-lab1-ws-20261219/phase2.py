from engine import *
def design():
    f=[('F',target,bias,cap) for target in [116,122,128,134,140,148,160] for bias,cap in [(30,6000),(12,13000),(5,24000),(20,60000)]]
    s=[('S',target,bias,cap) for target in [120,126,132,138,144,150,160] for bias,cap in [(0,4800),(0,12200),(0,24500),(0,49000),(5,91000),(12,125000)]]
    actions=[1,2,3,4,5,6,7,8,10,12,20,21,22,23,24,25]
    rules=[(f'B-{j:02}-{k:02}-{t:02}',j,k,t) for j in range(len(f)) for k in range(len(f),len(f)+len(s)) for t in actions]
    return dict(name='고정 두 방식과의 번호 공유량 조절',goal='앞 100회에서 다른 두 방식의 회차별 성적과 두 후보의 음의 상관이 강했다. 고정 20게임과 평균적으로 몇 개의 번호를 공유하는지 미리 정하고, 교환 점수와 합산 손실 허용량을 다르게 준다. 전환은 당첨 상태와 직전 고정 방식의 흐름, 고정 20게임의 번호 편중 등으로 구분한다.',hands=f+s,rules=rules,extraGates=['앞 5회 고정 적중 2회 이상','앞 12회 고정 적중 5회 미만','앞 8회 중 두 부모가 모두 당첨된 기록 있음','직전 두 부모 중 하나만 적중','고정 20장에 쓰지 않은 숫자 3개 이상','고정 20장에 7회 이상 들어간 숫자 있음'])
def build(b,d,who):
    use=range(len(d['hands'])) if who is None else set(c for i in who for c in d['rules'][i][1:3])
    count=np.zeros(b.shape+(45,),dtype='u1')
    share=np.zeros_like(b.a)
    for k in range(45):
        count[:,:,k]=((b.anchor&(1<<k))!=0).sum(-1)
        share+=((b.g&(1<<k))!=0).sum(-1,dtype='i4')*count[:,:,k,None]
    flags={20:roll(b.anchorwin,5)>=2,21:roll(b.anchorwin,12)<5,22:roll((b.fgrade>0)&(b.sgrade>0),8)>0,23:shift((b.fgrade>0)^(b.sgrade>0)),24:(count==0).sum(-1)>=3,25:count.max(-1)>=7}
    cards=[]
    for i,(kind,goal,bias,cap) in enumerate(d['hands']):
        if i not in use:cards.append(None);continue
        first,stop=(100,148) if kind=='F' else (0,244)
        box=slice(first,stop)
        rel=b.j[:,:,box]-b.j[:,:,:1]
        # First minimize any breach of the joint floor, then match exposure and apply W or S priority.
        breach=np.minimum(0,rel+cap)
        keep=breach==breach.max(2,keepdims=True)
        diff=np.abs(share[:,:,box]-goal)
        value=10*b.a[:,:,box]+bias*rel-330000*diff
        opt=first+best(np.where(keep,value,-2000000000),b.j[:,:,box])
        cards.append(b.cards(opt))
    return cards,flags
