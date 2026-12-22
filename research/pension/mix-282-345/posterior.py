from pathlib import Path
import sys,json,csv,array,hashlib,subprocess
from inputs import verify,collect,write,sha,level
from scoring import BASE,run,read,utc,vals,strict,individual,prepare,specs
from freeze import PARTS,get_exe,table
from controls import possible,conditional
def evaluate(directory):
    locked=json.loads(Path('freeze.json').read_text())
    assert not Path('later.dat').exists()
    for name,h in locked['hashes'].items():assert sha(name)==h,name
    assert verify()==json.loads(Path('input.json').read_text())['source']
    for part in PARTS:
        assert sha(get_exe(directory,part))==json.loads(Path('fitted-'+part+'.json').read_text())['executable']
    trained=table()
    chosen=locked['choices']
    with open('opened.json','x') as f:
        json.dump(dict(freeze=sha('freeze.json'),opened=utc(),choices=chosen),f,indent=2)
    data=collect(283,345)
    write(data,'later')
    subprocess.run(['java','-Xmx512m','-cp',directory,'IssueLater'],check=True)
    features,labels,events=prepare('later')
    assert features[0][1]==int(Path('train-truth.dat').read_text().splitlines()[-1].split()[2])
    paths={};tests={}
    def keep(r,t,p,recipe):
        assert (r['id'],r['family'],r['trio'])==(t['id'],t['family'],t['trio'])
        paths[r['id']]=array.array('I',p)
        return False
    for part in PARTS:
        records=run('later',part,get_exe(directory,part),train=trained,take=keep,locked=paths)
        for v in records:tests[v['id']]=v
    assert set(trained)==set(tests)==set(paths)
    assert all(vals(v)[0]==len(events) and vals(v,'p')[0]==sum(u[3] for u in events) for v in tests.values())
    allids=[i for i in tests if tests[i]['family']]
    assert len(allids)==locked['count']
    ids=[i for i in allids if tests[i]['trio']]
    base=tests[BASE];vf=vals(base);vp=vals(base,'p')
    def positive(i):
        return strict(vals(trained[BASE]),vals(trained[i]))
    def strict4(i):
        return strict(vf,vals(tests[i]))
    def strict2(i):
        return strict(vp,vals(tests[i],'p'))
    def safe(i):
        return tests[i]['lose4']==0 and all(x>=y for x,y in zip(vals(tests[i]),vf))
    def improvements(i):
        return sum(x>y for x,y in zip(vals(tests[i]),vf))
    def priority(i):
        v=tests[i];f=vals(v);p=vals(v,'p')
        return (int(strict4(i)),int(safe(i)),improvements(i),*f[1:][::-1],*p[1:][::-1],-v['down4'],-v['edits'],-i)
    def best(candidates):
        return max(candidates,key=priority,default=None)
    def uniq(items):
        return len({(trained[i]['digest'],tests[i]['digest']) for i in items})
    def summary(it):
        better=[i for i in it if strict4(i)]
        keep1=[i for i in it if safe(i) and improvements(i)>0]
        return dict(total=len(it),unique=uniq(it),laterOnly=len({tests[i]['digest'] for i in it}),
            strict4=uniq(better),strict2=uniq(i for i in better if strict2(i)),bothPeriods=uniq(i for i in better if positive(i)),
            exact4=uniq(i for i in better if all(x>y for x,y in zip(individual(vals(tests[i]))[1:],individual(vf)[1:]))),
            moreFirst=uniq(i for i in it if tests[i]['f1']>base['f1']),
            mostFirst=max((tests[i]['f1'] for i in it),default=0),
            keep=uniq(keep1),safeInBoth=uniq(i for i in keep1 if positive(i)),
            best=best(it),closest=best(keep1),alsoTrain=best(i for i in it if positive(i)),
            more=best(i for i in it if tests[i]['f1']>base['f1']),
            higherCount=max((improvements(i) for i in keep1),default=0))
    total=summary(allids);mix=summary(ids)
    families={str(i):summary([j for j in ids if tests[j]['family']==i]) for i in range(1,25)}
    bound=possible(features,labels,events)
    roles=dict(primary=chosen['primary'],auxiliary=chosen['auxiliary'],extension=chosen['extension'],best=mix['best'],alsoTrain=mix['alsoTrain'],
        more=mix['more'],closest=mix['closest'],any=total['best'])
    selected=list(dict.fromkeys(i for i in [BASE,BASE+1,BASE+2,BASE+3,*roles.values(),*chosen.values()] if i is not None))
    print('Entire search',total,flush=True)
    print('All 3',mix,'direct upper bound',bound,flush=True)
    for role,i in roles.items():
        if i is None:continue
        v=tests[i];print(role,i,vals(v,'p'),vals(v),[v[k] for k in ['up4','down4','keep4','add4','lose4']],flush=True)
    recipes={r[0]:r for s in PARTS for r in specs(s+'.lst') if r[0] in selected}
    names=json.loads(Path('families.json').read_text())
    detail={}
    with open('rounds.csv','x',encoding='utf-8-sig',newline='') as out:
        w=csv.writer(out)
        w.writerow(['후보','구분','회차','당첨 조','당첨번호',*[f'A {k}세트' for k in range(1,5)],
            *[f'후보 {k}세트' for k in range(1,5)],'A 첫 2세트','후보 첫 2세트','A 첫 4세트','후보 첫 4세트','첫 4세트 변화'])
        grades=['미당첨','7등','6등','5등','4등','3등','1등']
        for i in selected:
            path=paths[i];v=tests[i]
            assert hashlib.sha256(path.tobytes()).hexdigest()==v['digest']
            trace=[]
            name=['A','660002719','650000063','650000103'][i-BASE] if i<BASE+4 else str(i)
            for m,(r,g,y) in enumerate(labels):
                series=list(path[m*4:m*4+4]);a=features[m][2:6]
                assert all(v%10==b%10 for v,b in zip(series,a))
                gradesA=[level(n,y) for n in a];gradesV=[level(n,y) for n in series]
                p,f=max(gradesV[:2]),max(gradesV)
                p0,f0=max(gradesA[:2]),max(gradesA)
                trace.append(series+[p,f])
                w.writerow([name,names[str(v['family'])],r,g,f'{y:06d}',*[f'{x:06d}' for x in a+series],
                    grades[p0],grades[p],grades[f0],grades[f],'상승' if f>f0 else '하락' if f<f0 else '유지'])
            for label,col in [('p',4),('f',5)]:
                assert [sum(rr[col]>=l for rr in trace) for l in range(1,7)]==vals(v,label)
            detail[i]=dict(name=name,train=trained[i],test=v,formula=recipes[i],trace=trace)
    controls=conditional(features,events,paths,trained,ids)
    print('Conditional simulation',controls,flush=True)
    final=dict(finished=utc(),lock=sha('freeze.json'),sources=names,roles=roles,choices=chosen,counts=total,
        allThree=mix,groups=families,bound=bound,simulation=controls,labels=labels,details=detail,order=selected,
        training={k:locked[k] for k in ('created','proposals','retained','extraSteps','extraEligible','extraKept','extraLeader','count','distinct','trio','distinctTrio','distinctStrict')})
    with open('results.json','x') as f:json.dump(final,f,separators=(',',':'),ensure_ascii=False)
if __name__=='__main__':evaluate(sys.argv[1])
