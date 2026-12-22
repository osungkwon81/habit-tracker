from itertools import product,combinations
from pathlib import Path
import csv,json,collections
from inputs import sha

alpha='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdef'
def fixed():
    for n in range(4):yield 0,0,0,0,0,0,alpha[n]*5
    for values in product(range(4),repeat=4):
        if len(set(values))>1:yield 1,3,0,0,0,0,''.join(alpha[n]*5 for n in values)
    for values in product(range(4),repeat=5):
        if len(set(values))>1:yield 2,0,0,0,0,0,''.join(alpha[n] for n in values)
    masks=set()
    for a,b in product(range(32),repeat=2):
        for p in range(1,5):
            if a!=b:masks.add(alpha[a]*p+alpha[b]*(5-p))
    for x,y in combinations(range(1,5),2):
        for a,b,c in product([0,1,2,3,4,8,9,16,17,28],repeat=3):
            if a!=b and b!=c:masks.add(alpha[a]*x+alpha[b]*(y-x)+alpha[c]*(5-y))
    for val in sorted(masks):
        if set(val)-set('ABCD'):yield 3,0,0,0,0,0,val
    for a,b,c,d,t in product(range(1,7),range(1,5),range(1,5),range(1,5),range(4)):
        yield 4,a,b,c,d,t,'-'
    for op,spare,threshold,cut in product(range(1,20),[0,1,2,3,4,8],range(1,4),range(1,6)):
        if op!=spare:yield 5,op,spare,threshold,cut,0,'-'
    for family in [6,9]:
        for ctx,window,target,strength,margin in product(range(8),range(3),range(3),[1,8,32,96],[0,5,15,30,60]):
            yield family,ctx,window,target,strength,margin,'-'
    for gate,candidate in product(range(1,36),range(1,32)):
        for mask in [1,3,7,15,31,30,28,24,16,21,10]:
            yield 7,gate,candidate,mask,0,0,'-'
    for a,b,c in product(range(20,32),[0,1,2,3,4,8,9,16,17,18,19,20,23,28,30],range(1,31)):
        if a!=b:yield 8,a,b,c,0,0,'-'
    for op,a,b,c in product(range(1,32),range(1,5),[1,2,3],range(6)):
        yield 13,op,a,b,c,0,'-'
    group=set()
    for x in [0,1,2,3,4,8,9,16,17,23,27,28,30]:
        for y in [0,1,2,3]:
            for n in [1,2,3,5]:
                group.add(alpha[x]*n+alpha[y]*(5-n))
    for x,y in product(sorted(group),repeat=2):
        if x!=y:yield 14,1,0,0,0,0,x+y
    for gate,prefix,op in product(range(36),range(2,6),range(13)):
        yield 15,gate,prefix,op,0,0,'-'
def boot():
    with open('beam.csv') as inp:
        for row in csv.DictReader(inp):
            yield 10+int(row['arm']),int(row['layout']),int(row['guard']),int(row['objective']),int(row['rank']),int(row['step']),row['path']
def build(which):
    generators={'fixed':fixed,'boot':boot}
    counts=collections.Counter()
    with open(which+'.lst','x') as out:
        for f,a,b,c,d,e,m in generators[which]():
            i=810000000+f*1000000+counts[f]
            counts[f]+=1
            assert counts[f]<1000000
            print(i,f,a,b,c,d,e,m,file=out)
    print(which,sum(counts.values()),dict(sorted(counts.items())),sha(which+'.lst'))
if __name__=='__main__':build('fixed')
