import csv,hashlib,datetime
from pathlib import Path
start=datetime.datetime.now(datetime.timezone.utc)
prior=Path('../first-digit-345')
history=Path('../unified-500-345/history.txt')
for p,h in [(prior/'finalists.csv','0ffb7401fc31845b883b396814f181dd6110fc24c437ebf65c8e1ea8c5ec51b1'),
            (prior/'rounds.csv','41d3e86a099fae24b593e107124c7ec4af8cf38deae86d3fe5e815474bd147c2'),
            (history,'f90e90deada800422683b48f0ed8438b9e4edb76736454834a6cfaff66717c73')]:
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h,p
with open(history) as inp:
    draws=[None]+list(csv.DictReader(inp,delimiter='\t'))
assert len(draws)==346 and all(int(d['round'])==i and len(d['number'])==6 and 1<=int(d['group'])<=5 for i,d in enumerate(draws) if i>0)
with (prior/'rounds.csv').open(encoding='utf-8-sig') as inp:
    prev={int(r[3]):r for r in csv.reader(inp) if r[0]=='A' and r[1:3]==['423041347470716','65425947030636']}
out=[]
with (prior/'finalists.csv').open() as inp:
    for d in csv.DictReader(inp):
        if d['arm']!='0' or d['id']!='65425947030636':continue
        i=int(d['round']);assert i==len(out)+2
        t=draws[i]['number']
        v=[d['set'+str(k)].zfill(6) for k in range(1,5)]
        assert v==prev[i][6:10] and t==prev[i][5] and len(set(s[-1] for s in v))==4
        g=[max([0]+[k for k in range(1,7) if t[-k:]==s[-k:]]) for s in v]
        hits=[max(g[:2]),max(g)]
        assert hits==[int(d['best2']),int(d['best4'])]
        out.append([i,int(draws[i]['group']),t,*v,*hits,g.index(max(g))+1 if max(g) else 0])
assert len(out)==344
for start_at in (2,18,157,283):
    print(start_at,[[sum(x[j]>=k for x in out[start_at-2:]) for k in range(1,7)] for j in [7,8]])
with open("baseline.csv","x") as stream:
    w=csv.writer(stream,lineterminator="\n")
    w.writerow('round,group,actual,set1,set2,set3,set4,best2,best4,slot'.split(','))
    w.writerow([1,draws[1]['group'],draws[1]['number']]+['']*7)
    w.writerows(out)
with open("times.txt","x") as stream:
    for x in [start,start+datetime.timedelta(minutes=30)]:
        s=x.isoformat().replace('+00:00','Z')
        print(s);print(s,file=stream)
