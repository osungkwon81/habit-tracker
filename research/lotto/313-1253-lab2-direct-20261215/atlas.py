from stats import *
def panel_sum(pp):
    totals=np.zeros((N,5),dtype=int);counts=np.zeros((2,N),int)
    for p in pp:
        x=scored(p)['final']
        totals+=x.sum(axis=0,dtype=int)
        counts[0]+=(x.sum(-1)>0).sum(0)
        counts[1]+=(x[:,:,1:].sum(-1)>0).sum(0)
    n=sum(interval(p)[1]-interval(p)[0]+1 for p in pp)
    return n,totals,counts
def assemble():
    report=read('summary.json');last=report['last']
    pp=[range(1,7),range(7,13),range(13,37),range(37,last+1),range(13,last+1)]
    group=[panel_sum(seq) for seq in pp]
    header=['케이스','신호','직행 방식','10게임 구성']
    for tag in ('탐색','선별','기본 비교','새 시드','비교 합산'):
        header.extend([tag+' '+name for name in ['묶음수','적중수','적중률%','당첨게임수','4등이상게임수','4등이상묶음수','5등','4등','3등','2등','1등']])
    lines=[header]
    for i in [APP,OLD,CTRL,*range(K)]:
        out=[code(i),*desc(i)]
        for n,g,c in group:
            out.extend([n,c[0,i],c[0,i]*100/n,g[i].sum(),g[i,1:].sum(),c[1,i],*g[i]])
        lines.append(out)
    table('전체-2048',lines)
    cases=report['cases']
    header=['코드','비교 역할','수집한 구간','전체묶음','당첨묶음','당첨률%','당첨게임수','4등이상 게임','3등이상 게임','5등','4등','3등','2등','1등','이론 5등이상%','이론 4등이상%','이론 3등이상%']
    names=read('candidates.json')['codes']
    types=['현행','종전 후보','대조군']+['사전 선별']*8+['기본 비교 이후']*(len(names)-11)
    key=read('gate-pick.json')['label']
    rows=[header]
    for name,role in list(zip(names,types))+[(key,'상위 10% 보조')]:
        for part in ['비교','추가','합산']:
            info=cases[part]['models'][name]
            rows.append([name,role,part,info['trials'],info['hits'],info['pct'],info['games'],info['upper'],info['top3'],*info['grades'],*info['fair']])
    table('주요-비교',rows)
    s=[['방식','비교 대상','지표','차이%p','95% 하한','95% 상한','보정 하한','보정 상한']]
    for name in names[3:11]:
        x=cases['합산']['models'][name]
        for label,b in [('현행','vs_app'),('기존7+3','vs_old'),('원본무작위','vs_control')]:
            for k,title in [('hit','당첨 묶음'),('upper','4등 이상 게임')]:
                y=x[b][k];s.append([name,label,title,y['delta'],*y['ci'],*y['adjusted']])
    table('고정8개-차이',s)
    sig=[['신호','내용','위치','5등 이상 포착률%','4등 이상 포착률%']]
    for name,part in zip(['탐색','선별','기본 비교','새 시드','합산'],pp):
        exp=exposure(part).mean(0)
        for i in range(32):sig.append([i,signals[i],name,100*exp[0,i],100*exp[1,i]])
    table('상위10퍼센트-포착',sig)
    for t in ['비교','추가','합산']:
        z=cases[t]['models']
        better=[k for k,x in z.items() if all(x[j]>max(z['현행'][j],z['기존7+3'][j]) for j in ['hits','upper','games'])]
        print(t,'better',len(better),better[:10])
    better=[k for k in cases['합산']['models'] if all(part['models'][k][j]>max(part['models']['현행'][j],part['models']['기존7+3'][j]) for j in ['hits','upper','games'] for part in (cases['비교'],cases['추가']))]
    print('consistent',better)
    print('any adjusted?',sum(row[-2]>0 for row in s[1:]))
if __name__=='__main__':assemble()
