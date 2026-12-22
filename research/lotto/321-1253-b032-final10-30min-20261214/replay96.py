from metrics10 import *
from hybrid import cost
def check(seed,group,history,expected):
    u=(1<<64)-1
    state=int(seed)^0x4356524d43514232
    def rng(n):
        nonlocal state
        while True:
            state=(state+0x9e3779b97f4a7c15)&u
            v=state
            v=((v^(v>>30))*0xbf58476d1ce4e5b9)&u
            v=((v^(v>>27))*0x94d049bb133111eb)&u
            v=v^(v>>31)
            if v>=(1<<64)%n:return v%n
    def numbers(mask):
        return [i for i in range(45) if int(mask)&(1<<i)]
    games=[numbers(m) for m in group]
    for k in range(512):
        s=set()
        while len(s)<6:s.add(rng(45))
    for k in range(1024):
        if k<512:rng(260)
        else:rng(156)
        for j in range(3):rng(39-j);rng(6-j)
    draws=[]
    for k in range(512):
        s=set()
        while len(s)<6:s.add(games[rng(260)][rng(6)])
        draws.append(sum(1<<i for i in s))
    tests=np.bitwise_count(group[:,None]&np.array(draws,dtype='u8')[None,:])>=3
    together=cost[np.bitwise_count(group[:,None]&group[None,:])]
    eligible=np.ones(512,dtype=bool)
    chosen=[]
    for step in range(10):
        objective=together[:,chosen].sum(axis=1)-3000*tests[:,eligible].sum(axis=1)
        objective[chosen]=10**9
        pick=int(objective.argmin())
        chosen.append(pick)
        eligible&=~tests[pick]
    assert chosen==expected[1].tolist()
    hist=np.bitwise_count(group[:,None]&history[-16:][None,:])>=3
    selected=[]
    for step in range(10):
        objective=together[:,selected].sum(axis=1)-9000*hist.sum(axis=1)
        objective[selected]=10**9
        pick=int(objective.argmin())
        selected.append(pick)
        hist[:,hist[pick].copy()]=False
    assert selected==expected[0].tolist()
if __name__=='__main__':
    for p in range(2,31,4):
        d=load_chunk(f'p{p}')
        seeds=np.load(HERE/f'p{p}-pool.npz')['seed']
        for i in range(4):
            j=i*253+((p+i)*71)%253
            check(seeds[j],d['group'][j],WIN[:d['rounds'][j]-1],d['idx'][j,[68,96]])
    writej('replayed.json',dict(matchedSelectors=[68,96],batchesEach=32))
    print('Independent code matched all 64 ordered lists')
