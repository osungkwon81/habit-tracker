from baseutil import *
from math import comb
from itertools import combinations_with_replacement
from collections import defaultdict
def choose(n,k):
    return 0 if n<k or k<0 else comb(n,k)
def solve():
    M=comb(45,6);one=sum(comb(6,k)*comb(39,6-k) for k in range(3,7))
    dist=np.loadtxt(out/'multiplicity.tsv',dtype=np.int64)[:,1]
    assert sum(dist)==M and sum(i*x for i,x in enumerate(dist))==10*one
    target=int(M-dist[0])
    L=10*one-target
    assert L==66235 and target==1875065
    assert 9*one<target
    pair=[]
    for c in range(7):
        v=sum(choose(c,i)*choose(6-c,j)*choose(6-c,k)*choose(33+c,6-i-j-k)
              for i in range(c+1) for j in range(7-c) for k in range(7-c) if i+j>=3 and i+k>=3)
        pair.append(v)
    assert pair==list(map(int,Path('triple_space.log').read_text().splitlines()[0].split()))
    # Intersecting sets split all balls into eight regions. Choose six with a dynamic program.
    enum={tuple(map(int,row[:4])):int(row[4]) for row in np.loadtxt(out/'triple-space.tsv',dtype=int)}
    maxima={};rows=[]
    for a,b,c in combinations_with_replacement(range(4),3):
        if b>2:continue
        vals=[]
        for h in range(a+1):
            sizes=[45-18+a+b+c-h,6-a-b+h,6-a-c+h,a-h,6-b-c+h,b-h,c-h,h]
            assert sum(sizes)==45 and min(sizes)>=0
            d={(0,0,0,0):1}
            for subset,n in enumerate(sizes):
                g=defaultdict(int)
                for (taken,x,y,z),weight in d.items():
                    for i in range(min(n,6-taken)+1):
                        g[taken+i,x+i*(subset&1),y+i*((subset>>1)&1),z+i*((subset>>2)&1)]+=weight*comb(n,i)
                d=g
            count=sum(v for (t,x,y,z),v in d.items() if t==6 and min(x,y,z)>=3)
            assert sum(v for (t,*rest),v in d.items() if t==6)==M
            assert count==enum[a,b,c,h]
            rows.append([a,b,c,h,count]);vals.append(count)
        maxima[a,b,c]=max(vals)
    assert len(enum)==len(rows)
    # For m positive games on the draw the loss is m-1, and the slack is C(m-1,3).
    for m in range(11):
        assert max(0,m-1)==comb(m,2)-comb(m,3)+choose(m-1,3)
    assert pair[5]>L and pair[4]+2*pair[1]>L and 2*pair[3]+pair[1]>L
    assert 3*4<15 and 5*pair[2]>L and pair[3]+3*pair[2]>L
    for (a,b,c),v in maxima.items():
        if c==3:limit=4430 if (a,b)==(2,2) else 1370
        elif c==2:
            n=(a,b,c).count(2)
            limit=n*(758 if n==3 else 368)
        elif a==1:limit=3*22
        else:limit=0
        assert v<=limit
    budgets=[0,8*22,3*758+5*368,2*4430+6*1370]
    net=[pair[i]-pair[0]-budgets[i] for i in range(4)]
    assert net==[0,3124,9386,13990]
    assert net[2]>=3*net[1] and net[3]>=4*net[1]
    assert 45*pair[0]+16*net[1]>L
    # Delete an endpoint of minimum positive degree d. At most C(d,2) triangles use it.
    triangles=[0]
    for i in range(1,16):
        branch={d:triangles[i-d]+comb(d,2) for d in range(1,10) if comb(d+1,2)<=i}
        triangles.append(max(branch.values()))
    assert triangles[-1]==20 and [k for k,v in branch.items() if v==20]==[5]
    base=30*pair[0]+15*pair[1]
    assert base-19*maxima[1,1,1]>L and base-20*maxima[1,1,1]+comb(6,4)==L
    assert sum(comb(k,2)*v for k,v in enumerate(dist))==base
    assert sum(comb(k,3)*v for k,v in enumerate(dist))==20*64
    table(out/'세게임동시당첨.csv',['공통 번호 수 AB','공통 번호 수 AC','공통 번호 수 BC','세 게임 공통 번호 수','세 게임이 모두 5등 이상인 추첨 조합 수'],rows)
    save(out/'상한검산.json',dict(time=now(),pair=pair,three={str(k):v for k,v in maxima.items()},types=len(enum),net=net,limits=triangles,branches=branch,loss=L,space=M,target=target,verified=target/M,inputs={s:digest(s) for s in ['ceiling.py','triple_space.cpp','result/triple-space.tsv','result/multiplicity.tsv']}))
    print('upper bound',target,100*target/M,'types',len(enum),net,triangles,branch)
    print(maxima)
if __name__=='__main__':solve()
