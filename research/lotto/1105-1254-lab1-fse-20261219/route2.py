from sources import *
def design():
    groups=[[28,1],[28,5],[29,11],[29,22],[13,1],[5,1],[12,24],[16,20]]
    hands=[(i,n,m) for i in range(8) for n in (1,3,4,6,7,9) for m in range(4)]
    rules=[(f'H-{x:03}-{y:03}-{z:02}',x,y,z) for x in range(96) for y in range(96,192) for z in (5,6,13,1,2,10)]
    return dict(name='F 일부 유지와 S·E 낱장 결합',goal='첫 구간의 미당첨 직후 회복 부족을 검토한다. 한 묶음을 모두 바꾸지 않고 F와 S 또는 E의 게임을 함께 뽑는다. 미당첨 뒤에는 E와 S를 함께 쓰는 경로에 무게를 둔다. 목표 비율과 가장 가까운 합법 조합을 고른다.',groups=groups,hands=hands,rules=rules,style=['번호 범위','다른 방식과의 번호 공유','공유량 135 부근','고정 난수'],sources=[str(wsdir/'splice'),str(wsdir/'splice.cpp')])
def build(b,d,who=None):
    use=range(8) if who is None else sorted({d['hands'][k][0] for t in who for k in d['rules'][t][1:3]})
    cards=[None]*len(d['hands'])
    dt=np.dtype([('x','u8',10),('y','u8',10),('fixed','u8',20),('seed','u8')])
    src=np.empty(b.shape,dt);src['fixed']=b.fixed
    for i in use:
        a,c=d['groups'][i]
        src['x']=b.cards[:,:,a];src['y']=b.cards[:,:,c]
        src['seed']=b.noise^np.uint64(0xB3370257DA800911+i)
        r=subprocess.check_output([str(wsdir/'splice')],input=src.tobytes())
        data=np.frombuffer(r,'u8').reshape(*b.shape,24,10)
        for e in range(24):cards[i*24+e]=data[:,:,e]
    return cards,{}
