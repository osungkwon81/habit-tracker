from sources import *
def design():
    groups=[[28,5,1,11,12],[28,1,14,16,4],[28,5,13,20,23,6],[28,18,21,24,5,15],[13,1,5,12,16],[13,18,20,1,5,14],[13,5,16,23,25,26],[13,1,12,11,17,22,28]]
    hands=[(g,t,v,base) for g in range(8) for t in (6,16,32,64) for v in range(3) for base in (0,4)]
    rules=[(f'G-{x:03}-{y:03}-{z:02}',x,y,z) for x in range(96) for y in range(96,192) for z in (5,6,13,1,2,10)]
    return dict(name='F 전환 전후의 S·E 경쟁',goal='F가 당첨 후 주로 쓰는 57번 선택과 미당첨 후의 E31을 각 그룹 첫 위치에 둔다. S의 합산 허용폭과 E의 번호쌍 조건을 바꾼 뒤 과거 성적, 등수 상승 또는 침체 여부로 순서를 정한다.',groups=groups,hands=hands,rules=rules,methods=['연속과 4등','등수 상승과 4등','최근 적중 쏠림 억제와 4등'],gate={'5':'미당첨 직후','6':'2회 이상 미당첨','13':'3회 이상 미당첨','1':'당첨 직후','2':'5등 직후','10':'최근 두 회 안에 당첨'})
def build(b,d,who=None):
    h=b.h
    hit=(h>0).astype('i4')
    high=(h>=2).astype('i4')
    better=(h>shift(h))*(shift(h)>0)
    adjacent=hit*shift(hit)
    signals=[hit+5*adjacent+6*high,hit+4*better+9*high,-2*hit-2*adjacent+7*high]
    cards=[None]*len(d['hands']);cache={}
    use=range(len(cards)) if who is None else {x for idx in who for x in d['rules'][idx][1:3]}
    for n in use:
        g,t,m,f=d['hands'][n]
        if (t,m) not in cache:cache[t,m]=roll(signals[m],t)
        group=np.array(d['groups'][g])
        score=cache[t,m][:,:,group].copy()
        score[:,:,0]+=f
        cards[n]=take(b.cards,group[np.argmax(score,2)])
    return cards,{}
