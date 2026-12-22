from train import *
from prepare import original,source
from collections import Counter
from statistics import mean

def level(v,t):
    d=abs(v-t)
    if d%10:return 0
    if d%100:return 1
    return 2 if d%1000 else 3 if d%10000 else 4 if d%100000 else 5 if d else 6
def vec(records,k):
    return [sum(v[k]>=j for v in records) for j in range(1,7)]
def load():
    with source.open() as f:truth=[[int(t['round']),int(t['group']),int(t['number'])] for t in csv.DictReader(f,delimiter='\t') if int(t['round'])>=283]
    endings={int(s[0]):list(map(int,s[1:])) for s in (line.split() for line in Path('endings.dat').read_text().splitlines())}
    a=[];chances=[]
    with original.open() as f:
        for row in csv.DictReader(f):
            r=int(row['round'])
            if r<283:continue
            i=r-283
            assert [r,int(row['group']),int(row['actual'])]==truth[i] and len(a)==i
            x=[int(row['set'+str(j)]) for j in range(1,5)]
            assert [n%100 for n in x]==endings[r]
            g=[level(v,truth[i][2]) for v in x]
            assert [max(g[:2]),max(g)]==[int(row['best2']),int(row['best4'])]
            a.append(x+[max(g[:2]),max(g)])
            if max(g)>=2:
                k=g.index(max(g));chances.append((4*i+k,truth[i][2],max(g),k<2))
    assert len(a)==len(truth)==63
    return truth,a,chances
def assess(p,chances,core):
    z=[0]*16
    for j,t,old,two in chances:
        d=abs(p[j]-t)
        assert d%100==0
        g=2 if d%1000 else 3 if d%10000 else 4 if d%100000 else 5 if d else 6
        z[6+g]+=1
        if two:z[g]+=1
        z[13]+=g>old;z[14]+=g<old;z[15]+=g==old==6
    for start in (0,6):
        for j in range(5,1,-1):z[start+j]+=z[start+j+1]
        z[start+1]=core[start]
        assert z[start+2]==core[start+1]
    return z[1:]
def strict(x,y):
    return x[:2]==y[:2] and all(u>v for u,v in zip(x[2:],y[2:]))
def analyze(tmp):
    tmp=Path(tmp)
    bundle=json.loads(Path('locked.json').read_text())
    for f,h in bundle['files'].items():assert digest(f)==h
    for k,h in bundle['packets'].items():assert digest(tmp/(k+'.raw'))==h
    with open('opened.json','x') as f:json.dump({'at':now(),'locked':digest('locked.json')},f,indent=2)
    truth,base,events=load()
    ref=vec(base,4)+vec(base,5)
    print('A',ref,'opportunities',[(283+j//4,j%4+1,v) for j,_,v,_ in events],flush=True)
    fields=['id','family','kind','full','later',*names,'up','down','kept']
    counts={'test':{},'random':{}}
    loc={};index={}
    with gzip.open('scores.csv.gz','xt',compresslevel=3) as fs:
        w=csv.writer(fs,lineterminator='\n');w.writerow(fields)
        for b in ('fixed','learned'):
            with (tmp/(b+'.raw')).open('rb') as raw:
                for prev in read('prior-'+b+'.csv.gz'):
                    idx=prev['id']
                    at=raw.tell();record=raw.read(1012)
                    assert len(record)==1012 and struct.unpack_from('<I',record)[0]==idx and sha256(record[4:]).hexdigest()==prev['later']
                    path=memoryview(record)[4:].cast('I')
                    score=assess(path,events,ref)
                    r=[idx,prev['family'],prev['kind'],prev['full'],prev['later'],*score]
                    w.writerow(r);v=dict(zip(fields,r));index[idx]=v;loc[idx]=(b,at)
                    counts['test' if prev['family'] else 'random'].setdefault(prev['full'],v)
                assert raw.read(1)==b''
    roles=bundle['leaders'].copy();results={}
    def order(r):
        q=values(r);p=values(r,'p')
        return (-sum(x>y for x,y in zip(q[2:],ref[8:])),*[-x for x in q[2:][::-1]],*[-x for x in p[2:][::-1]],r['id'])
    for name,group in counts.items():
        rows=list(group.values())
        assert len(rows)==bundle['counts'][name]['unique']
        passed=[r for r in rows if strict(values(r),ref[6:])]
        dist=[Counter(r[k] for r in rows) for k in names]
        stats=dict(count=len(rows),passed=len(passed),both=sum(strict(values(r,'p'),ref[:6]) for r in passed),
                   singles=sum(all(x>y for x,y in zip(exact(values(r))[2:],exact(ref[6:])[2:])) for r in passed),
                   max=[max(c) for c in dist],average=[round(sum(k*v for k,v in c.items())/len(rows),6) for c in dist],
                   more=[sum(v for k,v in c.items() if k>ref[i]) for i,c in enumerate(dist)],
                   reached=[len(rows)-c[0] for c in dist],dist=dist)
        results[name]=stats
        roles[name+'_best']=min(rows,key=order)['id']
        roles[name+'_first']=max(rows,key=lambda r:(r['f1'],r['f3'],r['f4'],r['f5'],r['p1'],r['p5'],-r['id']))['id']
        roles[name+'_five']=max(rows,key=lambda r:(r['f5'],r['f4'],r['f3'],r['f1'],r['p5'],-r['id']))['id']
        roles[name+'_pair']=max(rows,key=lambda r:(r['p5'],r['p4'],r['p3'],r['p1'],r['f5'],-r['id']))['id']
        print(name,{k:v for k,v in stats.items() if k!='dist'},flush=True)
    ids=list(dict.fromkeys(roles.values()));formulas={};prior={}
    for b in ('fixed','learned'):
        for entry in read('prior-'+b+'.csv.gz'):
            if entry['id'] in ids:prior[entry['id']]=entry
        with open(b+'.lst') as f:
            for line in f:
                num=int(line.split(' ',1)[0])
                if num in ids:formulas[num]=list(map(int,line.split()))
    chosen={0:dict(trace=base,score={**dict(zip(names,ref)), 'up':0,'down':0,'kept':ref[-1]})}
    grades=['미당첨','7등','6등','5등','4등','3등','1등']
    with open('rounds.csv','x',encoding='utf-8-sig',newline='') as out:
        w=csv.writer(out)
        w.writerow(['설정','회차','당첨 조','당첨 번호',*[f'A {i}세트' for i in range(1,5)],*[f'새 {i}세트' for i in range(1,5)],
                      'A 첫 2세트','새 첫 2세트','A 첫 4세트','새 첫 4세트','최고 등수 변화'])
        for i in ids:
            b,offset=loc[i]
            with (tmp/(b+'.raw')).open('rb') as f:
                f.seek(offset+4);packet=f.read(1008)
            path=memoryview(packet).cast('I')
            assert sha256(packet).hexdigest()==index[i]['later']
            trace=[]
            for j,(r,g,t) in enumerate(truth):
                a=base[j];v=list(path[4*j:4*j+4])
                assert [n%100 for n in v]==[n%100 for n in a[:4]]
                levels=[level(n,t) for n in v]
                p,z=max(levels[:2]),max(levels);trace.append(v+[p,z])
                w.writerow([i,r,g,f'{t:06d}',*[f'{x:06d}' for x in a[:4]+v],grades[a[4]],grades[p],grades[a[5]],grades[z],
                            '상승' if z>a[5] else '하락' if z<a[5] else '유지'])
            assert vec(trace,4)+vec(trace,5)==[index[i][k] for k in names]
            chosen[i]=dict(trace=trace,score=index[i],prior=prior[i],rule=formulas[i])
    for key,i in roles.items():
        if not key.startswith('group'):
            item=chosen[i];s=item['score']
            print(key,i,values(s,'p'),values(s),'up/down/keep',s['up'],s['down'],s['kept'],'firsts',[j+283 for j,a in enumerate(item['trace']) if a[5]==6])
    outcome=dict(start=bundle['timestamp'],finish=now(),counts=bundle['counts'],steps=bundle['sampled'],retained=bundle['accepted'],
                 stats=results,roles=roles,items=chosen,order=ids,truth=truth,labels=json.loads(Path('labels.json').read_text()))
    with open('results.json','x') as f:json.dump(outcome,f,ensure_ascii=False,separators=(',',':'))
    print('Saved',len(ids),'selected methods',outcome['finish'])
if __name__=='__main__':analyze(sys.argv[1])
