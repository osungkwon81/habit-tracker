from assemble import grade,fields,recalc,digest,stats
from selection import metrics,read,ranked
import csv

def extra(d,st,online):
    k='660002719'
    num=int(k)
    record={'name':'2세트와 4세트 모두 개별 등수별 증가'}
    for v in read('exact-paths.csv'):
        r=int(v['round'])
        n=fields(v)
        mode=v['fit']
        path=record.setdefault(mode,[])
        assert len(path)==r-2 and v['id']==k
        assert [x%10 for x in n]==[x%10 for x in d['base'][r-2][:4]]
        levels=recalc(n,d['truth'][r-2][1])
        assert levels==[int(v['pair']),int(v['all'])]
        path.append(n+levels)
    for cut in (345,282):
        path=record[str(cut)]
        row=st[cut,num,2]
        assert len(path)==344 and digest(path)==row['sha256']
        assert all(stats(path,b)==metrics(st[cut,num,b]) for b in [2,18,157,283])
    row=st[345,num,2]
    record['changes']=[int(row[x]) for x in ('edits','up','down','keep1','add1','lose1')]
    record['282']=record['282'][281:]
    shifts=[v for v in read('exact-sensitivity.csv') if v['fit']=='345' and v['shift']!='0']
    record['shifts']=[[int(v['shift']),*metrics(v)[7:]] for v in shifts]
    assert len(shifts)==6
    d['items'][k]=record
    d['order'].insert(0,k)
    print('Exact new firsts',[i+2 for i,r in enumerate(record['345']) if r[5]==6 and d['base'][i][5]!=6])
    counts={}
    for r in read('scores.csv'):
        if r['id']=='0':counts[int(r['from'])]=metrics(r)
    def exclusive(v):
        return [n-v[i+1] if i%6!=5 else n for i,n in enumerate(v)]
    def hit(v,b,first_two):
        q=exclusive(metrics(v));a=exclusive(counts[b])
        return (all(q[i]>a[i] for j in ([7,1] if first_two else [7]) for i in range(j,j+5))
                and v['f7']==str(counts[b][6]) and v['p7']==str(counts[b][0]))
    order=ranked(st,345)
    passes=[i for i in order if all(hit(st[345,i,b],b,False) for b in (2,18))]
    both=[i for i in passes if all(hit(st[345,i,b],b,True) for b in (2,18))]
    unchanged=[i for i in both if st[345,i,2]['down']=='0']
    stream={ (r['id'],int(r['from'])):r for r in online }
    assert passes[0]==650000063 and both[0]==num
    assert not any(all(hit(stream[i,b],b,False) for b in (2,18)) for i,f in stream if f==2)
    unique=lambda keys:len({st[345,i,2]['sha256'] for i in keys})
    matches=[unique(group) for group in [passes,both,unchanged]]
    print("Exact four, both, both with zero losses",matches)
    return matches

def write_csv(d):
    with open('rounds.csv',encoding='utf-8-sig',newline='') as old, open('comparisons.csv','x',encoding='utf-8-sig',newline='') as new:
        reader=csv.reader(old)
        writer=csv.writer(new)
        writer.writerow(next(reader))
        key=d['order'][0]
        for fit,start in [(345,2),(282,283)]:
            for r,row in enumerate(d['items'][key][str(fit)],start):
                g,t=d['truth'][r-2]
                a=d['base'][r-2]
                writer.writerow([key,fit,r,g,f'{t:06d}',d['slot'][r-2] or '',
                               *[f'{n:06d}' for n in a[:4]+row[:4]],
                               grade(a[4]),grade(row[4]),grade(a[5]),grade(row[5]),
                               '유지' if row[5]==a[5] else '상승' if row[5]>a[5] else '하락',
                               *[int(row[j]>=v) for j in (4,5) for v in range(1,7)]])
        writer.writerows(reader)
