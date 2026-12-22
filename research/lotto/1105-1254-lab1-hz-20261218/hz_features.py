from hz_pick import *
def run():
    p=plan()
    origin=read('등록.json')['keys']
    rep=[x for x in rows(td/'결과/전체설정.csv') if x[0]==x[2]]
    parent=set(r[0] for r in rows(td/'결과/사후조건대조.csv'))
    vals=[[q[0] for q in rep],list(parent),origin]
    counts=[]
    for t in 'ZDJ':
        parts=[sum(k[0]==t for k in v) for v in vals]
        counts.append(['원본코드',t,*parts,*[100*q/len(v) for q,v in zip(parts,vals)]])
    z=[[k.split('-') for k in v if k[0]=='Z'] for v in vals]
    for label,func in [('하한',lambda k:k[1][0]),('시간조건',lambda k:k[1][1:]),('합산비중',lambda k:k[2]),('가점단계',lambda k:k[3])]:
        for key in sorted(set(func(y) for y in z[0])):
            parts=[sum(func(y)==key for y in v) for v in z]
            counts.append([label,key,*parts,*[100*q/len(v) for q,v in zip(parts,z)]])
    table('공통특성',['분류 값 전체건수 565건수 298건수 전체비율 565비율 298비율'.split()]+counts)
    sets=[];ablation=[];changes=[]
    for i,pref in enumerate(['','추가']):
        prevdata={r[0]:r for r in rows(td/'결과'/(pref+'전체설정.csv'))}
        new={r[0]:r for r in rows(out/(pref+'전체설정.csv'))}
        summary=read(out/(pref+'요약.json'))['details']
        flags=np.maximum(*[np.array([*summary[k]['prob'],*[summary[k]['bins'][y][m] for y,_,_ in bands[:3] for m in ['own','joint']]]) for k in base[1:]])
        def getmetrics(k,t):
            if t=='종전':u=prevdata[k];return np.array([float(u[j]) for j in [3,4,18,20,21,23,24,26]])
            u=new[t+'-'+k];return np.array([float(u[j]) for j in [3,4,17,19,20,22,23,25]])
        for group,src in [('전체',origin),('Z',[k for k in origin if k[0]=='Z']),('D',[k for k in origin if k[0]!='Z'])]:
            for t in ['종전',*tags]:
                a=np.stack([getmetrics(k,t) for k in src])
                denom=(a>flags).all(-1).sum()
                b=(a[:,:2]>flags[:2]).all(-1).sum()
                sets.append([len(groups[i]),group,t,len(a),*a.mean(0),b,denom])
        for k in origin:
            x=getmetrics(k,'종전');y=getmetrics(k,'H')
            changes.append([len(groups[i]),k,*x,*y,*list(y-x)])
        a=read(out/'전수집계.json')['records'][i]
        for t in tags:
            body=[v for v in new.values() if v[1]==t]
            assert len(body)==3178
            for title,group in [('이식',body[:298]),('결합',body[298:])]:
                experiments=[q for q in group if q[0] in a['passed']]
                ablation.append([len(groups[i]),t,title,len(group),len(experiments),sum(int(q[16]=='True') for q in group),sum(int(float(q[5])>0 and float(q[6])>0) for q in group)])
    table('압축이식비교',['시드수 기존그룹 적용원본 설정수 평균자체% 평균합산% 50자체% 50합산% 100자체% 100합산% 150자체% 150합산% GH두평균초과 GH여덟지표초과'.split()]+sets)
    table('원본별비교',['시드수 원본 방식 설정수 네조건충족 세구간상승 두평균초과'.split()]+ablation)
    table('298개이식효과',[['시드수','코드']+[h+l for h in ['이전','H적용','차이'] for l in '자체 합산 50자체 50합산 100자체 100합산 150자체 150합산'.split()]]+changes)
    print('ok',int(time.time()))
if __name__=='__main__':run()
