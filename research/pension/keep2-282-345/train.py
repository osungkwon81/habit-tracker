from prepare import digest,sha256
from pathlib import Path
import datetime,subprocess,sys,csv,struct,json,gzip
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(name):
    op=gzip.open if name.endswith('.gz') else open
    with op(name,'rt') as f:
        for r in csv.DictReader(f):yield {k:(v if k in ('full','later') else int(v)) for k,v in r.items()}
names=[p+g for p in 'pf' for g in '765431']
def values(r,p='f'):return [r[p+g] for g in '765431']
def exact(v):return [a-b for a,b in zip(v,v[1:]+[0])]
def rank(v):
    return (-v['total']-2*v['low'],*[-v['f'+g] for g in '1345'],-v['early'],v['id'])
def train(name,tmp):
    tmp=Path(tmp)
    y={int(r):int(t) for r,t in (s.split() for s in Path('history.dat').read_text().splitlines())}
    assert set(y)==set(range(1,283))
    opportunities=[];end=[0,0]
    for entry in Path('endings.dat').read_text().splitlines():
        r,*row=map(int,entry.split())
        if r>282:break
        for k,item in enumerate(row):
            if y[r]%10==item%10:
                end[0]+=k<2;end[1]+=1
            if y[r]%100==item:opportunities.append((4*(r-31)+k,(r-31)//63,y[r],k<2))
    assert len(opportunities)==23 and end==[66,139]
    points=(0,0,0,1,3,6,10)
    picks={}
    if name=='learned':picks={r['id']:r for r in read('training.csv')}
    idxs=set();seen=set();best=None
    listing=name+'.lst';score='prior-'+name+'.csv.gz';future=tmp/(name+'.raw')
    with subprocess.Popen([str(tmp/'issue'),listing],stdout=subprocess.PIPE,bufsize=1<<20) as proc,open(listing) as lst,gzip.open(score,'xt',compresslevel=3) as fs,future.open('xb') as out:
        w=csv.writer(fs,lineterminator='\n')
        head=['id','family','layout','kind','full','later','total','low','early',*names,'s1','s2','s3','s4']
        w.writerow(head)
        for line in lst:
            i,f,g,kind,*ops=map(int,line.split())
            packet=proc.stdout.read(1261*4)
            assert len(packet)==1261*4 and struct.unpack_from('<I',packet)[0]==i and i not in idxs
            idxs.add(i);last=packet[-1008:]
            out.write(packet[:4]+last)
            full=sha256(packet[4:]).hexdigest();h=sha256(last).hexdigest()
            seen.add(full)
            path=memoryview(packet)[4:].cast('I')
            early=0;score_by=[0]*4;pair=[0]*7;allsets=[0]*7
            for j,b,t,two in opportunities:
                diff=abs(path[j]-t);assert diff%100==0
                m=2 if diff%1000 else 3 if diff%10000 else 4 if diff%100000 else 5 if diff else 6
                allsets[m]+=1;score_by[b]+=points[m]
                if two:pair[m]+=1;early+=points[m]
            for col in (pair,allsets):
                for a in range(5,1,-1):col[a]+=col[a+1]
            pair[1],allsets[1]=end
            info=[sum(score_by),min(score_by),early]
            if picks:assert info==[picks[i][k] for k in ('total','low','early')]
            rec=[i,f,g,kind,full,h,*info,*pair[1:],*allsets[1:],*score_by]
            w.writerow(rec)
            row=dict(zip(head,rec))
            if f and (not best or rank(row)<rank(best)):best=row
        assert not proc.stdout.read(1) and proc.wait()==0
    meta=dict(issued=now(),count=len(idxs),unique=len(seen),packet=digest(future),program=digest(tmp/'issue'),
              files={k:digest(k) for k in ['history.dat','endings.dat','features.dat','engine.hpp','signals.cpp','issue.cpp','train.py',listing,score]})
    with open(name+'.json','x') as f:json.dump(meta,f,indent=2)
    print(name,len(idxs),len(seen),best['id'],values(best,'p'),values(best),meta['issued'])
if __name__=='__main__':train('fixed',sys.argv[1])
