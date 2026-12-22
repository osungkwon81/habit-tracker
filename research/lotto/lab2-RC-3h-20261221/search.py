from pin import *
import subprocess,random
start=read('base/frozen.json')['start']
N=8145060
tiers=[5,6,7,8,15,16,17,18]
ids={-1:'R5-F52-6A',0:'C-보완',**{k:('RC' if k<10 else 'RA')+str(k%10) for k in tiers}}
directions=['앞순위와 외부 겹침 절충','두 세트 교차와 번호쌍 보호','뒤순위와 번호 쏠림 완화','순환 시작과 C 결합 비용','양끝과 남는 C의 선택 폭','간격과 부하·번호쌍 종합']
def topic(k,b):return directions[b]
def slot(i):return Path(f'records/r{i}.json')
def wait(t):
    while time.time()<t:time.sleep(max(0,min(10,t-time.time())))
def rule(s):return ','.join(map(str,s))
def tag(k,s):return str(k)+'-'+hashlib.sha256(rule(s).encode()).hexdigest()[:15]

def priority(k,v):return (-v['less'],v['score'],v['own'],-v['relaxed'])
def draw(k,b,r,prev):
    q=r.choice
    s=[b,q([4,15,35,70,100,140,220,350]),q([0,2,5,8,13,25,40,75,130,260,480]),q([0,20,120,300,500,950,2000,4000,8000,16000,30000,60000]),
       q([0,50,250,600,1300,2500,6000,12000]) if k<10 else 0,
       q([0,30,120,500,1300,2700,5500,12000,30000]),
       q([0,500,2000,4800,9000,22000,40000]) if b>0 else 0,
       q([-700,-50,0,30,150,500,1000,2200,5000]) if b in (2,5) else 0,
       q([-20,0,10,30,60,100,200,400]) if b in (3,5) else 0,
       q([0,200,1000,2600,5000,8800,15000,35000,70000]),
       q([-5000,0,1800,6000,18000,42000]) if b in (4,5) else 0,q([1,3,7,9]) if b==5 else 1]
    if prev and r.random()<.78:
        v=prev[:]
        for j in r.sample([1,2,3,5,9]+([4] if k<10 else [])+([6] if b>0 else [])+([7] if b in (2,5) else [])+([8] if b in (3,5) else [])+([10] if b in (4,5) else []),r.randint(2,5)):
            if v[j] and r.random()<.66:v[j]=min([0,450,560,75000,17500,50000,48000,6000,450,80000,48000][j],int(v[j]*r.uniform(.45,1.7)))
            else:v[j]=s[j]
        return v
    return s
class Engine:
    def __init__(self,idx):
        self.process=subprocess.Popen(['./runner','screen',str(idx)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        self.rows=150*(6 if idx else 1)
    def assess(self,k,s):
        p=self.process;p.stdin.write(str(k)+' '+rule(s)+'\n');p.stdin.flush()
        raw=p.stdout.readline()
        n,sig,relaxed,less,a,u,q,h,o,w=map(int,raw.split())
        assert n==self.rows and 0<a<u<=n*N and 0<=less<=n and 0<=relaxed<=n
        return dict(spec=s,n=n,sig=str(sig),relaxed=relaxed,less=less,own=100*a/n/N,union=100*u/n/N,upper=100*q/n/N,three=100*h/n/N,score=50*((u-o)/o+(q-w)/w))
    def close(self):
        self.process.stdin.close();assert self.process.wait()==0
def run(i):
    stop=start+1800*i;wait(stop-1800)
    assert time.time()<stop-380
    old=read(slot(i-1))['choices'] if i>1 else None
    seen={k:set() for k in tiers};conf={};rng={};lookup={};size={};review={}
    for k in tiers:
        p=old[str(k)] if old else None;b=p['next'] if p else 0
        conf[k]=dict(branch=b,direction=topic(k,b),local=bool(p and p['improved']))
        rng[k]=random.Random(2026122145+7927*k+151*i)
        lookup[k]={};size[k]=0;review[k]=[]
    for j in range(1,i):
        for line in open(f'records/scan{j}.jsonl'):
            k,u=json.loads(line);seen[k].add(tuple(u['spec']))
    def nextspec(k):
        v=conf[k]
        for _ in range(500):
            s=draw(k,v['branch'],rng[k],old[str(k)]['best']['spec'] if v['local'] else None)
            if tuple(s) in seen[k]:continue
            seen[k].add(tuple(s));return s
        raise ValueError('고유 설정 생성 중단')
    scan=Path(f'records/scan{i}.jsonl')
    if scan.exists():
        for l in scan.open():
            k,u=json.loads(l);assert u['spec']==nextspec(k);lookup[k].setdefault(u['sig'],u);size[k]+=1
    print('start',i,clock(time.time()),[(k,v['branch'],v['local']) for k,v in conf.items()],flush=True)
    c=Engine(0);now=time.time()
    with scan.open('a',buffering=1) as f:
        while time.time()<stop-350:
            k=min(tiers,key=size.get)
            u=c.assess(k,nextspec(k))
            print(json.dumps([k,u],separators=(',',':')),file=f)
            lookup[k].setdefault(u['sig'],u);size[k]+=1
            if time.time()-now>=180:
                now=time.time()
                print('scan',i,clock(now),sum(size.values()),flush=True)
    c.close()
    ranked={k:sorted(lookup[k].values(),key=lambda v:priority(k,v),reverse=True) for k in tiers}
    check=Path(f'records/review{i}.jsonl')
    if check.exists():
        for l in check.open():
            k,v=json.loads(l);review[k].append(v)
    c=Engine(1)
    with check.open('a',buffering=1) as f:
        while time.time()<stop-10:
            possible=[k for k in tiers if len(review[k])<len(ranked[k])]
            if not possible:break
            k=min(possible,key=lambda k:len(review[k]))
            u=c.assess(k,ranked[k][len(review[k])]['spec'])
            print(json.dumps([k,u],separators=(',',':')),file=f)
            review[k].append(u)
    c.close()
    for k,v in conf.items():
        wave=max(review[k],key=lambda u:priority(k,u))
        prev=old[str(k)]['best'] if old else read('records/baseline.json')
        best=max([prev,wave],key=lambda u:priority(k,u)) if old else wave
        gain=best['score']-prev['score'];improved=gain>=.02 and best['less']<=prev['less']
        branch=v['branch'] if improved else (v['branch']+1)%6
        v.update(scanned=size[k],unique=len(lookup[k]),rechecked=len(review[k]),wave=wave,best=best,gain=gain,improved=improved,next=branch)
    print('decision',i,clock(time.time()),[(k,round(v['best']['union'],5),round(v['gain'],5),v['next']) for k,v in conf.items()],flush=True)
    wait(stop);save(slot(i),dict(i=i,at=clock(time.time()),choices=conf,scan=digest(scan),review=digest(check)))
if __name__=='__main__':
    if not Path('records/baseline.json').exists():
        engine=Engine(1);old=engine.assess(-1,[0]*12);complement=engine.assess(0,[0]*12);engine.close()
        save('records/complement.json',complement)
        save('records/baseline.json',old)
        print('baseline',clock(time.time()),old,flush=True)
    for i in range(1,7):
        if not slot(i).exists():run(i)
