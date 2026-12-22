from engine import *
def design():
    hands=[(line,amt,mode) for line in range(4) for amt in (1,3,4,6,7,9) for mode in range(4)]
    a=[j for j,x in enumerate(hands) if x[1]<5]
    c=[j for j,x in enumerate(hands) if x[1]>5]
    rules=[(f'C-{i:02}-{j:02}-{h:02}',i,j,h) for i in a for j in c for h in [1,2,3,5,7,8,10,12,13]]
    return dict(name='두 부모의 낱장 직접 교환',goal='한 묶음을 통째로 전환하는 대신 W의 평소 10장과 S의 10장으로 가능한 10장 조합을 만든다. 장수 비율을 달리하고 번호 겹침을 1개 이내로 유지한다. 희망 장수를 만들 수 없으면 가능한 가까운 장수를 쓴다.',hands=hands,rules=rules,sources=['splice.cpp','splice'],modes=['사용 번호 최대화','고정 20게임과의 번호 공유 최대화','공유량 135 근처','고정 난수 편향'],lines=['F와 S','F와 공유량 증가 S','공유량 증가 F와 S','공유량 증가 F와 공유량 증가 S'])
def build(b,d,who):
    lines=range(4) if who is None else {d['hands'][z][0] for i in who for z in d['rules'][i][1:3]}
    dt=np.dtype([('f','u8',10),('s','u8',10),('a','u8',20),('seed','u8')])
    x=np.empty(b.shape,dt)
    x['a']=b.anchor
    extra=np.zeros_like(b.j)
    g=b.g
    if any(j>0 for j in lines):
        for bit in range(45):
            count=((b.anchor&(1<<bit))!=0).sum(2)
            extra+=((g&(1<<bit))!=0).sum(-1,dtype='i4')*count[:,:,None].astype('i4')
        def high(lo,hi,weight,limit):
            sel=slice(lo,hi)
            delta=b.j[:,:,sel]-b.j[:,:,:1]
            loss=np.minimum(delta+limit,0)
            value=10*b.a[:,:,sel]+weight*delta+extra[:,:,sel]*260000
            return b.cards(lo+best(np.where(loss==loss.max(2,keepdims=True),value,-200000000),delta+N))
        f=high(100,148,15,60000);s=high(0,244,0,74000)
    result=[None]*len(d['hands'])
    for j in sorted(lines):
        x['f']=b.fcard if j<2 else f;x['s']=b.scard if j%2==0 else s
        x['seed']=b.salt^np.uint64(0x35AF61C4905C8E61+j)
        raw=subprocess.check_output(['./splice'],input=x.tobytes())
        mask=np.frombuffer(raw,'u8').reshape(*b.shape,24,10)
        for p in range(24):result[j*24+p]=mask[:,:,p]
    return result,{}
