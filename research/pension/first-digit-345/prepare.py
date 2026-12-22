from pathlib import Path
from datetime import datetime,timezone,timedelta
import hashlib,csv,gzip,collections
start=datetime.now(timezone.utc)
previous=Path('../180723005-ten-thousands-345')
history=Path('../unified-500-345/history.txt')
ref=previous/'rounds.csv'
def require(path,expected):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected
require(history,'f90e90deada800422683b48f0ed8438b9e4edb76736454834a6cfaff66717c73')
require(ref,'dddeb8b3274d502d1aef285a41bbdbe7c3297f38d313bd5064c14939518df06d')
source=['423041347470716','408196128893']
truth={}
for line in history.read_text().splitlines()[1:]:
    i,g,y=line.split()
    r=int(i)
    assert r==len(truth)+1 and 1<=int(g)<=5 and len(y)==6 and y.isdigit()
    truth[r]=(g,y)
assert len(truth)==345
rows=[{},{}]
with ref.open(encoding='utf-8-sig') as inp:
    reader=csv.reader(inp)
    next(reader)
    for data in reader:
        if data[0] not in source: continue
        a=source.index(data[0])
        r=int(data[1])
        assert r==len(rows[a])+2 and data[2]==truth[r][1][1:]
        sets=data[3:7]
        assert all(len(k)==5 and k.isdigit() for k in sets) and len({k[-1] for k in sets})==4
        def best(n):
            return max([0]+[d for k in sets[:n] for d in range(1,6) if k[-d:]==truth[r][1][-d:]])
        m=[best(2),best(4)]
        assert list(map(int,data[9:19]))==[int(v>=d) for v in m for d in range(1,6)]
        rows[a][r]=sets+m
for a,(name,sha) in enumerate([('four-stage','d43a7182250217a4a6e1951d273d648ce7c0dd9bfa5a4c9091f9f2f659496ea5'),('cross','384acf39cc4731d05323369253d5fe475846b0076c6d2cc281d1bf4ed65c6ced')]):
    path=previous/(name+'-paths.csv.gz')
    require(path,sha)
    ix=2
    with gzip.open(path,'rt') as inp:
        for line in inp:
            if line.startswith(source[a]+','):
                item=line.split(',')
                assert int(item[1])==ix and list(map(int,item[2:6]))==list(map(int,rows[a][ix][:4]))
                ix+=1
    assert ix==346
    for n in [2,18]:
        print(source[a],n,[[sum(row[j]>=k for r,row in rows[a].items() if r>=n) for k in range(1,6)] for j in [4,5]])
    print('slots',[(r,v[:4].index(truth[r][1][1:])+1) for r,v in rows[a].items() if v[5]==5])
with open('locked.csv','x') as out:
    w=csv.writer(out,lineterminator='\n')
    w.writerow('round,group,number,A1,A2,A3,A4,A2best,A4best,B1,B2,B3,B4,B2best,B4best'.split(','))
    w.writerow([1,*truth[1]]+['']*12)
    for r in range(2,346): w.writerow([r,*truth[r],*rows[0][r],*rows[1][r]])
with open('times.txt','x') as out:
    for t in [start,start+timedelta(minutes=30)]:
        print(t.isoformat().replace('+00:00','Z'),file=out)
print('Start',start,'End',start+timedelta(minutes=30))
