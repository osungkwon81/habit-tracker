from engine import *
def design():
    hands=[(direction,keep,target,style) for direction in [0,1] for keep in (2,3,5) for target in (178,194,204,218,234,250) for style in range(4)]
    rules=[(f'E-{a:03}-{b:03}-{k:02}',a,b,k) for a in range(72) for b in range(72,144) for k in (1,2,3,5,6,7,8,10,12,20,21,22)]
    return dict(name='공유 번호와 공유 번호쌍의 효과 분리',goal='이전 구간에서 고정 20장과 공유하는 번호 수를 204로 목표한 설정이 기본 원본에서 연속 쌍을 늘렸다. 178~250의 여섯 목표에서 번호쌍 중복을 늘리거나 줄이고 W와 S를 섞어 2, 3, 5장까지 유지한다. 직전 당첨·미적중 외에 두 부모의 과거 성적도 전환에 쓴다.',sources=['spectrum','spectrum.cpp'],hands=hands,rules=rules,style=['내부 중복 억제','고정 방식과의 쌍과 3개 일치 억제','번호쌍 공유 선호, 3개 일치 억제','전체 사용 번호 확대'],flags=['최근 6회 S가 더 자주 당첨','직전 2회 모두 고정 방식 미당첨','최근 10회 W보다 S의 4등 이상이 적음'])
def build(b,d,who):
    x=np.empty(b.shape,np.dtype([('p','u8',10),('q','u8',10),('base','u8',20),('salt','u8'),('pool','u8',(244,10))]))
    x['p']=b.fcard;x['q']=b.scard;x['base']=b.anchor;x['salt']=b.salt^np.uint64(0xD38BC3BEC1B7EA51);x['pool']=b.g
    data=subprocess.check_output(['./spectrum'],input=x.tobytes())
    q=np.frombuffer(data,'u8').reshape(*b.shape,len(d['hands']),10)
    f={20:roll(b.ref[:,:,2]>0,6)>roll(b.ref[:,:,1]>0,6),21:(roll(b.anchorwin,2)==0)&(b.taxis>=2),22:roll(b.ref[:,:,2]>=2,10)<roll(b.ref[:,:,1]>=2,10)}
    return [q[:,:,j] for j in range(len(d['hands']))],f
