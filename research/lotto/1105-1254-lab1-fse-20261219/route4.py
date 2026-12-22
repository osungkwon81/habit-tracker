from sources import *
def design():
    groups=[[28,1,5],[29,1,11],[28,20,12],[29,24,5],[13,1,5],[29,18,13],[28,1,16],[29,22,12]]
    hands=[(g,m,j) for g in range(8) for m in range(6) for j in range(4)]
    rules=[(f'J-{x:03}-{y:03}-{z:02}',x,y,z) for x in range(96) for y in range(96,192) for z in (5,6,13,1,2,10,7,8)]
    return dict(name='F·S·E 낱장 투표와 10게임 재조립',goal='세 방식에서 각 10게임을 가져온다. 공통 번호를 지지하거나 덜 겹치는 게임을 우선하며 고정된 20게임과의 공유, 직전 추첨 번호 중복도도 바꾼다. 게임끼리 공통 번호가 1개 이하인 10게임을 구성한다. 부족하면 점수 합계가 가장 높은 부모 묶음으로 돌아간다.',groups=groups,hands=hands,rules=rules,priority=['공통 번호와 번호쌍','세 방식의 중복 억제','고정 게임과 번호쌍 공유','고정 게임과 번호쌍 중복 억제','직전 번호 1개 근처','직전 번호 전부 피하기'],bias=['동등','F 우선','S 우선','E 우선'])
def mix(b,d,g,local):
    slots=d['groups'][g]
    fields=b.cards[:,:,slots].reshape(-1,30)
    n=len(fields);id0=np.arange(n)
    last=np.broadcast_to(shift(b.win[None,:,0]),b.shape).ravel()
    fixed=b.fixed.reshape(n,20)
    pair=np.bitwise_count(fields[:,:,None]&fields[:,None,:]).astype('i2')
    vs=np.bitwise_count(fields[:,:,None]&fixed[:,None,:]).astype('i2')
    count=pair.sum(2,dtype='i4')
    duel=(pair*(pair-1)//2).sum(2,dtype='i4')
    same=vs.sum(2,dtype='i4')
    common=(vs*(vs-1)//2).sum(2,dtype='i4')
    after=np.bitwise_count(fields&last[:,None]).astype('i4')
    values=[count+2*duel,-count-2*duel,same+4*common,-same-4*common,-6*abs(after-1)+duel,-7*after+count]
    index=np.arange(30)
    bit=np.left_shift(np.uint32(1),index.astype('u4'))
    conflict=((pair>1)*bit).sum(2,dtype='u4')
    out={}
    # Cyclic preference is fixed by the seed and pre-draw ticket identity.
    z=(fields^b.noise.reshape(n,1))*np.uint64(0xC2B2AE3D27D4EB4F)
    salt=((z^(z>>23))%np.uint64(211)).astype('i4')
    for i in local:
        _,m,j=d['hands'][i]
        score=(values[m]+(index//10==j-1)*7)*256+salt
        score=score.astype('i4')
        parent=np.argmax(score.reshape(n,3,10).sum(-1),1)
        candidate=np.empty((n,10),'u8')
        valid=np.ones(n,dtype=bool)
        blocked=np.zeros(n,'u4')
        for a in range(10):
            if a:score[(blocked[:,None]&bit)!=0]=-10000000
            selected=score.argmax(1)
            valid&=score[id0,selected]>-10000000
            candidate[:,a]=fields[id0,selected]
            blocked|=conflict[id0,selected]
        bad=~valid
        candidate[bad]=fields.reshape(n,3,10)[bad,parent[bad]]
        out[i]=candidate.reshape(*b.shape,10)
    return out
def build(b,d,who=None):
    use=list(range(len(d['hands']))) if who is None else sorted({ix for j in who for ix in d['rules'][j][1:3]})
    cards=[None]*len(d['hands'])
    for k in range(len(d['groups'])):
        local=[i for i in use if d['hands'][i][0]==k]
        if local:
            for i,v in mix(b,d,k,local).items():cards[i]=v
    return cards,{}
