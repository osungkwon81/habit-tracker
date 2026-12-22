from pin import *
import subprocess,random,sys
from concurrent.futures import ThreadPoolExecutor
N=8145060
topic={2:['번호쌍','세 번호 재출현','단기 변화','유사 회차 후속 번호','미출현 간격','장기 대비 빈도','조합 내 점수 편차'],3:['6+4 재배치','두 그룹 5+5 교차','고리와 맞은편','5개 집중과 고리','4·4·2 분리','집중형과 일대일 연결','연결 수 제한 무작위']}
def rule(s):return ','.join(map(str,s))
def wait(t):
    while time.time()<t:time.sleep(max(0,min(10,t-time.time())))
def slot(k,i):return Path(f'records/lab{k}-r{i}.json')
def priority(v):return v['score'],v['union'],v['own'],-v['back']
def candidate(k,b,r,old):
    c=r.choice
    if k==2:
        s=[b,r.randrange(10),r.randrange(4),c([-2400,-1200,-500,-150,-40,40,150,500,1200,2400]),c([-220,-35,0,15,60,250,700,1500]),c([0,3,12,30,65,100,200]),c([0,250,1000,3000,6500,15000]),c([80,160,320,540,960,1500,2400,4800,12000]),r.randrange(5),c([0,90,400,1800,6400,17500,50000]),c([0,50,300,1800,6300,17000,45000]),r.randrange(8) if b==6 else 0]
    else:
        s=[b,r.randrange(8),r.randrange(4),c([0,10,50,100,350,1200,3000]),c([0,10,50,100,350,1200,3000]),c([0,5,25,80,250,800]),c([0,20,100,300,900,3000,7000]),c([0,500,2500,6500,18500,37000]),c([0,2000,10000,25000,60000]),c([12,40,120,240,480,900,1500,2400]),c([0,200,1100,4800,12000,36000]),c([4,5,6]) if b==6 else 6]
    if old and r.random()<.8:
        v=old[:]
        for j in r.sample(list(range(1,12)),r.randint(2,6)):
            if j in ([3,4,5,6,9,10] if k==2 else [3,4,5,6,7,8,9,10]) and v[j] and r.random()<.55:
                v[j]=max(-4000,min([0,0,0,4000,4000,300 if k==2 else 1500,21000,56000,80000,65000 if k==2 else 3000,60000,0][j],int(v[j]*r.uniform(.55,1.55))))
            else:v[j]=s[j]
        return v
    return s
class Engine:
    def __init__(self,k,idx):
        self.k=k;self.n=150 if not idx else 900
        self.p=subprocess.Popen(['./dual','screen',str(k),str(idx)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    def run(self,s):
        p=self.p;p.stdin.write(rule(s)+'\n');p.stdin.flush()
        n,back,sig,own,both,four,*rest=map(int,p.stdout.readline().split())
        assert n==self.n and len(rest)==11 and sum(rest[6:])>=sum(rest[:3]) and own<=1875065*n
        hit=rest[:3];high=rest[3:6]
        a=own*100/n/N;u=both*100/n/N;v=four*100/n/N
        h=100*sum(hit)/n;m=300*min(hit)/n
        g=100*sum(high)/n;l=300*min(high)/n
        score=(g+l)/2+.1*h+v if self.k==2 else .2*h+.3*m+.2*a+.3*u
        return dict(spec=s,sig=str(sig),n=n,back=back,hit=hit,high=high,grades=rest[6:],own=a,union=u,upper=v,score=score)
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def run(k,start):
    scan=Engine(k,0);check=Engine(k,1)
    baseline=check.run([-1]+[0]*11)
    save(f'records/lab{k}-ref.json',baseline)
    threshold=.05 if k==2 else .10
    seen=set();prior=baseline;branch=0;local=None
    for i in range(1,8):
        end=start+1800*i;r=random.Random(2026122123+k*1234567+10007*i)
        raw=Path(f'records/lab{k}-screen{i}.jsonl');second=Path(f'records/lab{k}-check{i}.jsonl')
        lookup={};total=0;now=time.time()
        print('start',k,i,clock(now),topic[k][branch],bool(local),flush=True)
        with raw.open('x',buffering=1) as f:
            while time.time()<end-400:
                s=candidate(k,branch,r,local)
                if tuple(s) in seen:continue
                seen.add(tuple(s));v=scan.run(s)
                print(json.dumps(v,separators=(',',':')),file=f)
                lookup.setdefault(v['sig'],v);total+=1
                if time.time()-now>300:
                    now=time.time();print('progress',k,i,clock(now),total,len(lookup),flush=True)
        reviewed=[]
        with second.open('x',buffering=1) as f:
            for v in sorted(lookup.values(),key=priority,reverse=True):
                if time.time()>=end-6:break
                checkrow=check.run(v['spec']);reviewed.append(checkrow)
                print(json.dumps(checkrow,separators=(',',':')),file=f)
        wave=max(reviewed,key=priority)
        best=wave if i==1 else max(prior,wave,key=priority)
        gain=best['score']-prior['score'];improved=gain>=threshold
        nextbranch=branch if improved else (branch+1)%7
        rec=dict(k=k,i=i,branch=branch,direction=topic[k][branch],local=bool(local),n=total,unique=len(lookup),checked=len(reviewed),wave=wave,best=best,gain=gain,improved=improved,next=nextbranch,scan=digest(raw),review=digest(second))
        print('decide',k,i,clock(time.time()),total,len(reviewed),round(gain,4),nextbranch,flush=True)
        wait(end);rec['at']=clock(time.time());save(slot(k,i),rec)
        prior=best;branch=nextbranch;local=best['spec'] if improved else None
    scan.close();check.close()
if __name__=='__main__':
    start=int(time.time());end=start+12600
    files={p:digest(p) for p in ['dual','pin.py','dual.cpp','study.py','base/pinned.json','실험계획.md']}
    save('records/plan.json',dict(start=start,end=end,kst=[clock(start),clock(end)],files=files))
    print(clock(start),clock(end),flush=True)
    with ThreadPoolExecutor(2) as pool:
        jobs=[pool.submit(run,k,start) for k in (2,3)]
        for job in jobs:job.result()
    print('complete',clock(time.time()),flush=True)
