from adaptive import *
def design():
    groups=[[4,0,8,10,7],[4,2,8,6,11],[6,10,0,2],[10,4,1,9,8],[5,3,1,9,10],[5,7,11,3,4],[7,5,8,11],[11,3,0,9,10]]
    hands=[(g,w,m,r) for g in range(8) for w in (4,8,16) for m in (0,1,2,3,4) for r in (0,1)]
    return dict(title='여러 기간에서 같은 방향이 나타날 때 전환',hypothesis='일곱 번째는 8회 성적에 의존했다. 최근 구간과 과거 구간의 순위 일치·최저 순위·중앙값에 따라 바꾸고 직전 적중 편중을 억제하는 조건을 비교한다.',hands=hands,rules=pair_rules('K',120,120,[1,2,5,6,7,8,10,20,21,23]),groups=groups,options=nominated(6),sources=provenance())
def build(b,d,which):
    g=teams(b,d['options'])
    vals=features(b,g)
    # Equal ranks get equal credit, last draw used is t-1.
    sums={};ranks={};arms=[None]*len(d['hands'])
    for j in needed(d,which):
        group,w,mode,risk=d['hands'][j]
        ids=np.array(d['groups'][group])
        method=4 if mode in (0,1,2) else 1 if mode==3 else 2
        if (w,method) not in sums:
            blocks=roll(vals[method],w)
            sums[w,method]=np.stack([blocks]+[shift(blocks,l*w) for l in range(1,5)],axis=2)
        if (group,w,method) not in ranks:
            z=sums[w,method][:,:,:,ids]
            ranks[group,w,method]=(z[:,:,:,:,None]>z[:,:,:,None,:]).sum(-1)
        v=ranks[group,w,method]
        if mode==0:s=v.sum(2)
        elif mode==1:s=3*v.min(2)+v.sum(2)
        elif mode==2:s=5*np.median(v,axis=2)+v[:,:,0]
        else:s=v.sum(2)+2*v[:,:,0]+v[:,:,1]
        s[:,:,0]+=risk*3
        arms[j]=take(g,ids[s.argmax(2)])
    return arms,logic(b)
