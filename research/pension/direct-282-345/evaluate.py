from pool import *
from prepare import old,source
from math import comb
from statistics import mean
def count(row):return row['f7']
def vector(scores):
    return [sum(g>=k for g in scores) for k in range(1,7)]
def tally(proposed,ref):
    return [sum(x>y for x,y in zip(proposed,ref)),sum(x<y for x,y in zip(proposed,ref)),
        sum(x==6 and y==6 for x,y in zip(proposed,ref)),sum(x==6 and y<6 for x,y in zip(proposed,ref)),
        sum(x<6 and y==6 for x,y in zip(proposed,ref)),sum(x>0 and y>0 for x,y in zip(proposed,ref))]
def base_data():
    with source.open() as fp:
        numbers=[(int(v['round']),int(v['group']),int(v['number'])) for v in csv.DictReader(fp,delimiter='\t') if int(v['round'])>=283]
    assert len(numbers)==63
    bench=[];scope=[]
    with old.open() as fp:
        for v in csv.DictReader(fp):
            r=int(v['round'])
            if r<283:continue
            actual=numbers[r-283]
            assert actual==(r,int(v['group']),int(v['actual']))
            n=[int(v['set'+str(k)]) for k in range(1,5)]
            g=[grade(a,actual[2]) for a in n]
            assert max(g[:2])==int(v['best2']) and max(g)==int(v['best4'])
            bench.append(n+[max(g[:2]),max(g)])
            if max(g):scope.append((r-283,g.index(max(g)),actual[2]))
    assert len(bench)==63
    return numbers,bench,scope
def assess(path,same,scope,labels,base2,base4):
    a=[0]*63;b=[0]*63
    if same:
        for i,k,t in scope:
            d=abs(path[4*i+k]-t)
            m=1 if d%100 else 2 if d%1000 else 3 if d%10000 else 4 if d%100000 else 5 if d else 6
            b[i]=m
            if k<2:a[i]=m
    else:
        for i,(_,g,t) in enumerate(labels):
            for k in range(4):
                d=abs(path[4*i+k]-t)
                if d%10:continue
                m=1 if d%100 else 2 if d%1000 else 3 if d%10000 else 4 if d%100000 else 5 if d else 6
                b[i]=m
                if k<2:a[i]=m
                break
    return vector(a)+vector(b)+tally(a,base2)+tally(b,base4)
change=[key+str(n) for n in [2,4] for key in ['up','down','kept','new','lost','shared']]
def positives(r,ref,a='f'):
    u,v=values(r,a),values(ref,a)
    return sum(u[j]>v[j] for j in range(1,6))
def good(r,ref,a='f'):return r[a+'7']>=ref[a+'7'] and positives(r,ref,a)==5
def criterion(r,base):
    return (-int(good(r,base)),-positives(r,base),*[-x for x in values(r)[1:][::-1]],*[-x for x in values(r,'p')[1:][::-1]],r['id'])
def describe(rows,base):
    rows=sorted(rows,key=lambda r:r['id'])
    uniq={}
    for r in rows:uniq.setdefault(r['digest'],r)
    rows=list(uniq.values())
    eligible=[r for r in rows if r['f7']>=base['f7']]
    def best(rs):return min(rs,key=lambda r:criterion(r,base))['id'] if rs else None
    def dist(rs):
        if not rs:return None
        return dict(maximum=[max(r[k] for r in rs) for k in fields],
            average=[round(mean(r[k] for r in rs),4) for k in fields],
            f1=sum(r['f1']>0 for r in rs),more6=sum(r['f6']>base['f6'] for r in rs),
            more5=sum(r['f5']>base['f5'] for r in rs),
            higher56=sum(r['f5']>base['f5'] and r['f6']>base['f6'] for r in rs),
            more1=sum(r['f1']>base['f1'] for r in rs))
    passed=[r for r in eligible if good(r,base)]
    return dict(unique=len(rows),eligible=len(eligible),sameRounds=sum(r['shared4']==base['f7'] for r in eligible),
                passed=len(passed),passedBoth=sum(good(r,base,'p') for r in passed),all=dist(rows),filtered=dist(eligible),
                best=best(eligible),upper=best(rows),
                first=max(rows,key=lambda r:(r['f1'],r['f3'],r['f4'],r['f5'],r['f6'],-r['id']))['id'],
                coverage=max(rows,key=lambda r:(r['f7'],r['f6'],r['f5'],r['f1'],-r['id']))['id'],
                six=max(eligible,key=lambda r:(r['f6'],r['f5'],r['f1'],-r['id']))['id'] if eligible else None)
def evaluate(directory):
    directory=Path(directory)
    meta=json.loads(Path('locked.json').read_text())
    for name,h in meta['files'].items():assert hashfile(name)==h,name
    for name,h in meta['forecasts'].items():assert hashfile(directory/(name+'.sealed'))==h
    inputs=json.loads(Path('inputs.json').read_text())
    for name,h in inputs.items():assert hashfile(name)==h
    with open('opened.json','x') as f:json.dump(dict(opened=now(),lock=hashfile('locked.json')),f,indent=2)
    labels,baseline,scope=base_data()
    b2,b4=([v[j] for v in baseline] for j in (4,5))
    base=dict(zip(fields+change,vector(b2)+vector(b4)+tally(b2,b2)+tally(b4,b4)))
    base.update(id=0,family=-1,kind=-1)
    print('Reference',values(base,'p'),values(base),flush=True)
    cases={};groups={x:[] for x in meta['groups']};offsets={}
    with gzip.open('metrics.csv.gz','xt',compresslevel=2) as out:
        columns=['id','family','kind','digest',*fields,*change]
        writer=csv.DictWriter(out,fieldnames=columns,lineterminator='\n')
        writer.writeheader()
        for block in BLOCKS:
            with (directory/(block+'.sealed')).open('rb') as file:
                for rec in read('prior-'+block+'.csv.gz'):
                    offset=file.tell()
                    packet=file.read(1012);key=struct.unpack_from('<I',packet)[0]
                    assert key==rec['id'] and rec['forward']==sha256(packet[4:]).hexdigest()
                    group=profile(rec);same=group in ('control','same')
                    path=memoryview(packet)[4:].cast('I')
                    result=assess(path,same,scope,labels,b2,b4)
                    row=dict(zip(columns,[key,rec['family'],rec['kind'],rec['digest'],*result]))
                    if same:assert row['p7']==base['p7'] and row['f7']==row['shared4']==base['f7']
                    writer.writerow(row)
                    cases[key]=row;groups[group].append(row);offsets[key]=(block,offset)
                assert file.read(1)==b''
            print(block,'evaluated',now(),flush=True)
    assert len(cases)==meta['total']
    summary={k:describe(v,base) for k,v in groups.items()}
    families={str(f):describe([r for r in groups[profile(cases[i])] if r['family']==f],base)
              for f,i in [(j,meta['selected']['group'+str(j)]) for j in range(34)]}
    for name,s in summary.items():
        assert s['unique']==meta['groups'][name]['distinct']
        print(name,'total, eligible, all increased',s['unique'],s['eligible'],s['passed'],'max',s['all']['maximum'],'best',s['best'],flush=True)
    roles=dict(meta['selected'])
    for desc in ('same','independent','control','random'):
        for opt in ('best','first','coverage','six','upper'):
            item=summary[desc][opt]
            if item:roles[desc+'_'+opt]=item
    for name,i in roles.items():
        if name.startswith('group'):continue
        print(name,i,values(cases[i],'p'),values(cases[i]),flush=True)
    selected=list(dict.fromkeys(roles.values()))
    formulas={};training={}
    for block in BLOCKS:
        for row in read('prior-'+block+'.csv.gz'):
            if row['id'] in selected:training[row['id']]=row
        for line in Path(block+'.lst').read_text().splitlines():
            idx=int(line.split(' ',1)[0])
            if idx in selected:formulas[idx]=list(map(int,line.split()))
    records={0:dict(test=base,trace=baseline)}
    ranks=['미당첨','7등','6등','5등','4등','3등','1등']
    with open('rounds.csv','x',encoding='utf-8-sig',newline='') as out:
        w=csv.writer(out)
        w.writerow(['방식','회차','당첨 조','당첨번호',*[f'A 세트{k}' for k in range(1,5)],*[f'실험 세트{k}' for k in range(1,5)],
            'A 첫 2세트','실험 첫 2세트','A 첫 4세트','실험 첫 4세트','등수 변화'])
        for idx in selected:
            block,off=offsets[idx]
            with (directory/(block+'.sealed')).open('rb') as f:f.seek(off+4);row=f.read(1008)
            assert sha256(row).hexdigest()==training[idx]['forward']
            path=memoryview(row).cast('I')
            trace=[]
            for i,(r,g,y) in enumerate(labels):
                vals=list(path[4*i:4*i+4]);a=baseline[i]
                assert len(set(n%10 for n in vals))==4
                if block!='free':assert [v%10 for v in a[:4]]==[n%10 for n in vals]
                levels=[grade(n,y) for n in vals]
                p,b=max(levels[:2]),max(levels)
                trace.append(vals+[p,b])
                w.writerow([idx,r,g,f'{y:06d}',*[f'{n:06d}' for n in a[:4]+vals],ranks[a[4]],ranks[p],ranks[a[5]],ranks[b],
                            '상승' if b>a[5] else '하락' if b<a[5] else '유지'])
            for j,arm in ((4,'p'),(5,'f')):assert vector([v[j] for v in trace])==values(cases[idx],arm)
            records[idx]=dict(test=cases[idx],trace=trace,formula=formulas[idx],train=training[idx])
    result=dict(sealed=meta['time'],completed=now(),meta={s:meta[s] for s in ['step','kept','total','groups']},
                totals=summary,byFamily=families,names=json.loads(Path('families.json').read_text()),
                roles=roles,detail=records,labels=labels,order=[0]+selected)
    with open('results.json','x') as f:json.dump(result,f,separators=(',',':'),ensure_ascii=False)
    print('Saved',len(records),'examples at',result['completed'])
if __name__=='__main__':evaluate(sys.argv[1])
