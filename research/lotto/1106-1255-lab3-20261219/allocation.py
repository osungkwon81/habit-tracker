from metrics import *
from functools import lru_cache
from math import comb
record=np.loadtxt(out/'conditional.txt',dtype='i8').reshape(2,7,7)
rates=record[:,:,3]/record[:,:,2]
assert np.array_equal(record[:,:,3].sum(1),[1873800,1875065])
assert np.all(record[:,:,4:].sum(1)==np.array([113500,2350,10]))
r=np.loadtxt("draws.tsv",dtype=int)
y=np.zeros((1256,45),dtype=int)
y[np.arange(1,1256)[:,None],r[:,1:7]-1]=1
model=np.fromfile('signals.bin','<i4').reshape(751,24,45)
def ranking(c,t):
    if c>=2000:
        no=c-2000;assert no%6<2
        return model[t-505,no//12]*(-1 if (no//6)%2 else 1),int(no%6==0)
    assert c//100 in (12,13)
    a=c%100
    w=[24,52,104,312][a%4]
    h=y[t-w:t][::-1]
    gap=np.where(h.sum(0)>0,np.argmax(h,0)+1,w+1)
    z=h.sum(0);d=4*h[:w//4].sum(0)-z
    return [z,-z,d,-d,-abs(gap-7),abs(gap-7)][a//4],int(c//100==13)
@lru_cache(maxsize=None)
def mass(n,k,m,g):
    v=np.zeros(7)
    for i in range(max(0,m-n+k),min(k,m)+1):
        v[i+g]=comb(k,i)*comb(n-k,m-i)/comb(n,m)
    assert abs(v.sum()-1)<1e-10
    return v
def law(c,t):
    vals,layout=ranking(c,t)
    boundary=sorted(vals)[-15]
    main=vals>boundary;tie=vals==boundary
    prior=mass(int(tie.sum()),int(y[t,tie].sum()),15-int(main.sum()),int(y[t,main].sum()))
    return prior@rates[layout],prior@np.arange(7)
samples=[1217,1312,2037,2090,2109,2162,2228,2264,1311,2018,2282,1304]
rows=[]
for c in samples:
    z=np.asarray([law(c,t) for t in range(505,1256)])
    roll=[]
    for a,b in [(505,654),(655,804),(805,954),(955,1104),(1106,1155),(1156,1205),(1206,1255),(1156,1255),(1106,1255),(505,954)]:
        rate,weighted=z[a-505:b-504].mean(0)
        rows.append([c,classes(c),names[c],a,b,rate,weighted])
        roll.append(round(rate*100,2))
    print(c,roll,flush=True)
table(out/'번호배치민감도.csv',['번호','구분','방식','시작','끝','해당 과거 정답 고정 후 번호 배치 평균','반복 사용한 15개 번호 중 본번호 수 평균'],rows)
