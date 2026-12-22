from engine import *
def design():
    f=[(w,l) for w in [5,10,15,20,25,30,35,45,60,90] for l in [-1,0,4800]]
    s=[(w,l) for w in [0,5,10,20,30] for l in [500,1200,2400,3600,4800,6100,8000,12200,18000]]
    hands=[('F',*x) for x in f]+[('S',*x) for x in s]
    rules=[]
    for i in range(len(f)):
        for j in range(len(f),len(hands)):
            for gate in [1,2,3,4,5,6,7,8,9,10,11,12,13]:
                rules.append((f'A-{i:02}-{j:02}-{gate:02}',i,j,gate))
    return dict(name='교환 점수와 합산 하한, 직전 당첨 상태',goal='평소에는 교환 48개 중 W 계열, 상태에 따라 244개에서 S 계열을 고른다. 자체 점수와 합산 점수의 비중, 최대 손실 기준, 연속 및 직전 당첨 등 13개 전환 조건을 교차한다.',hands=hands,rules=rules)
def build(b,d,who):
    use=range(len(d['hands'])) if who is None else set(c for i in who for c in d['rules'][i][1:3])
    cards=[]
    for i,(style,w,limit) in enumerate(d['hands']):
        if i not in use:cards.append(None);continue
        first=style=='F'
        index=b.select(100 if first else 0,148 if first else 244,w,limit)
        cards.append(b.cards(index))
    return cards,{}
