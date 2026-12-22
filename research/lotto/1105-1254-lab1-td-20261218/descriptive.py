from crosscheck import *
def values(r):
    return np.array([float(r[j]) for j in [3,4,18,20,21,23,24,26]])
def threshold(pref):
    d=read(out/(pref+'요약.json'))['details']
    return np.maximum(*[np.array([*d[k]['prob'],*[d[k]['bins'][a][b] for a,_,_ in bands[:3] for b in ['own','joint']]]) for k in baseline[2:]])
def compare():
    a,b=[threshold(x) for x in ('','추가')]
    main=rows(out/'전체설정.csv');add=rows(out/'추가전체설정.csv')
    m={r[0]:r for r in main if r[0]==r[2]}
    x={r[0]:r for r in add}
    first=[k for k in m if (values(m[k])>a).all()]
    assert len(first)==565
    full=[k for k in first if (values(x[k])>b).all()]
    okay=[k for k in first if (values(x[k])[:2]>b[:2]).all()]
    count=int(sum((values(r)>b).all() for r in add if r[0] in m))
    plus=np.stack([values(x[k])-b for k in first])
    rec=np.stack([values(m[k])-a for k in first])
    headers='설정 기본8개모두초과 추가8개모두초과 추가두확률초과 기본연속상승 추가연속상승 기본동반상승% 기본동반하락% 추가동반상승% 추가동반하락%'.split()
    body=[]
    for k in first:
        r=m[k];q=x[k]
        body.append([k,True,k in full,k in okay,r[15],q[15],*[float(v)*100/10579 for v in r[7:9]],*[float(v)*100/1490 for v in q[7:9]]])
    table('사후조건대조',[headers]+body)
    keep=set(full)
    # Every setting is already frozen. This last audit never changes the selection.
    summary=dict(when=time.time(),main=len(m),after=len(first),extraPass=len(full),extraProbability=len(okay),extraDistinct=len({x[k][2] for k in full}),otherAbove=count,
        avgMain=rec.mean(0),avgExtra=plus.mean(0),countUp=int(sum(float(m[k][7])>3991 and float(m[k][8])<1293 for k in full)),
        guardBoth=int(sum(m[k][15]=='True' and x[k][15]=='True' for k in full)),plan=sha(out/'후보확정.json'),code=sha('descriptive.py'))
    print(summary,flush=True)
    save(out/'사후조건.json',summary)
if __name__=='__main__':compare()
