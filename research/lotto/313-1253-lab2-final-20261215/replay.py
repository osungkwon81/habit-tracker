from run import *
from math import comb,prod
from collections import Counter
def shuffle(v,s):
    def number(n):
        nonlocal s
        mask=2**64-1
        while True:
            s=(s+0x9e3779b97f4a7c15)&mask
            v=s
            for b,m in [(30,0xbf58476d1ce4e5b9),(27,0x94d049bb133111eb)]:v=(v^(v>>b))*m&mask
            v^=v>>31
            if v>=2**64%n:return v%n
    for j in reversed(range(1,len(v))):
        k=number(j+1);v[j],v[k]=v[k],v[j]
def rank_before(index):
    c=Counter(db[index-16:index,1:7].flatten())
    b=Counter(db[index-52:index-16,1:7].flatten())
    tie=np.random.Generator(np.random.PCG64(0x54494533000000+index)).random(90)[45:]
    order=sorted(range(1,46),key=lambda n:(4*b[n]-9*c[n],tie[n-1]))
    return {v:i//15 for i,v in enumerate(order)}
def composition(ranking,game):
    return tuple(sum(ranking[n]==i for n in game) for i in range(3))
def preference(t):
    hits=Counter(composition(rank_before(x),db[x,1:7]) for x in range(t-52,t))
    def score(layout):
        ways=Counter({layout:1})
        for i,pick in enumerate(layout):
            for j in range(3):
                this=list(layout);this[i]-=1;this[j]+=1
                ways[tuple(this)]+=pick*(15-layout[j])
        assert sum(ways.values())==235
        return round(sum(total*ways[v]/prod(comb(15,b) for b in v) for v,total in hits.items())/104,14)
    cells=[(a,b,6-a-b) for a in range(7) for b in range(7-a)]
    return sorted(cells,key=lambda v:-score(v))
def play(p,r):
    seed=(0x4449524543543235+p*0x1D2BA63)^(r*1000003)
    perm=list(range(1,46))
    shuffle(perm,seed^0x52494e4731323030)
    games=[]
    for row in Path('R5.tsv').read_text().splitlines():
        root,n=map(int,row.split())
        pos=[i for i in range(45) if (root>>i)&1]
        for k in range(n):
            games.append(frozenset(perm[(a-k)%45] for a in pos))
    assert len(set(games))==12000
    shuffle(games,seed^0x52454c4159535432)
    rank=rank_before(r-1);pref=preference(r-1)
    games.sort(key=lambda game:pref.index(composition(rank,game)))
    line=[];used=Counter()
    for goal in [0,0,0,1,1,2,2,3,3,3]:
        def loss(ticket):
            return abs(sum(x in used for x in ticket)-goal)+8*sum(used[x]>=2 for x in ticket)
        take=min((g for g in games if all(len(g&h)<=1 for h in line)),key=loss)
        line.append(take);used.update(take)
    return [sum(1<<(n-1) for n in g) for g in line]
def validate(work,events):
    original=subprocess.check_output([work/'replay',work],text=True,input=''.join(f'{p} {r}\n' for p,r in events)).splitlines()
    checks=[]
    for (p,r),q in zip(events,original,strict=True):
        mask=play(p,r)
        assert mask==list(map(int,q.split()))
        w=int(balls[r-1,:6].sum())
        slot=mask.index(w)+1 if w in mask else 0
        assert int(slot>0)==load(p)['grades'][r-1001,1,4]
        checks.append(dict(panel=p,draw=r,firstSlot=slot,digest=hashlib.sha256(np.array(mask,dtype='<u8').tobytes()).hexdigest()))
    return checks
if __name__=='__main__':
    v=validate(Path(sys.argv[1]),[(301,1234),(13,1001),(37,1253)])
    print([(t['panel'],t['draw'],t['firstSlot']) for t in v])
    save('replay.json',v)
