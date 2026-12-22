from pathlib import Path
import csv,hashlib,json
prev=Path('../install-a-345')
adaptive=Path('../adaptive-six-345')
def read(p,sep=None):
    return {int(t[0]):t[1:] for r in p.read_text().splitlines()[int(bool(sep)):] if (t:=r.split(sep))}
h={i:v[0] for i,v in read(prev/'history.dat').items()}
a=read(prev/'frozen.dat')
p=read(adaptive/'paths3.csv',',')
def diff(x,y):return sum(i!=j for i,j in zip(x,y))
def valid(i,v):
    return len(v)==4 and all(len(x)==6 and x.isdigit() and x not in {h[j] for j in range(1,i)} for x in v) and all(x[-1]<y[-1] and diff(x,y)>=3 for x,y in zip(v,v[1:]))
def best(y,v):
    return max([0]+[k for k in range(1,7) if any(x[-k:]==y[-k:] for x in v)])
def score(t,first=2,end=345):
    b=[(best(h[i],t[i][:2]),best(h[i],t[i])) for i in range(first,end+1)]
    return [sum(row[j]>=k for row in b) for j in [0,1] for k in range(1,7)]
if __name__=='__main__':
    assert list(h)==list(range(1,346)) and list(a)==list(p)==list(range(2,346))
    assert read(prev/'replayed.dat')==a and all(sorted(a[i])==sorted(p[i]) for i in a)
    for n,t in [('A',a),('P',p)]:
        print(n,sum(valid(i,x) for i,x in t.items()),score(t),score(t,283),score(t,2,282))
    assert score(p)==[112,28,12,9,9,9,192,37,13,10,10,10] and score(p,283)==[19,7,4,4,4,4,41,12,5,5,5,5]
    for end in [282,345]:
        with open('rounds%d.in'%end,'w') as out:
            print(1,h[1],file=out)
            for i in range(2,end+1):print(i,h[i],*a[i],*p[i],file=out)
    src=[prev/x for x in ('history.dat','frozen.dat','replayed.dat')]+[adaptive/x for x in ('paths3.csv','case3.cpp','chosen3.dat')]+[Path('../../../app/src/main/java/com/habittracker')/x for x in ['ui/lotto/PensionLotteryGeneratorViewModel.kt','data/lotto/LotteryCandidateArchive.kt','data/lotto/PensionFourDigits.kt']]
    Path('sources.json').write_text(json.dumps({str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in src},indent=2))
