from adaptive import *
from unlisted import revised
from gaps import reorder

def design():
    hands=[]
    for side in range(2):
        for rank in range(24,32):
            for count in (4,6,8):
                for right,merit,pick,alt,span,margin in [
                    (13 if side else 8,1,2,-1,0,0),
                    (24+(rank-21)%8,5,1,-1,0,0),
                    (20 if side else 13,5,4,0,16,3),
                    (9 if side else 10,1,2,1,24,4),
                    (13 if side else 8,2,4,2,32,4),
                    (24+(rank-19)%8,1,1,3,48,6)]:
                    hands.append([rank,right,count,side,merit,1,0,pick,alt,span,margin])
    frozen=[]
    for j in (3,6,9):
        d,r=chosen(j)
        frozen.extend([d['hands'][k] for k in r['rule'][1:3]])
    return dict(title='두 기준이 놓치는 당첨번호의 경우의 수로 재선발',hypothesis='기존 244개를 모두 제외하면 성적이 불안정했다. 각 새 게임에서 H·J와 동시에 당첨되는 경우의 수를 빼서 두 기준이 놓친 5등 이상, 4등 이상, 상위 보완의 하한을 계산한다. 하한 순위와 기존 근접 순위를 섞고 C·F·L 전환 여부를 비교한다.',hands=hands,partners=frozen,rules=pair_rules('M',144,144,[1,2,3,5,6,7,8,10,20,21]),sources=provenance()+['part9/대표.json','case9.py','unlisted.py','gaps.py']+[f'cache/gap{k}.json' for k in trials+reserved])
def build(b,d,which):
    idx=needed(d,which)
    cards=combo(reorder(b),[d['hands'][k][:8] for k in idx])
    result=[None]*len(d['hands'])
    parent=b.ref[:,:,1:3].max(2)
    def merit(g):
        h=src.levels(g,b.win).max(-1)
        hit=(h>0).astype('i4')
        return hit+2*hit*(shift(hit)>0)+2*hit*(parent==0)+3*(h>=2)+3*((h>=2)&(parent<2))
    substitutes={}
    for pos,k in enumerate(idx):
        side=d['hands'][k][3];mode,w,threshold=d['hands'][k][8:]
        hand=cards[:,:,pos]
        if mode<0:
            result[k]=hand
            continue
        ids=[mode*2+side] if mode<3 else [side,2+side,4+side]
        lead=roll(merit(hand),w)+threshold
        best=hand
        for z in ids:
            if z not in substitutes:
                p=teams(revised(b) if z>=4 else b,[d['partners'][z]])[:,:,0]
                substitutes[z]=p,merit(p)
            q,r=substitutes[z]
            value=roll(r,w)
            best=np.where((value>lead)[:,:,None],q,best)
            lead=np.maximum(lead,value)
        result[k]=best
    return result,logic(b)
