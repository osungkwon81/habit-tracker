from crosscheck import *
def review(i,p):
    pre=['','추가'][i];summary=read(out/(pre+'요약.json'))
    report=read(out/(pre+'설정수.json'));file=out/(pre+'전체설정.csv')
    assert report['digest']==sha(file)
    d=rows(file);m={r[0]:r for r in d};assert len(d)==len(m)==report['total']
    unique={r[2]:r for r in d};assert len(unique)==report['unique']
    a=np.array([r[3:15] for r in d],float)
    periods=a[:,6:].reshape(len(a),2,3)
    assert np.allclose(a[:,:2],periods.mean(-1),atol=1e-10,rtol=0)
    monotone=np.diff(periods,axis=2).min((1,2))>0
    assert np.array_equal(monotone,np.array([r[15]=='True' for r in d]))
    assert report['both']==int(monotone.sum())
    if not i:
        assert p['counts']['temporal']==0
        best0=min(summary['details'][p['goals']['main']]['prob']-np.maximum(*[summary['details'][k]['prob'] for k in baseline[2:]]))
        assert abs(best0-a[[j for j,r in enumerate(d) if r[1]!='T'],2:4].min(-1).max())<1e-11
    for k,r in m.items():
        for col in (3,4,7,8,18,19,20,21,22,23,24,25,26):assert r[col]==m[r[2]][col],(k,col)
    for k in p['keys']:
        v=summary['details'][k]
        lookup=[v['bins'][title][z] for title,_,_ in bands[:3] for z in ['own','solo','joint']]
        assert np.allclose(lookup,np.array(m[k][18:27],float),atol=1e-10,rtol=0)
    for k,code in [(baseline[2],'001-60-4'),(baseline[3],'102-60-4')]:
        z=summary['details'][k]
        item=m['T-'+code]
        assert np.allclose(z['prob'],np.array(item[3:5],float),atol=1e-10,rtol=0)
        assert np.allclose(np.array(item[18:],float),[v for b,_,_ in bands[:3] for v in [z['bins'][b]['own'],z['bins'][b]['solo'],z['bins'][b]['joint']]])
    for j in rulebook():
        assert m['U-'+j[0]][2]==m['T-'+j[0]][2]
    compare=[]
    for t in common:
        r=summary['raw'][t]
        for s,k in [('P','001-60-4'),('D','102-60-4')]:
            x=m[t+'-'+k]
            compare.append([t,s,r['mean'],r['sd'],*x[3:5],*[int(z)*100/len(groups[i])/149 for z in x[7:9]],*x[18:]])
    table(pre+'원본압축분리',['원본 동일압축 원본평균 표준편차 자체% 합산% 동반상승% 동반하락% 50자체% 50단독 50합산% 100자체% 100단독 100합산% 150자체% 150단독 150합산%'.split()]+compare)
    goals=p['goals']
    a=np.array([[float(r[j]) for j in (3,4,18,20,21,23,24,26)] for r in unique.values()])
    q=np.array([[*summary['details'][k]['prob'],*[summary['details'][k]['bins'][title][label] for title,_,_ in bands[:3] for label in ['own','joint']]] for k in baseline[2:]])
    improve=(a>q.max(0))
    vals=dict(all=len(d),unique=len(unique),steady=int(monotone.sum()),betterBoth=int(improve[:,:2].all(1).sum()),betterAll=int(improve.all(1).sum()),better150=int(improve[:,[0,1,6,7]].all(1).sum()))
    print(i,vals,flush=True)
    return vals
if __name__=='__main__':
    p=freezeplan()
    results=[review(i,p) for i in range(2)]
    save(out/'전체대조.json',dict(when=time.time(),rows=results,source=sha('compare.py')))
