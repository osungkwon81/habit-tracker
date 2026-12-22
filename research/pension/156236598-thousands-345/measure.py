import json, csv, gzip, hashlib, math
from pathlib import Path
focus=[180723005,225369405,180395324,184480294,184193655,175002288]
def rows(name):
    with open(name) as file:
        for row in csv.DictReader(file):yield {k:int(v) for k,v in row.items()}
def load(name):return json.loads(Path(name).read_text())
def write(name,obj):
    with open(name,'x') as file:json.dump(obj,file,ensure_ascii=False,separators=(',',':'))
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def parts(s):return [[s[key+str(i+1)] for i in range(n)] for key,n in [('b',4),('t',3),('q',4)]]
def interval(x,alpha):
    def bound(test):
        a,b=0.,1.
        for _ in range(50):
            m=(a+b)/2
            if test(m):a=m
            else:b=m
        return (a+b)/2
    def cdf(k,p):return sum(math.comb(10,i)*p**i*(1-p)**(10-i) for i in range(k+1))
    return [0 if x==0 else bound(lambda p:cdf(x-1,p)>1-alpha/2),1 if x==10 else bound(lambda p:cdf(x,p)>alpha/2)]
def measure():
    fixed={x['round']:x for x in rows('fixed.csv')}
    actual=[0]+[int(line.split()[2][-4:]) for line in Path('../unified-500-345/history.txt').read_text().splitlines()[1:]]
    opportunities=[r for r,z in fixed.items() if z['five']]
    models={z['id']:z for file in ('stage-candidates','blend-candidates','later') for z in rows(file+'.csv')}
    audit={z['id']:z for z in rows('audit.csv')}
    joint={z['id']:z for z in rows('joint.csv')}
    old={z['id']:z['bits'] for z in rows('locked.csv')}
    data={i:dict(paths=[],kept=[],hits=[]) for i in focus}
    assert len(opportunities)==13 and len(models)==501 and len(joint)==468 and len(old)==32
    for i,z in models.items():
        h=[r for j,r in enumerate(opportunities) if z['bits']>>j&1]
        assert len(h)==z['all']==audit[i]['hits'] and z['bits']==audit[i]['bits']
        for (lo,n),items in zip([(18,82),(157,63),(2,86)],parts(z)):
            assert items==[sum(a<=r<a+n for r in h) for a in range(lo,346,n)]
        if i in joint:assert sum(joint[i]['frequency'+str(k)] for k in range(14))==20480
        if i in old:
            assert z['bits']&7==old[i]
            z['train']=old[i].bit_count()
            z['late']=sum(parts(z)[1])
            z['bands']=[interval(z['late'],.05/c) for c in (1,32)]
    with gzip.open('paths.csv.gz','rt') as file:
        for row in csv.DictReader(file):
            i=int(row['id'])
            if i not in data:continue
            r=int(row['round']);e=data[i];base=fixed[r]
            assert len(e['paths'])+2==r
            paths=[int(row['set'+str(j)]) for j in range(1,5)]
            kept=[int(row['keep'+str(j)]) for j in range(1,5)]
            assert [p%1000 for p in paths]==[base['triple'+str(j)] for j in range(1,5)]
            assert all(k.bit_count()==models[i]['keep'] and k>>(p//1000)&1 for k,p in zip(kept,paths))
            assert [sum(v%mod==actual[r]%mod for v in paths) for mod in [10,100,1000,10000]]==[base['seven'],base['six'],base['five'],int(row['four'])]
            e['paths'].append(paths);e['kept'].append(kept)
            if actual[r] in paths:e['hits'].append(r)
    with open('rounds.csv','x',encoding='utf-8-sig',newline='') as file:
        out=csv.writer(file)
        out.writerow(['방법','회차','정답 끝 네 자리','세트 1','세트 2','세트 3','세트 4','7등 이상','6등 이상','5등 이상','4등 이상','최고 등수 구간','5등 이상 세트의 천의 자리 후보'])
        for i,e in data.items():
            assert len(e['paths'])==344 and e['hits']==[r for j,r in enumerate(opportunities) if models[i]['bits']>>j&1]
            short=[]
            for r,b in fixed.items():
                p=e['paths'][r-2];candidates=''
                if b['five']:
                    j=next(j for j,x in enumerate(p) if x%1000==actual[r]%1000)
                    k=e['kept'][r-2][j]
                    candidates=' '.join(str(x) for x in range(10) if k>>x&1)
                    if k>>(actual[r]//1000)&1:short.append(r)
                four=int(actual[r] in p)
                grade='4등 이상' if four else '5등' if b['five'] else '6등' if b['six'] else '7등' if b['seven'] else '미당첨'
                out.writerow([i,r,f'{actual[r]:04}',*[f'{x:04}' for x in p],b['seven'],b['six'],b['five'],four,grade,candidates])
            assert len(short)==audit[i]['kept']
            e['short']=short
            print(i,short,e['hits'],round(100*joint[i]['rising']/20480,2))
    levels={k:[0,0]+[v[k] for v in fixed.values()] for k in ['seven','six','five']}
    print('rates',[(k,sum(v[18:]),sum(v[157:]),sum(v[330:])) for k,v in levels.items()])
    print('early',sum(models[i]['late'] for i in old),[i for i in old if models[i]['t1']<models[i]['t2']<models[i]['t3']])
    print('distinct',len(set(models[i]['bits'] for i in joint)),len(set(models[i]['bits'] for i in joint if audit[i]['level']==2)))
    write('measured.json',dict(models=models,audit=audit,joint=joint,old=list(old),data=data,levels=levels,actual=actual,opportunities=opportunities))
if __name__=='__main__':measure()
