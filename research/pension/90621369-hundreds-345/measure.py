import csv,json,hashlib,math
from pathlib import Path
from statistics import median
def rows(name):
    with open(name,encoding='utf-8-sig') as file:
        for r in csv.DictReader(file):yield {k:int(v) if k!='seconds' else float(v) for k,v in r.items()}
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(name,obj):
    with open(name,'x') as f:json.dump(obj,f,ensure_ascii=False,separators=(',',':'))
def read(name):return json.loads(Path(name).read_text())
focus=[141183817,156740317,156236598,141183807,110143924,170000006]
def parts(s):return [[s[c+str(j+1)] for j in range(n)] for c,n in [('b',4),('t',3),('q',4)]]
def band(k,n,comp):
    def bound(test):
        a,b=0.0,1.0
        for _ in range(55):
            m=(a+b)/2
            if test(m):a=m
            else:b=m
        return (a+b)/2
    def cdf(i,p):return sum(math.comb(n,j)*p**j*(1-p)**(n-j) for j in range(i+1))
    alpha=.025/comp
    return [0 if k==0 else bound(lambda p:cdf(k-1,p)>1-alpha),1 if k==n else bound(lambda p:cdf(k,p)>alpha)]
def measure():
    fixed={v['round']:v for v in rows('fixed.csv')}
    hist=[0]+[int(row.split()[2][-3:]) for row in Path('../unified-500-345/history.txt').read_text().splitlines()[1:]]
    seven=[0,0]+[fixed[r]['seven'] for r in range(2,346)]
    six=[0,0]+[fixed[r]['six'] for r in range(2,346)]
    ok=[r for r in range(2,346) if six[r]]
    assert len(hist)==346 and len(ok)==37 and sum(six[18:])==36 and sum(seven[18:])==186
    models={v['id']:dict(cfg=v,hits=[],paths=[],kept=[],short=0) for kind in ['blend','filter','forward'] for v in rows(kind+'-models.csv')}
    locked={s['id']:s['train'] for s in rows('frozen.csv')}
    assert len(models)==109 and len(locked)==24
    for name in ['predictions.csv','forward.csv']:
        for v in rows(name):
            r=v['round'];d=models[v['id']]
            assert r==len(d['paths'])+2
            p=[v[f'set{j}'] for j in range(1,5)]
            kept=[v[f'keep{j}'] for j in range(1,5)]
            assert [x%100 for x in p]==[fixed[r][f'suffix{j}'] for j in range(1,5)]
            for x,k in zip(p,kept):
                assert 0<=x<1000 and k.bit_count()==d['cfg']['keep'] and k>>(x//100)&1
                if x%100==hist[r]%100 and k>>(hist[r]//100)&1 and r>=18:d['short']+=1
            assert [sum(x%n==hist[r]%n for x in p) for n in [10,100,1000]]==[seven[r],six[r],v['five']]
            if v['five']:d['hits'].append(r)
            d['paths'].append(p);d['kept'].append(kept)
    for i,e in models.items():
        s=e['cfg'];hits=e['hits']
        def count(a,b):return sum(a<=r<=b for r in hits)
        assert len(e['paths'])==344 and len(hits)==s['full'] and count(18,345)==s['all']
        assert [r for j,r in enumerate(ok) if s['bits']>>j&1]==hits
        for (a,n),v in zip([(18,82),(157,63),(2,86)],parts(s)):
            assert [count(j,j+n-1) for j in range(a,346,n)]==v
        e['last16']=count(330,345);e['last52']=count(294,345);e['late']=count(157,345)
        if i in locked:
            assert count(18,156)==locked[i]
            e['ci']=[band(e['late'],27,c) for c in (1,24)]
    stress={i:[[],[]] for i in models}
    for v in rows('sensitivity.csv'):
        if v['trial']!=40:stress[v['id']][int(v['trial']<81)].append(v)
    for i,t in stress.items():
        if not t[0]:continue
        assert [len(k) for k in t]==[256,80]
        for k,values in zip(['ties','windows'],t):
            hits=[v['all'] for v in values]
            models[i][k]=[sum(v['rising'] for v in values),sum(v['rate'] for v in values),min(hits),max(hits)]
    for v in rows('stability.csv'):
        i=v['id']
        if i not in models:continue
        e=models[i]
        a=[v[k] for k in ('tiesRise','tiesRate','minTies','maxTies')]
        b=[v[k] for k in ('windowsRise','windowsRate','minWindows','maxWindows')]
        assert e.get('ties',a)==a and e.get('windows',b)==b and v['bits']==e['cfg']['bits']
        e.update(ties=a,windows=b)
    with open('rounds.csv','x',encoding='utf-8-sig',newline='') as file:
        w=csv.writer(file)
        w.writerow(['방식','회차','정답 끝 세 자리','세트 1','세트 2','세트 3','세트 4','7등 이상','6등 이상','5등 이상','결과','끝 두 자리 일치 세트의 백의 자리 후보'])
        for i in focus:
            e=models[i]
            for r in range(2,346):
                p=e['paths'][r-2];candidates=''
                if six[r]:
                    j=next(j for j,x in enumerate(p) if x%100==hist[r]%100)
                    candidates=' '.join(str(x) for x in range(10) if e['kept'][r-2][j]>>x&1)
                five=int(hist[r] in p)
                w.writerow([i,r,f'{hist[r]:03}',*[f'{x:03}' for x in p],seven[r],six[r],five,'5등 이상' if five else '6등' if six[r] else '7등' if seven[r] else '미당첨',candidates])
            print(i,e['short'],e['hits'],e['last16'],e['last52'],e.get('ties'),e.get('windows'))
    print('Early',sum(models[i]['late'] for i in locked),'wins from',len(locked),'methods. Different 4-set paths',len({digest_ for digest_ in (str(e['paths']) for e in models.values())}))
    save('measured.json',dict(models=models,locked=locked,hist=hist,seven=seven,six=six))
if __name__=='__main__':measure()
