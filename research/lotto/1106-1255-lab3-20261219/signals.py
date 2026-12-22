from baseutil import *
freq=[4,8,16,32,52,104,156]
windows=[24,52,104,312]
first=505
models=['출현 빈도','번호쌍과 연속 출현','미출현 기간','통합 회귀','번호별 보정','유사 구간']
styles=['6게임 교차','두 세트 분리','21개 안에서 생성','직접 추출','대표 2개 고정','8개 중 선발']
def desc(id):
    x=id-2000;style=x%6;rev=x//6%2;wind=x//12%4;model=x//48
    return f'{models[model]} {windows[wind]}회 '+('역순' if rev else '정순')+' '+styles[style]
def features(y): # newest draw is the last row, all inputs precede the forecast
    past=y[-156:][::-1]
    assert len(past)==156
    a=np.stack([past[:k].sum(0) for k in freq],1)
    lag=np.argmax(past,0)+1
    lag=np.where(past.sum(0)==0,157,lag)
    b=np.column_stack([lag,np.minimum(15,lag),np.log(lag),abs(lag-7),lag==1,lag==2,(lag>=4)&(lag<=9),lag>14,lag>26,past[0],past[1]])
    p=[]
    for n in (24,52,104,156):
        # Weight the successors of draws that look like the most recent one.
        co=past[1:n]@past[0]
        p.extend([co@past[:n-1],(co**2)@past[:n-1],co@past[1:n],(co>=2)@past[1:n]])
    c=np.stack(p,axis=1)
    return a,c,b
def zscore(v):
    return (v-v.mean(axis=0,keepdims=True))/np.maximum(1e-8,v.std(axis=0,keepdims=True))
def score(x,y,t):
    yy=y[t-312:t]-6/45
    assert yy.shape==(312,45)
    series=[]
    for m in range(4):
        d=x[m][t-312:t+1]
        d=d-d.mean(1,keepdims=True)
        h=1/np.maximum(1e-7,d[:-1].std((0,1)))
        d=d*h
        cov=np.einsum('tni,tnj->tij',d[:-1],d[:-1])
        gradient=np.einsum('tni,tn->ti',d[:-1],yy)
        for w in windows:
            g=cov[-w:].sum(0);v=gradient[-w:].sum(0)
            coeff=np.linalg.solve(g+np.eye(len(g))*w*8,v)
            series.append(zscore(d[-1]@coeff))
    for w in windows:
        # Per-number effects shrink toward zero.
        d=x[0][t-w:t+1,:,2]-16*6/45
        per=(d[:-1]*yy[-w:]).sum(0)/((d[:-1]**2).sum(0)+w)
        series.append(zscore(per*d[-1]+yy[-w:].mean(0)*0.5))
    for w in windows:
        v=x[0][t-w:t+1,:,1:5]
        dist=np.mean(((v[:-1]-v[-1])**2)/np.array([8,16,32,52]),(1,2))
        mass=np.exp(-dist*10)
        series.append(zscore(mass@yy[-w:]))
    assert len(series)==24
    return np.round(np.array(series)*1e6).astype('<i4')
def history(limit):
    raw=np.loadtxt('draws.tsv',dtype=int)[:limit]
    assert np.array_equal(raw[:,0],np.arange(1,limit+1))
    y=np.zeros((limit+1,45))
    y[np.arange(1,limit+1)[:,None],raw[:,1:7]-1]=1
    assert np.all(y[1:].sum(1)==6)
    return y
def transform(y):
    a,c,b=[np.array(a) for a in zip(*(features(y[:t]) for t in range(157,len(y)+1)))]
    return [np.pad(q,((157,0),(0,0),(0,0))) for q in [a,c,b,np.concatenate([a,c,b],2)]]
if __name__=='__main__':
    y=history(1254)
    x=transform(y)
    v=np.stack([score(x,y,t) for t in range(first,1256)])
    for t in [505,955,1106,1206,1255]:
        short=history(t-1)
        assert np.array_equal(score(transform(short),short,t),v[t-first])
    assert v.shape==(751,24,45)
    with open('signals.bin','xb') as f:v.tofile(f)
    print('past-only check',now(),v.shape,digest('signals.bin'),flush=True)
