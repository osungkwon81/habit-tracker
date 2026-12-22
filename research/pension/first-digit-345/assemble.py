from pathlib import Path
import hashlib, json, csv
from collections import Counter, defaultdict

def read(name):
    with open(name,encoding='utf-8-sig') as f:
        yield from csv.DictReader(f)
def number(row):
    return [int(row[f'set{i}']) for i in range(1,5)]
def mark(g,t):
    for i in range(6,0,-1):
        if g%10**i==t%10**i:return i
    return 0
def digits(x):
    return ''.join(str(v) for v in range(10) if x>>v&1)
def grade(n):
    return ['미당첨','7등','6등','5등','4등','3등','1등 포함'][n]
def convert(r):
    return {k:int(x) for k,x in r.items() if k!='id'}
def pack():
    base=['423041347470716','408196128893']
    draws=[None]+list(read("locked.csv"))
    assert len(draws)==346 and all(int(v["round"])==i for i,v in enumerate(draws) if i>0)
    truth=[None]+[[int(v['group']),int(v['number'])] for v in draws[1:]]
    names={"65425947030636":"두 방식 모두 유지한 4단계", "48186972924":"A에서 변형에 강한 3단계",
           "25235368854":"B에서 변형에 강한 3단계","47404006140":"A의 3단계 최소 번호","6698801916":"B의 3단계 최소 번호","372080540":"두 방식에서 7회 맞힌 2단계"}
    details={r['id']:r for r in read("candidates.csv") if r['id'] in names}
    n=372080540-300000001
    details["372080540"]={"p":n//6//4096,"q":n//6%4096,"s":-1,"t":-1,"w1":n%6+2,"w2":1,"w3":1}
    confirmed={r['id']:convert(r) for r in read('confirmed.csv')}
    check={r['id']:convert(r) for r in read('screen.csv') if r['test']=='0' and r['id'] in names}
    cfg=json.loads(Path("methods.json").read_text())
    candidates={}
    for k,name in names.items():
        c=details[k]
        spec=[]
        for j,f in enumerate(['p','q','s','t']):
            p=int(c[f])
            if p==-1:break
            spec.append([p,cfg['family'][p//128],cfg['windows'][p//16%8],p%2,int(c.get('w'+str(j+1),1))])
        candidates[k]={'name':name,'rule':spec,'stress':confirmed.get(k),'ties':check.get(k),'data':[[],[]]}
    counts=defaultdict(Counter)
    real=[{},{}]
    for r in read("audit.csv"):
        if r['id']==r['canonical'] and int(r['hits'])==10-2*int(r['arm']):
            counts[int(r['arm'])][r['depth']]+=1
    csv_data=[]
    for row in read("finalists.csv"):
        arm=int(row["arm"]);r=int(row["round"]);k=row['id']
        club="AB"[arm];rec=candidates[k]
        t=truth[r][1]
        values=number(row)
        assert len(rec['data'][arm])==r-2
        assert [x%100000 for x in values]==[int(draws[r][club+str(j)]) for j in range(1,5)]
        assert len({x%10 for x in values})==4
        scores=[mark(x,t) for x in values]
        two,four=max(scores[:2]),max(scores)
        assert [two,four]==[int(row['best2']),int(row['best4'])]
        assert [min(two,5),min(four,5)]==[int(draws[r][club+str(j)+'best']) for j in (2,4)]
        stages=[[int(row[f'stage{j+1}{s+1}']) for s in range(4)] for j in range(len(rec['rule']))]
        for j,stage in enumerate(stages):
            for s,m in enumerate(stage):
                assert len(digits(m))==rec['rule'][j][-1] and str(values[s]//100000) in digits(m)
                if j:assert m&stages[j-1][s]==m
        rec['data'][arm].append([values,two,four,stages])
        slot=scores.index(four)+1 if four>=5 else 0
        csv_data.append([club,base[arm],k,r,truth[r][0],f'{t:06d}',*[f'{v:06d}' for v in values],grade(two),grade(four),
                         *[int(g>=threshold) for g in (two,four) for threshold in range(1,7)],slot or '',
                         *[digits(stage[slot-1]) if slot else '' for stage in stages[:-1]],*['']*(4-len(stages)),
                         str(values[slot-1]//100000) if slot else ''])
        if k=='65425947030636' and four==6:real[arm][r]=slot
    assert len(csv_data)==4128
    for a in range(2):
        assert list(real[a])==[150,212,226,277]+([281] if a==0 else [])+[283,302,304]+([305] if a==0 else [])+[334]
    for k,rec in candidates.items():
        for a,data in enumerate(rec['data']):
            assert len(data)==344
            for low,reference in [(2,[[87,16,6,4,4],[192,37,13,10,10-2*a]]),(18,[[85,16,6,4,4],[186,36,13,10,10-2*a]])]:
                assert [[sum(d[j]>=h for d in data[low-2:]) for h in range(1,6)] for j in [1,2]]==reference
    for arm in [0,1]:
        for k in names:
            data=candidates[k]['data'][arm]
            print(arm,k,*[sum(d[j]==6 for d in data) for j in [1,2]],'per82',[sum(d[2]==6 for d in data[i:i+82]) for i in range(16,344,82)])
    temporal=list(read('temporal.csv'))
    for a,mask in enumerate([1023,751]):
        for t in range(3):
            x=next(d for d in temporal if int(d['arm'])==a and int(d['tier'])==t)
            candidates_train=[(int(row['bits'])&mask&31,int(row['firstId'])) for row in read('patterns.csv') if int(row['stage'])==t]
            _,chosen=min(candidates_train,key=lambda u:(-bin(u[0]).count('1'),-bin(u[0]&139).count('1'),u[1]))
            assert int(x['id'])==chosen
    forward=[[[],[]],[[],[]]]
    for row in read('forward.csv'):
        a=int(row['arm']);u=int(row['updated']);r=int(row['round'])
        data=forward[a][u]
        assert r==283+len(data)
        vals=number(row);g=[mark(n,truth[r][1]) for n in vals]
        assert [n%100000 for n in vals]==[int(draws[r]['AB'[a]+str(k)]) for k in range(1,5)]
        assert [max(g[:2]),max(g)]==[int(row['best2']),int(row['best4'])]
        data.append([row['id'],vals,max(g[:2]),max(g)])
    assert all(len(d)==63 for arm in forward for d in arm)
    print('deduplicated',dict(counts))
    with open('rounds.csv','x',encoding='utf-8-sig',newline='') as out:
        w=csv.writer(out)
        w.writerow(['방식','끝 다섯 자리 기준','맨 앞자리 규칙','회차','당첨 조','당첨번호',*[f'세트 {i}' for i in range(1,5)],'첫 2세트 최고 등수','첫 4세트 최고 등수',
                    *[f'첫 {n}세트 {label}' for n in (2,4) for label in ['7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등']],
                    '끝 다섯 자리 일치 세트','해당 세트 1차 후보','해당 세트 2차 후보','해당 세트 3차 후보','해당 세트 최종 맨 앞자리'])
        w.writerows(csv_data)
    payload={'base':base,'order':list(names),'candidates':candidates,'truth':truth,'events':list(real[0]),'forward':forward,'counts':dict(counts)}
    with open('selected.json','x') as out:
        json.dump(payload,out,ensure_ascii=False,separators=(',',':'))
if __name__=='__main__':pack()
