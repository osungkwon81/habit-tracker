from engine import *
def design():
    hands=[(block,keep,mode) for block in [0,1] for keep in [2,4,6,8] for mode in range(12)]
    rules=[(f'D-{a:02}-{c:02}-{k:02}',a,c,k) for a in range(48) for c in range(48,96) for k in [1,2,3,4,5,6,7,8,12,13]]
    return dict(name='부모 일부 유지와 원본 내 교체',goal='세 번째 묶음도 첫 100회에서 기존 연속 쌍보다 낮아 부모 20장 밖으로 탐색을 넓힌다. W·S에서 2, 4, 6, 8장을 우선 유지하고 같은 원본의 나머지 후보로 보완한다. 고정 20장과 번호 하나를 공유하는 수와 쌍 중복을 따로 조절한다. 교체가 불가능하면 원래 부모 묶음을 사용한다.',hands=hands,rules=rules,sources=['restore','restore.cpp'],target=[120,136,148,160,172,188,204,160,175,190,165,150])
def build(b,d,who):
    dt=np.dtype([('f','u8',10),('s','u8',10),('anchor','u8',20),('seed','u8'),('all','u8',(244,10))])
    x=np.empty(b.shape,dt)
    x['f']=b.fcard;x['s']=b.scard;x['anchor']=b.anchor
    x['seed']=b.salt^np.uint64(0x4BCF5AD857AC7525)
    x['all']=b.g
    raw=subprocess.check_output(['./restore'],input=x.tobytes())
    y=np.frombuffer(raw,'u8').reshape(*b.shape,len(d['hands']),10)
    return [y[:,:,k] for k in range(len(d['hands']))],{}
