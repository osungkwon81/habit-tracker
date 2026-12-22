from pathlib import Path
import csv,hashlib,json,sys,datetime

prior=Path('../raise-a-345')
sources={'660002719':'exact-paths.csv','650000063':'selected-paths.csv','650000103':'trend-paths.csv'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify():
    expected={x.split()[1]:x.split()[0] for x in (prior/'manifest.sha256').read_text().splitlines()}
    take=[*sources.values(),'baseline.csv','frozen.csv','members.csv','agreement-rules.csv',
          'Data.java','Search.java','Batch.java','Agreement.java','Portfolio.java','Trend.java']
    for name in take:assert sha(prior/name)==expected[name],name
    return {name:expected[name] for name in take}
def numbers(v):
    return [int(v['set'+str(i)]) for i in range(1,5)]
def level(x,y):
    return next(k for k in range(6,-1,-1) if x%10**k==y%10**k)
def collect(lo,hi):
    data={}
    with (prior/'baseline.csv').open() as src:
        for r in csv.DictReader(src):
            k=int(r['round'])
            if k==lo-1:prev=int(r['actual'])
            if k<lo:continue
            if k>hi:break
            data[k]=[[k,prev],numbers(r),[int(r['group']),int(r['actual'])]]
            prev=int(r['actual'])
    for id,filename in sources.items():
        history={}
        with (prior/filename).open() as src:
            for r in csv.DictReader(src):
                if r['fit']!='282' or r['id']!=id:continue
                k=int(r['round'])
                if k<lo:continue
                if k>hi:break
                assert k not in history
                history[k]=numbers(r)
        assert set(history)==set(data)
        for k in data:data[k].insert(-1,history[k])
    assert list(data)==list(range(lo,hi+1))
    return data
def write(data,name):
    with open(name+'.dat','x') as out,open(name+'-truth.dat','x') as truth:
        for k,row in data.items():
            assert len(row)==6
            digits=[v%10 for v in row[1]]
            assert len(set(digits))==4
            for arm in row[1:-1]:
                assert all(0<=v<1000000 for v in arm)
                assert [v%10 for v in arm]==digits
            print(*sum(row[:-1],[]),file=out)
            print(k,*row[-1],file=truth)

if __name__=='__main__':
    assert sys.argv[1]=='train'
    hashes=verify()
    train=collect(2,282)
    write(train,'train')
    with open('input.json','x') as file:
        json.dump(dict(source=hashes,order=['A',*sources],fit=282,rounds=[2,282],train=sha('train.dat'),
                       labels=sha('train-truth.dat'),created=datetime.datetime.now(datetime.timezone.utc).isoformat()),file,indent=2)
    for k in range(1,5):
        print(['A',*sources][k-1],[[sum(max(level(v,row[-1][1]) for v in row[k][:n])>=d for row in train.values()) for d in range(1,7)] for n in (2,4)])
