from prepare import *
import subprocess,sys
def rule(s):return ','.join(map(str,s))
def slot(i):return Path(f'records/round{i}.json')
def wait(t):
    while time.time()<t:time.sleep(max(0,min(6,t-time.time())))
def priority(v):return v['score'],v['rate'],v['high'],v['full'],v['kept']
def bank(key):
    d={}
    for line in open('base/'+key+'.tsv'):
        cid,*s=line.split();d[cid]=list(map(int,s))
    assert len(d)==16384
    return d
def nearest(best,pool):
    v=best['spec']
    scale=[1,1,3,100,100,140,100,2000,600,30000,4,4]
    return sorted(pool,key=lambda lab:sum(min(1,abs(a-b)/d) for a,b,d in zip(pool[lab],v,scale)))
class Engine:
    def __init__(self,i):
        self.p=subprocess.Popen(['./focus','screen',str(i)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        self.size=150 if i==0 else 900
    def score(self,key,s):
        self.p.stdin.write(rule(s)+'\n');self.p.stdin.flush()
        row=self.p.stdout.readline()
        if not row:raise RuntimeError(f'중단 {key} {s} status {self.p.poll()}')
        n,sig,kept,single,combined,*rest=map(int,row.split())
        assert n==self.size and len(rest)==11 and single<=n*1875065 and single<combined
        hits=rest[:3];upper=rest[3:6];grades=rest[6:]
        assert sum(grades)>=sum(hits) and sum(grades[1:])==sum(upper)
        rate=sum(hits)*100/n;bottom=min(hits)*300/n;high=sum(upper)*100/n
        own=100*single/n/N;full=100*combined/n/N
        score=.5*rate+.2*bottom+.15*high+.1*own+.05*full
        return dict(case=key,spec=s,n=n,sig=str(sig),rate=rate,low=bottom,high=high,own=own,full=full,score=score,kept=kept/n,hits=hits,upper=upper,grades=grades)
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def main():
    for name,h in read('base/protocol.json').items():assert digest(name)==h,name
    sets={k:bank(k) for k in letters}
    scan=Engine(0);judge=Engine(1)
    ref=judge.score('2162',[-1]+[0]*11)
    train=scan.score('2162',[-1]+[0]*11)
    assert ref['hits']==[64,82,66] and ref['upper']==[7,6,5]
    save('records/reference.json',dict(train=train,review=ref))
    start=int(time.time());end=start+7200
    save('records/plan.json',dict(start=start,end=end,kst=[clock(start),clock(end)],files={p:digest(p) for p in ['base/protocol.json','focus.cpp','focus','study.py','records/reference.json']}))
    print('start',clock(start),'end',clock(end),flush=True)
    seen=set();sigs={};best=ref;champions={};refine=False
    for i,letter in enumerate(letters,1):
        stop=start+i*1800;old=best
        source=old['case'][0] if refine else None
        extra=iter([a for a in nearest(old,sets[source]) if a not in seen]) if source else iter([])
        fresh=iter(sets[letter]);tried=0;pool={};now=time.time()
        print('wave',i,letter,source,clock(now),flush=True)
        name=Path(f'records/scan{i}.jsonl');review=Path(f'records/review{i}.jsonl')
        with name.open('x',buffering=1) as f:
            while time.time()<stop-420:
                cid=next(extra,None) if source and tried%3==2 else None
                if not cid:cid=next(fresh,None)
                if not cid:cid=next(extra,None)
                if not cid:break
                assert cid not in seen;seen.add(cid)
                row=scan.score(cid,sets[cid[0]][cid]);tried+=1
                print(json.dumps(row,separators=(',',':')),file=f)
                if row['sig'] not in sigs:
                    pool[cid]=row;sigs[row['sig']]=cid
                if time.time()-now>=240:
                    now=time.time();print('scan',i,clock(now),tried,len(pool),flush=True)
        current=sorted((x for x in pool.values() if x['case'][0]==letter),key=priority,reverse=True)
        side=sorted((x for x in pool.values() if x['case'][0]!=letter),key=priority,reverse=True)
        primary=iter(current);other=iter(side);reviews=[]
        with review.open('x',buffering=1) as f:
            while time.time()<stop-7:
                v=next(other,None) if len(reviews)%3==2 else None
                if not v:v=next(primary,None)
                if not v:v=next(other,None)
                if not v:break
                cid=v['case'];row=judge.score(cid,v['spec'])
                print(json.dumps(row,separators=(',',':')),file=f);reviews.append(row)
                if cid[0] not in champions or priority(row)>priority(champions[cid[0]]):champions[cid[0]]=row
        assert letter in champions
        wave=max(reviews,key=priority);best=max(champions.values(),key=priority)
        gain=best['score']-old['score'];refine=gain>=.10 and best['rate']>=ref['rate']
        checkpoint=dict(i=i,branch=letter,local=source,scanned=tried,unique=len(pool),checked=len(reviews),wave=wave,best=best,leaders=champions,improved=refine,gain=gain,scan=digest(name),review=digest(review))
        print('decision',i,clock(time.time()),tried,len(reviews),wave['case'],best['case'],round(gain,4),refine,flush=True)
        wait(stop);checkpoint['at']=clock(time.time());save(slot(i),checkpoint)
    save('records/final.json',dict(at=clock(time.time()),best=best['case'],leaders=champions,history={str(slot(i)):digest(slot(i)) for i in range(1,5)}))
    scan.close();judge.close();print('done',clock(time.time()),best['case'],flush=True)
if __name__=='__main__':main()
