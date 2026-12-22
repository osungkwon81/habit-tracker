import csv,json,hashlib,itertools
from pathlib import Path
from selection import read,metrics,rows,ranked

def grade(n):
    return ['미당첨','7등','6등','5등','4등','3등','1등 포함'][n]
def match(n,t):
    for i in range(6,0,-1):
        if n%10**i==t%10**i:return i
    return 0
def fields(r):
    return [int(r['set'+str(i)]) for i in range(1,5)]
def recalc(nums,t):
    levels=[match(n,t) for n in nums]
    return [max(levels[:2]),max(levels)]
def digest(path):
    return hashlib.sha256(bytes(b for seq in path for n in seq[:4] for b in n.to_bytes(3,'big'))).hexdigest()
def stats(path,start):
    return [sum(p[j]>=i for p in path[start-2:]) for j in (4,5) for i in range(1,7)]
def prepare():
    labels={650000103:'등수 하락 없이 1등 증가',650000063:'전체 1등 최다 · 선정 순위 1위',650000062:'기존 1등 보존 · 18회',
            650000100:'세 구간 분할에서 모두 증가',650000091:'등수 하락 없이 5등 이상 30회',650000081:'6등 이상 72회',650000079:'등수 하락 없이 6등 이상 70회',
            620000329:'단일 설정 1위',630000785:'세 구간 분할 상승 · 투표',630000366:'변경 번호 최소 비교'}
    data=rows(('audit.csv','portfolios.csv','agreement.csv'))
    byid={str(code):dict(name=text) for code,text in labels.items()}
    base=[];truth=[];slot=[]
    for row in read('baseline.csv'):
        r=int(row['round'])
        if r==1:continue
        num=fields(row);t=int(row['actual'])
        assert len(base)==r-2 and recalc(num,t)==[int(row['best2']),int(row['best4'])]
        base.append(num+recalc(num,t));truth.append([int(row['group']),t]);slot.append(int(row['slot']))
    assert len(base)==344
    for filename in ['selected-paths.csv','trend-paths.csv']:
        for r in read(filename):
            key=r['id']
            if key not in byid:continue
            fit=r['fit'];i=int(r['round'])-2
            nums=fields(r)
            view=byid[key].setdefault(fit,[])
            assert len(view)==i and [n%10 for n in nums]==[n%10 for n in base[i][:4]]
            g=recalc(nums,truth[i][1])
            assert g==[int(r['pair']),int(r['all'])]
            view.append(nums+g)
    for r in itertools.chain(read('sensitivity.csv'),read('trend-sensitivity.csv')):
        if r['id'] in byid:
            byid[r['id']]['s'+r['test']]={k:int(v) for k,v in r.items()}
    for r in read('members.csv'):
        if r['id'] in byid and r['fit']=='345':
            byid[r['id']]['members']=fields(r)
    for r in read('trends.csv'):
        if r['id'] in byid:
            byid[r['id']]['masks']=[int(r['firstMask']),int(r['allMask'])]
    output=[]
    for key,rec in byid.items():
        for fit in (345,282):
            path=rec[str(fit)]
            row=data[fit,int(key),2]
            assert len(path)==344 and digest(path)==row['sha256']
            for start in [2,18,157,283]:
                assert stats(path,start)==metrics(data[fit,int(key),start])
            assert all((p[5]>0)==(b[5]>0) and (p[4]>0)==(b[4]>0) for p,b in zip(path,base))
            for i,entry in enumerate(path):
                t=truth[i][1];b=base[i]
                if fit==282 and i+2<=282:continue
                output.append([key,fit,i+2,truth[i][0],f'{t:06d}',slot[i] or '',
                               *[f'{n:06d}' for n in b[:4]],*[f'{n:06d}' for n in entry[:4]],
                               grade(b[4]),grade(entry[4]),grade(b[5]),grade(entry[5]),
                               '유지' if entry[5]==b[5] else '상승' if entry[5]>b[5] else '하락',
                               *[int(entry[j]>=v) for j in (4,5) for v in range(1,7)]])
            if fit==345:
                rec['changes']=[int(row[x]) for x in ['edits','up','down','keep1','add1','lose1']]
                if key in ['650000103','650000063','650000100']:
                    print(key,'hits',stats(path,2),'new first',[i+2 for i,v in enumerate(path) if v[5]==6 and base[i][5]<6],
                          'dropped first',[i+2 for i,v in enumerate(path) if v[5]<6 and base[i][5]==6])
            else:rec['282']=path[281:]
    with open('rounds.csv','x',encoding='utf-8-sig',newline='') as file:
        w=csv.writer(file)
        w.writerow(['실험 번호','규칙 선정 마지막 회차','회차','당첨 조','당첨 번호','끝자리 일치 세트',
                    *[f'A {i}세트' for i in range(1,5)],*[f'후보 {i}세트' for i in range(1,5)],
                    'A 첫 2세트 최고','후보 첫 2세트 최고','A 첫 4세트 최고','후보 첫 4세트 최고','첫 4세트 등수 변화',
                    *[f'후보 {j}세트 {t}' for j in [2,4] for t in ['7등 이상','6등 이상','5등 이상','4등 이상','3등 이상','1등']]])
        w.writerows(output)
    view=dict(base=base,slot=slot,truth=truth,items=byid,order=list(byid))
    with open('selected.json','x') as out:
        json.dump(view,out,separators=(',',':'),ensure_ascii=False)
    for fit in [345,282]:
        for band in [0,62,63,65,66]:
            k=ranked(data,fit,band)[0]
            print(fit,band,k,metrics(data[fit,k,2 if fit==345 else 283]))
    print('Records',len(output))
if __name__=='__main__':prepare()
