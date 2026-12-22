from counts import *

def combine():
    ids=[0]+[int(x.split()[0]) for x in (ROOT/'retrospective-locked.txt').read_text().splitlines()]
    combined={i:[{},{}] for i in ids}
    for h,name in enumerate(('A','B')):
        for row in csv_rows(name+'.csv'):
            rr=row['round']
            if row['method']==0 and rr<=156:combined[0][h][rr]=row
    for row in csv_rows('earlier.csv'):
        k,h,rr=row.pop('method'),row.pop('panel'),row.pop('round')
        assert k!=0 and rr not in combined[k][h]
        combined[k][h][rr]=row
    result={}
    for i,ab in combined.items():
        for block in ab:
            assert sorted(block)==list(range(18,157))
            for row in block.values():row['total']=row['seventh']+row['sixth']
        data={rr:sums([z[rr] for z in ab]) for rr in range(18,157)}
        allrows=sums(data.values())
        assert allrows['n']==45056*139
        result[i]=dict(all=allrows,A=sums(ab[0].values()),B=sums(ab[1].values()),
            improved=all(allrows[f]>result[0]['all'][f] for f in ['any','total']) if i else False)
    return result

if __name__=='__main__':
    stats=combine()
    for k,e in stats.items():
        row=e['all']
        print(k,e['improved'],*[round(rate(row,f),3) for f in ['any','total','seventh','sixth','multi']],row['first'])
    save("earlier.json",stats)
