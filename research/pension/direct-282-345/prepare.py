from pathlib import Path
from hashlib import sha256
import csv,json
old=Path('../raise-a-345/baseline.csv')
source=Path('../unified-500-345/history.txt')
def hashfile(p):
    with open(p,'rb') as f:return sha256(f.read()).hexdigest()
def grade(v,y):
    return next(n for n in range(6,-1,-1) if v%10**n==y%10**n)
def freeze_inputs():
    assert hashfile(old)=='51b0cf4c25959612b480cf653397d3bdb42031062527e6b0a5146ca5a8d25f16'
    assert hashfile(source)=='f90e90deada800422683b48f0ed8438b9e4edb76736454834a6cfaff66717c73'
    with source.open() as f:
        it=csv.DictReader(f,delimiter='\t')
        past=[next(it) for _ in range(282)]
    assert all(int(x['round'])==i+1 for i,x in enumerate(past))
    with open('past.dat','x') as out:
        for i,x in enumerate(past,1):print(i,x['number'],file=out)
    with old.open() as f,open('units.dat','x') as out:
        rows=csv.DictReader(f)
        for i in range(1,346):
            x=next(rows);assert int(x['round'])==i
            if i<=282:assert x['actual']==past[i-1]['number']
            if i<2:continue
            unit=[x['set'+str(k)][-1] for k in range(1,5)]
            assert len(set(unit))==4 and all(s.isdigit() for s in unit)
            print(i,*unit,file=out)
    with open('inputs.json','x') as f:
        json.dump({str(p):hashfile(p) for p in [source,old,'past.dat','units.dat']},f,indent=2)
    print('Prepared',len(past),'historical draws and 344 ordered groups of units')
if __name__=='__main__':freeze_inputs()
