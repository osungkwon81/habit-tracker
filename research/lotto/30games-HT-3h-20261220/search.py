from pin import *
import subprocess,random,sys
plan=read('base/plan.json')
start=plan['start']
N=8145060
names=['HT27','HT27T','HT27B','HT0']
tiers=[0,1,2]
directions=['두 부모가 고른 교체 위치 결합','교체 위치 1,000가지 비교 후 빈 번호 보완','한 번호씩 가능한 교환 전부 검토','양쪽의 공통 번호와 번호쌍 혼합','다른 유형의 게임과 두 게임 간 교환','교체 위치를 바꾼 뒤 단일·이중 교환']
control=[0,3,2,1300,850,400,10000,10000,10,200,2,600]
def slot(i):return Path(f'records/r{i}.json')
def serial(s):return ','.join(map(str,s))
def label(k,s):return names[k]+'-'+hashlib.sha256(serial(s).encode()).hexdigest()[:14]
def wait(t):
    while time.time()<t:time.sleep(max(0,min(5,t-time.time())))
def priority(v):return v['area3'],v['area5'],v['area4'],v['active']
def progress(v,u):
    dp=v['p5']-u['p5'];dg=(v['area3']-u['area3'])/900
    return dp,dg,(dp>=.01 or (dg>=.01 and dp>=0))
class Calc:
    def __init__(self,m):
        self.n=[150,900][m]
        self.p=subprocess.Popen(['./engine','search',str(m)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    def evaluate(self,k,s):
        self.p.stdin.write(str(k)+' '+serial(s)+'\n');self.p.stdin.flush()
        n,sig,active,h,t,full,v,w,y=map(int,self.p.stdout.readline().split())
        assert n==self.n and 0<y<=n*7050 and 0<=active<=n
        return dict(spec=s,sig=str(sig),active=active,h=h,t=t,full=full,area5=v,area4=w,area3=y,p5=v*100/n/N,p4=w*100/n/N,p3=y*100/n/N)
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def draw(r,branch,parent):
    pick=r.choice
    s=[branch,r.randrange(6),r.randrange(6),pick([0,125,400,850,1400,2250,4200]),pick([0,90,360,750,1200,2000,4000]),pick([0,300,1200,3200,7000]),pick([0,1200,3400,7000,18000,45000]),pick([0,1200,3000,7000,16000,42000]),pick([0,40,150,350,700,1200]),pick([20,70,140,250,400,650]),pick([1,2,3]),pick([0,120,400,850,1800,3200])]
    if parent and r.random()<.82:
        u=parent.copy()
        for i in r.sample(range(1,12),r.randint(2,7)):
            if i in [1,2,10] or r.random()<.5:u[i]=s[i]
            else:
                cap=[0,0,0,6000,6000,10000,60000,60000,2000,900,0,5000][i]
                u[i]=max(1,min(cap,int(u[i]*r.uniform(.52,1.64)+r.random()*50)))
        return u
    return s
def run(i):
    stop=start+1800*i;wait(stop-1800)
    assert time.time()<stop-355
    old=read(slot(i-1))['choices'] if i>1 else None
    conf={};seen={};rng={};pool={};size={};revisit={}
    for k in tiers:
        prev=old[str(k)] if old else None;branch=prev['next'] if prev else 0
        conf[k]=dict(branch=branch,direction=directions[branch],tune=bool(prev and prev['better']))
        seen[k]=set();rng[k]=random.Random(2026122018+k*4703+i*109)
        pool[k]={};size[k]=0;revisit[k]=[]
    for j in range(1,i):
        for line in open(f'records/scan{j}.jsonl'):
            k,z=json.loads(line)
            seen[k].add(tuple(z['spec']))
    def nextspec(k):
        opt=conf[k]
        for _ in range(1000):
            s=draw(rng[k],opt['branch'],old[str(k)]['best']['spec'] if opt['tune'] else None)
            if tuple(s) not in seen[k]:
                seen[k].add(tuple(s));return s
        raise RuntimeError('고유 설정 생성 실패')
    scan=Path(f'records/scan{i}.jsonl');review=Path(f'records/review{i}.jsonl')
    if scan.exists():
        for line in scan.open():
            k,z=json.loads(line);assert z['spec']==nextspec(k)
            pool[k].setdefault(z['sig'],z);size[k]+=1
    print('begin',i,clock(time.time()),[(k,v['branch'],v['tune']) for k,v in conf.items()],flush=True)
    c=Calc(0);mark=time.time()
    with scan.open('a',buffering=1) as f:
        while time.time()<stop-330:
            k=min(tiers,key=lambda k:size[k]);s=nextspec(k)
            v=c.evaluate(k,s)
            print(json.dumps([k,v],separators=(',',':')),file=f)
            pool[k].setdefault(v['sig'],v);size[k]+=1
            if time.time()>mark+180:
                mark=time.time()
                print('scan',i,clock(mark),sum(size.values()),round(max(pool[0].values(),key=priority)['p5'],5),flush=True)
    c.close()
    ranked={k:sorted(pool[k].values(),key=priority,reverse=True) for k in tiers}
    if review.exists():
        for line in review.open():
            k,z=json.loads(line);revisit[k].append(z)
    c=Calc(1)
    comparator=read('records/compare.json')
    with review.open('a',buffering=1) as f:
        while time.time()<stop-10:
            eligible=[k for k in tiers if len(revisit[k])<len(ranked[k])]
            if not eligible:break
            k=min(eligible,key=lambda k:len(revisit[k]))
            v=c.evaluate(k,ranked[k][len(revisit[k])]['spec'])
            print(json.dumps([k,v],separators=(',',':')),file=f)
            revisit[k].append(v)
    c.close()
    for k,z in conf.items():
        current=max(revisit[k],key=priority)
        prior=old[str(k)]['best'] if old else comparator['t' if k==1 else 'ht0']
        best=max([prior,current],key=priority) if old else current
        dp,dg,better=progress(best,prior)
        branch=z['branch'] if better else (z['branch']+1)%6
        z.update(scanned=size[k],unique=len(pool[k]),rechecked=len(revisit[k]),wave=current,best=best,dp=dp,dg=dg,better=better,next=branch)
    print('review',i,clock(time.time()),[(k,round(z['best']['p5'],6),round(z['dp'],6),z['next']) for k,z in conf.items()],flush=True)
    wait(stop)
    save(slot(i),dict(at=clock(time.time()),i=i,choices=conf))
def initial():
    c=Calc(1)
    cmp=c.evaluate(3,control);c.close()
    import struct
    data=Path('data/pairs1.bin').read_bytes()
    v,w,y=[sum(struct.unpack_from('<i',data,u*784+768+4*j)[0] for u in range(900)) for j in range(3)]
    ref=dict(area5=v,area4=w,area3=y,p5=v*100/900/N,p4=w*100/900/N,p3=y*100/900/N)
    save('records/compare.json',dict(ht0=cmp,t=ref))
    print('initial',clock(time.time()),cmp['p5'],cmp['area3'],ref['p5'],ref['area3'],flush=True)
if __name__=='__main__':
    if not Path('records/compare.json').exists():initial()
    for i in range(1,7):
        if not slot(i).exists():run(i)
