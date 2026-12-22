from join_ep import *
import csv,re
def loadrows(f):
    with (result/(f+'.csv')).open(encoding='utf-8-sig') as f0:return list(csv.reader(f0))[1:]
def check_files(d):
    for k,h in d.items():assert sha(k)==h,k
def validate():
    reg=read('등록.json');check_files(reg['inputs'])
    compare=['선발확정','보조선발','직결선발']
    all0=[read(result/(f+'.json')) for f in compare]
    check_files(all0[0]['files'])
    for z in all0:check_files(z['source'])
    for t in 'XW':check_files(read(Path('runs')/t/'준비.json')['files'])
    jobs=sum(q['counts']['total'] for q in all0)
    assert jobs==13346
    nrows=0;direct=0;selected=0;two=0
    report=(result/'결과.md').read_text()
    for link in re.findall(r'\]\(([^)]+)\)',report):assert (result/link).is_file(),link
    mainrows=loadrows('핵심비교');solorows=loadrows('단독회차통합');debug=loadrows('동시상승조건')
    for i,(part,pre) in enumerate([('main',''),('extra','추가')]):
        n=len(groups[i]);seq=groups[i];label=['기본','추가'][i]
        check_files(read('state/'+part+'.json')['sources'])
        for tag in 'OXWMD':check_files(read(files(tag,part)+'.checked.json')['hashes'])
        for sub,plan in zip(['','보조','직결'],all0):
            p=sub+pre
            r=read(result/(p+'요약.json'))
            assert r['time']>=plan['time']
            hist=r['data']
            check=read(result/(p+'전체선발검산.json'))
            assert check['sets']==len(hist)==5+plan['counts']['total']
            assert sha('audit-all')==check['program'] and sha('allcheck.cpp')==check['source']
            check_files(check['input'])
            count=sum(read(result/(sub+'설정별검산')/(str(seed)+'.json'))['distinct'] for seed in seq)
            assert count==check['count']
            selected+=count
            z=loadrows(p+'기간별비교')
            assert len(z)==len(hist)*5
            for row in z:
                k,t=row[:2];b=hist[k]['bins'][t];m=n*(150 if t=='최근150' else 100 if t=='최근100' else 50)
                assert list(map(int,row[14:19]))==b['grades']
                assert [int(row[a]) for a in [3,5,6,9]]==[b[f] for f in ['h','m','b','j']]
                assert b['b']+m-b['m']==b['j']
                a=[b['h']*100/m,b['b']/n,b['j']*100/m,*b['prob']]
                assert all(abs(float(row[j])-w)<1e-8 for j,w in zip([4,7,10,11,12],a))
            nrows+=len(z)
            for k,v in hist.items():
                a=v['bins']
                for f in ['h','j','m','b']:
                    assert a['최근150'][f]==a['최근100'][f]+a['초기50'][f]
                    assert a['최근100'][f]==a['중간50'][f]+a['최근50'][f]
                if k not in codes:assert all(x<y for x,y in zip(a['최근50']['prob'],a['중간50']['prob']))
            for x in mainrows:
                if x[0]!=label or x[1] not in hist:continue
                q=hist[x[1]]
                assert [float(w) for w in x[2:4]]==q['mean']
                assert list(map(int,x[-5:]))==q['bins']['최근150']['grades']
                for j,w in enumerate([50,100,150]):
                    vals=x[24+7*j:31+7*j];b=q['bins']['최근'+str(w)]
                    assert [float(v) for v in vals]==[b[f] for f in ['p','solo','jp','h','b','j','m']]
                assert q['up']==int(x[4])
                solo=[r for r in solorows if r[:2]==x[:2]]
                assert len(solo)==n and sum(int(r[5]) for r in solo)==q['bins']['최근150']['b']
                for r in solo:
                    vals=list(map(int,r[-1].split()))
                    assert len(set(vals))==int(r[5])
                    assert [sum(v>=1255-w for v in vals) for w in (50,100,150)]==list(map(int,r[3:6]))
            del hist,r,z
        for suffix in ['전수검산','추가후보직접검산']:
            folder=result/suffix
            doc=read(folder/(part+'.json'))
            assert doc['file']==sha(orig/'audit') and doc['program']==sha(orig/'audit.cpp')
            assert len(doc['checked'])==(n if suffix=='전수검산' else (8 if not i else 3))
            for entry in doc['checked']:
                assert sha(folder/(str(entry['p'])+'.csv'))==entry['sha']
            assert sum(r['checks'] for r in doc['checked'])==doc['count']
            if suffix=='전수검산':direct+=doc['count']
            else:two+=doc['count']
        seen={r[1]:r for r in mainrows if r[0]==label};oldmean=np.array(seen['E-P7-21'][2:4],float)
        for r in loadrows(pre+'교체시득실'):
            if int(r[1])!=150:continue
            assert np.allclose(np.array(seen[r[0]][2:4],float)-oldmean,np.array(r[6:8],float),rtol=0,atol=1e-10)
        obs=next(q for q in debug if q[:2]==[label,'전체'])
        assert int(obs[2])==int(obs[6])==jobs and int(obs[5])==0
        print(part,nrows,selected,direct,two,time.time(),flush=True)
    assert sum(int(row[6]) for row in loadrows('시점검사'))==14013300
    common=read(result/'공통추첨/조합별.json')
    for key,row in common['main'].items():
        assert abs(sum(row[q] for q in ['better','equal','worse'])-1)<1e-10
        a=next(q for q in mainrows if q[:2]==['기본',key]);b=next(q for q in mainrows if q[:2]==['기본','E-P7-21'])
        assert abs(row['expect']-(float(a[3])-float(b[3])))<1e-10
    assert nrows==133610
    return dict(settings=jobs,selectedCheckCount=selected,bitmapCheckCount=direct,additionalBitmapCount=two,windowRows=nrows,focus=focus(),samePrefix=14013300)
if __name__=='__main__':
    summary=validate()
    save('집계검사.json',dict(**summary,when=time.time()))
    print(summary,flush=True)
