from pathlib import Path
import subprocess,sys,datetime as dt,json,hashlib,random,time
start=int(Path('start.time').read_text())
N=8145060
tiers=[0,1,2,3]
ids=['R-합산','R-균형','N-합산','N-균형','R5-F52-6A']
rdirs=['R5 상위 후보 재배치','앞선 3~6게임 보호','뒤에서 선발해 보강','무작위 시작점 순회','후보 순위 전 구간 층화','열 구간 교차','처음과 끝 교차','기존 뒤쪽 조합 혼합','기존 게임과 공통 번호 반영','등간격과 번호 사용량 병행','시작 위치와 간격 재조정','전체 원본에서 재표집']
ndirs=['두 그룹 교차','고리와 반대편 연결','다섯 게임 집중과 오각형','작은 그룹 분리','여섯 게임 집중과 네 게임 독립','두 그룹 대응 변경','고리와 세 칸 건너 연결','다섯 게임 집중과 일대일 연결','가변 연결 4개 이하','가변 연결 5개 이하','가변 연결과 번호 교체','전체 연결과 조합별 교환']
def topic(k,b):return (rdirs if k<2 else ndirs)[b]
def clock(t):return dt.datetime.fromtimestamp(t,dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def read(f):return json.loads(Path(f).read_text())
def save(f,obj):
    p=Path(f);assert not p.exists()
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,indent=1,ensure_ascii=False));tmp.replace(p)
def slot(i):return Path(f'records/r{i}.json')
def wait(t):
    while time.time()<t:time.sleep(max(0,min(10,t-time.time())))
def rule(s):return ','.join(map(str,s))
def tag(k,s):return str(k)+'-'+hashlib.sha256(rule(s).encode()).hexdigest()[:15]
def priority(k,v):return (v['union'] if k%2==0 else (v['union']+v['own'])/2,v['own'],v['upper'],-v['fallback'])
def draw(k,b,r,prev):
    q=r.choice
    s=[b,q([30,60,90,120,180,240,350,500,750]),r.randrange(6),q([0,200,750,1400,3000,5000]),q([0,3000,8000,16000,30000])]
    if k<2:
        s += [r.randrange(7),q([100,200,350,550,800,1200]),q([1,7,11,17,29,53,83,127,263,421]),q([0,5,25,75,150,300,600]),r.randrange(3),q([0,40,150,600,1800,4500]),q([0,300,1100,3500,9000])]
    else:
        s += [r.randrange(2),q([0,30,150,600,1200,3200,7000]),q([0,4,10,25,80]),q([0,100,500,1200,5400]),q([120,260,540,850,1250,1800]),q([0,200,850,1600,4200,9000,17500]),q([3,8,16,30])]
    if prev and r.random()<.85:
        u=prev.copy();u[0]=b
        for j in r.sample(range(1,12),r.randint(2,7)):
            if j in ([1,3,4,6,8,10,11] if k<2 else [3,4,6,7,8,9,10]) and r.random()<.62:
                cap=[0,900,0,7500,40000,0,1700 if k<2 else 9500,150,7000,2400,20000,13000][j]
                u[j]=min(cap,max(50 if j==6 and k<2 else 1,int(u[j]*r.uniform(.43,1.75)+r.random()*7)))
            else:u[j]=s[j]
        return u
    return s
class Engine:
    def __init__(self,idx):
        self.process=subprocess.Popen(['./runner','screen',str(idx)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        self.rows=150*(6 if idx else 1)
    def assess(self,k,s):
        p=self.process;p.stdin.write(str(k)+' '+rule(s)+'\n');p.stdin.flush()
        raw=p.stdout.readline()
        n,sig,back,a,u,e,w,h=map(int,raw.split())
        assert self.rows==n and 0<e<=a<=n*1875065 and 0<=back<=n
        return dict(spec=s,n=n,sig=str(sig),fallback=back,own=100*a/n/N,union=100*u/n/N,extra=100*e/n/N,upper=100*w/n/N,kept=h/n)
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
        rng[k]=random.Random(2026122022+7927*k+151*i)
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
        while time.time()<stop-12:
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
        gain=priority(k,best)[0]-priority(k,prev)[0];improved=gain>=.01
        branch=v['branch'] if improved else (v['branch']+1)%12
        v.update(scanned=size[k],unique=len(lookup[k]),rechecked=len(review[k]),wave=wave,best=best,gain=gain,improved=improved,next=branch)
    print('decision',i,clock(time.time()),[(k,round(v['best']['union'],5),round(v['gain'],5),v['next']) for k,v in conf.items()],flush=True)
    wait(stop);save(slot(i),dict(i=i,at=clock(time.time()),choices=conf))
if __name__=='__main__':
    if not Path('records/baseline.json').exists():
        engine=Engine(1);old=engine.assess(-1,[0]*12);engine.close()
        save('records/baseline.json',old)
        print('baseline',clock(time.time()),old,flush=True)
    for i in range(1,13):
        if not slot(i).exists():run(i)
