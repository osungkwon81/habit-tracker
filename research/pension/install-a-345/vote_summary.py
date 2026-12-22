from input import *
from metrics import group
from collections import Counter
from panels import dist
def aggregate():
    trials=int(rows('votes-progress.csv')[-1]['seeds'])
    assert trials>0
    source=rows('votes-first.csv')
    assert len(source)==344*4
    reps={}
    for mode in range(4):
        z={int(row['round']):[row['set'+str(j)].zfill(6) for j in (1,2,3,4)] for row in source if int(row['mode'])==mode}
        reps[mode]=group(wins(),z)
    hist=[[Counter() for i in range(48)] for m in range(4)]
    diff=[[Counter() for i in range(24)] for m in range(4)]
    with open('votes.csv') as f,open('sensitivity.csv') as earlier:
        next(f);next(earlier)
        paired=0
        for i in range(trials):
            for mode in range(4):
                seed,m,*y=map(int,next(f).split(','))
                assert len(y)==48 and m==mode and seed==20261218345001+i*10000019
                if i==0:assert sum((reps[m][k][z]['cum'] for z in ('all','later') for k in ('2','4')),[])==y[:24]
                if m==0:
                    base=y[:24]
                    line=next(earlier,'')
                    if line:
                        a,b,c,*ref=map(int,line.split(','))
                        assert [a,b,c]==[seed,64,0] and ref==base
                        for j in range(8):next(earlier)
                        paired+=1
                for x,j in enumerate([0,1,6,7]):assert sum(y[24+x::4])==y[j] and y[44+x]==y[12+j]
                for stat,t in zip(hist[m],y):stat[t]+=1
                for stat,t,u in zip(diff[m],y,base):stat[t-u]+=1
        assert not f.read()
    scores=[[dist(stat) for stat in model] for model in hist]
    variation=[[dict(avg=dist(s)['avg'],better=sum(count for j,count in s.items() if j>0),equal=s[0]) for s in model] for model in diff]
    print(trials,'seeds, rechecked',paired)
    for k,v in enumerate(scores):
        print(k,[[round(x['avg'],4) for x in v[j:j+6]] for j in [0,6,18]],'better',*[round(variation[k][i]['better']/trials,3) for i in (6,7)])
    save('vote-stats.json',dict(total=trials,checked=paired,metrics=scores,delta=variation,reps=reps,finished=utc()))
if __name__=='__main__':aggregate()
