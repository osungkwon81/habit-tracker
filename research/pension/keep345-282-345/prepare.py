import csv,hashlib,json
from pathlib import Path
src=Path('../unified-500-345/history.txt')
benchmark=Path('../raise-a-345/baseline.csv')
def sha(p):
    with open(p,'rb') as f:return hashlib.sha256(f.read()).hexdigest()
def build():
    assert sha(src)=='f90e90deada800422683b48f0ed8438b9e4edb76736454834a6cfaff66717c73'
    assert sha(benchmark)=='51b0cf4c25959612b480cf653397d3bdb42031062527e6b0a5146ca5a8d25f16'
    with src.open() as f:
        it=csv.DictReader(f,delimiter='\t')
        records=[None]+[next(it) for _ in range(282)]
    with open('past.dat','x') as out:
        for r,x in enumerate(records[1:],1):
            assert int(x['round'])==r
            print(r,x['number'],file=out)
    with benchmark.open() as f:raw=list(csv.DictReader(f))
    files=[src,benchmark,Path('past.dat')]
    for length in (3,4,5):
        target=Path(f'tail{length}.dat');files.append(target)
        scores=[[0,0] for _ in range(4)]
        with target.open('x') as out:
            for i,row in enumerate(raw,1):
                assert int(row['round'])==i
                if i<31:continue
                t=[row['set'+str(k)][-length:] for k in range(1,5)]
                assert len(set(x[-1] for x in t))==4
                print(i,*t,file=out)
                if i<=282:
                    assert records[i]['number']==row['actual']
                    for j,v in enumerate((2,4)):scores[(i-31)//63][j]+=row['actual'][-length:] in t[:v]
        print(length,scores)
    with open('inputs.json','x') as f:json.dump({str(p):sha(p) for p in files},f,indent=2)
if __name__=='__main__':build()
