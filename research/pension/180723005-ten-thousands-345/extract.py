import csv, gzip, hashlib, json, collections
from pathlib import Path

def read(file):
    with open(file,encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def score(number,win):
    for n in range(5,0,-1):
        if number%10**n==win%10**n:
            return n
    return 0

def label(k):
    return ['미당첨','7등','6등','5등','4등','3등 이상'][k]

def digits(mask):
    return ''.join(str(i) for i in range(10) if mask>>i & 1)

def grade(sets,win):
    return max(score(num,win) for num in sets)

def index_score(row,metric):
    return (-int(row[metric]),-int(row['sum4']),int(row['id']))

def assemble():
    plan=json.loads(Path("plan.json").read_text())
    win=[0]
    for r in read_history():
        assert int(r[0])==len(win) and len(r[2])==6
        win.append(int(r[2][-5:]))
    assert len(win)==346
    files=['','expanded-','cross-','widths-','four-stage-']
    roster={}
    for prefix in files:
        for row in read(prefix+'audit.csv'):
            assert row['id'] not in roster
            roster[row['id']]=dict(row,prefix=prefix)
    regular=read('joint-all.csv')+read('joint-widths.csv')
    full=[r for r in read('four-stage-stress.csv') if r['test']=='2']
    perfect=min(full,key=lambda r:index_score(r,'both10'))['id']
    flexible=min(full,key=lambda r:index_score(r,'both8'))['id']
    stable=min(regular,key=lambda r:index_score(r,'both8'))['id']
    nine=min([r for r in regular if int(r['original'])==9], key=lambda r:index_score(r,'both9'))['id']
    original=min(full,key=lambda r:int(r['id']))['id']
    selected={flexible:"10회 후보 중 8회 이상 유지율 1위",stable:"기간·동점 변화에도 8회 유지",perfect:"10회 유지율 1위",nine:"3단계에서 9회 유지율 1위",original:"10회 후보 중 가장 작은 번호"}
    assert len(selected)==5 and len({roster[k]['sha256'] for k in selected})==5
    counts={}
    for name,cond in [('all',lambda r:r['four']=='10'),('nine',lambda r:r['four']=='9')]:
        comp=[r for r in roster.values() if cond(r)]
        counts[name]=[len(comp),len({r['sha256'] for r in comp}),len({r['bits'] for r in comp})]
    fx={int(row['round']):{k:int(v) for k,v in row.items()} for row in read("fixed.csv")}
    assert sorted(fx)==list(range(2,346))
    opps=[r for r,v in fx.items() if v['first4']==4]
    assert opps==[150,212,226,277,281,283,302,304,305,334]
    cases={}
    pathmap={}
    for prefix in files:
        wanted={k for k in selected if roster[k]['prefix']==prefix}
        if not wanted:
            continue
        with gzip.open(prefix+"paths.csv.gz",'rt') as inp:
            for d in csv.DictReader(inp):
                if d['id'] in wanted:
                    case=pathmap.setdefault(d['id'],{})
                    r=int(d['round'])
                    assert r not in case
                    case[r]=d
    variations={r['id']:r for r in regular+full}
    records=[]
    for k,title in selected.items():
        spec=roster[k]
        hitbits=0
        data=[]
        digest=hashlib.sha256()
        fields=['first','second','third'] if 't' in spec else ['first','second']
        config=[]
        for key in ('p','q','s','t'):
            if key not in spec: continue
            item=int(spec[key])
            config.append([plan['groups'][item//128],[8,12,16,24,32,52,90,156][item//16%8],item//2%8, item%2,item])
        for r in range(2,346):
            d=pathmap[k][r]; correct=win[r]
            sets=[int(d['set'+str(i)]) for i in range(1,5)]
            assert [v%10000 for v in sets]==[fx[r]['suffix'+str(i)] for i in range(1,5)]
            assert len({v%10 for v in sets})==4
            masks=[[int(d[f+str(i)]) for i in range(1,5)] for f in fields]
            for i,n in enumerate(sets):
                keep=1023
                for j,stage in enumerate(masks):
                    assert keep&stage[i]==stage[i] and len(digits(stage[i]))==int(spec['w'+str(j+1)])
                    keep=stage[i]
                assert keep>>(n//10000)&1
            digest.update(bytes(v//10000 for v in sets))
            g2,g4=grade(sets[:2],correct),grade(sets,correct)
            for g,count in [(g2,2),(g4,4)]:
                assert min(g,4)==fx[r]['first'+str(count)] and int(g==5)==int(d['hits'+str(count)])
            slot=fx[r]['eligibleSlot']
            if g4==5:hitbits|=1<<opps.index(r)
            if slot:
                assert sets[slot-1]%10000==correct%10000
            data.append([sets,g2,g4,masks])
            records.append([k,r,f'{correct:05d}',*[f'{v:05d}' for v in sets],label(g2),label(g4),
                            *[int(g>=threshold) for g in [g2,g4] for threshold in range(1,6)],slot or '',
                            *[digits(stage[slot-1]) if slot else '' for stage in masks],*(['']*(3-len(fields)))])
        assert hitbits==int(spec['bits']) and digest.hexdigest()==spec['sha256']
        for start,length,target in [(2,344,[[87,16,6,4],[192,37,13,10]]),(18,328,[[85,16,6,4],[186,36,13,10]])]:
            assert [[sum(v[pos]>=t for v in data[start-2:]) for t in range(1,5)] for pos in [1,2]]==target
        var={name:int(v) for name,v in variations[k].items() if name!='id'}
        cases[k]=dict(title=title,data=data,config=config,var=var)
        print(k,title,"2 / 4",spec['two'],spec['four'],"kept",round(100*var['both8']/var['n'],3),"%, hits",[r for r in opps if data[r-2][2]==5])
    with open('rounds.csv','x',encoding='utf-8-sig',newline='') as out:
        w=csv.writer(out)
        w.writerow(['실험 번호','회차','당첨 끝 다섯 자리','세트 1','세트 2','세트 3','세트 4','첫 2세트 최고 등수','첫 4세트 최고 등수',
                    *[f'첫 {n}세트 {t}등 이상' for n in [2,4] for t in range(7,2,-1)],
                    '끝 네 자리 일치 세트','해당 세트 1차 후보 숫자','해당 세트 2차 후보 숫자','해당 세트 3차 후보 숫자'])
        w.writerows(records)
    payload=dict(win=win,opps=opps,slots=[fx[r]['eligibleSlot'] for r in opps],counts=counts,
                 stableCount=sum(r['n']==r['both8'] for r in regular),cases=cases,order=list(selected))
    with open('selected.json','x') as out:
        json.dump(payload,out,ensure_ascii=False,separators=(',',':'))
    print(counts,'rows',len(records))
def read_history():
    return [s.split() for s in Path("../unified-500-345/history.txt").read_text().splitlines()[1:]]
if __name__=="__main__":
    assemble()
