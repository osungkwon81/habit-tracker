from pathlib import Path
from hashlib import sha256
import csv,json
original=Path('../raise-a-345/baseline.csv')
source=Path('../unified-500-345/history.txt')
def digest(path):
    with open(path,'rb') as f:return sha256(f.read()).hexdigest()
def init():
    assert digest(original)=='51b0cf4c25959612b480cf653397d3bdb42031062527e6b0a5146ca5a8d25f16'
    assert digest(source)=='f90e90deada800422683b48f0ed8438b9e4edb76736454834a6cfaff66717c73'
    with source.open() as f:
        it=csv.DictReader(f,delimiter='\t')
        y=[None]+[next(it) for _ in range(282)]
    with open('history.dat','x') as f:
        for r in range(1,283):
            assert int(y[r]['round'])==r
            print(r,y[r]['number'],file=f)
    counts=[[0]*4 for _ in range(4)]
    with original.open() as f,open('endings.dat','x') as out:
        for row in csv.DictReader(f):
            r=int(row['round'])
            if r<31:continue
            endings=[row['set'+str(i)][-2:] for i in range(1,5)]
            assert len(set(v[-1] for v in endings))==4
            print(r,*endings,file=out)
            if r<=282:
                assert y[r]['number']==row['actual']
                for i,(p,d) in enumerate([(2,1),(2,2),(4,1),(4,2)]):
                    counts[(r-31)//63][i]+=any(n[-d:]==y[r]['number'][-d:] for n in endings[:p])
    with open('inputs.json','x') as out:
        json.dump({str(p):digest(p) for p in [source,original,'history.dat','endings.dat']},out,indent=2)
    print(counts)
if __name__=='__main__':init()
