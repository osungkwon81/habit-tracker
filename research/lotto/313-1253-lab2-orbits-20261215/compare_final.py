from analysis import *
from spread import variants
def final():
    with np.load('results/spread.npz') as f:wide=f['counts']
    first=read(src/'summary.json')['cases']
    direct=['D04-31','D07-74','D21-12','D29-34','D23-30']
    codes=[int(n[1:3])*64+int(n[4])*8+int(n[5]) for n in direct]
    alter=['R5-F52-5V','R6-F52-6V','R7-F52-6V','H-G52-3V']
    wideTags=[n+'-'+s+'V' for n in P for s in variants]
    indices=[wideTags.index(n) for n in alter]
    plus=['R1-G52-3A','R3-G52-5A','R2-F52-6A','R6-F52-6A','R6-무작위','R5-무작위','C-F52-6A','H-F52-6A','C-G52-3A','H-P21','C-P21','C-V21','C-F260-3B','R3-G52-6B']
    keys=['현행','7+3','C-무작위']+direct+plus+alter+['R8-F52-6A']
    with np.load('results/r8.npz') as f:r8=f['counts'][:,S.index('F52-6A')]
    groups=[]
    for p in range(1,73):
        z=load(p)
        with np.load(src/f'results/score-{p:02d}.npz') as f:d=f['final'][:,codes]
        vec=z['counts'].reshape(len(d),748,5)[:,[cases.index(c) for c in plus]]
        groups.append(np.concatenate([z['controls'],d,vec],1))
    games=np.concatenate([np.concatenate(groups),wide[:,indices],r8[:,None]],1)
    assert games.shape==(19308,len(keys),5)
    out={};rows=[['기간','방법','전체 묶음','적중 묶음','비율%','당첨 게임','4등 이상','5등','4등','3등','2등','1등','적중 묶음 현행 대비 %p','95% 하한','95% 상한','적중 묶음 7+3 대비 %p','95% 하한','95% 상한']]
    for tag,start,end,n in [('탐색',0,2328,388),('선별',2328,4128,300),('비교',4128,10200,253),('추가',10200,19308,253),('합산',4128,19308,253)]:
        z=games[start:end].reshape(-1,n,len(keys),5)
        out[tag]={}
        for j,k in enumerate(keys):
            g=z[:,:,j];s=summary(g);vs={}
            for idx,base in [(0,'현행'),(1,'7+3'),(keys.index('R5-무작위'),'R5-무작위'),(keys.index('R6-무작위'),'R6-무작위')]:
                b=z[:,:,idx];v=confidence(g,b)
                for a in v.values():a.pop('adjusted')
                paired=(g.sum(-1)>0).sum(0)-(b.sum(-1)>0).sum(0)
                v['sign']=[int((np.sign(paired)==u).sum()) for u in (1,0,-1)]
                vs[base]=v
            s['vs']=vs
            out[tag][k]=s
            v=[vs[b]['hit'] for b in ('현행','7+3')]
            rows.append([tag,k,s['trials'],s['hits'],s['pct'],s['games'],s['upper'],*s['grades'],v[0]['delta'],*v[0]['ci'],v[1]['delta'],*v[1]['ci']])
        assert out[tag]['현행']['grades']==first[tag]['models']['현행']['grades']
    save('joint.json',out);table('두실험-통합비교',rows)
    for label in ['R5-F52-5V','R6-F52-6A','D04-31','R6-F52-6V']:
        item=out['합산'][label]
        print(label,item['hits'],item['pct'],item['grades'],item['vs']['현행']['sign'],item['vs']['7+3']['hit'])
if __name__=='__main__':
    from stats import summary
    final()
