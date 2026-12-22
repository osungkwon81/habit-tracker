from pin import *
import os,random,subprocess,sys,math
start=int(Path('start.time').read_text())
levels=[27,28,29,271]
names={27:'T27',28:'T28',29:'T29',271:'T27F'}
directions=['D 게임에서 일부 번호 유지','D에서 세 번호를 받아 채우기','D의 번호쌍으로 빈자리 보완','H27과 D의 번호를 함께 사용']
N=8145060
def slot(n):return Path(f'records/r{n}.json')
def textspec(s):return ','.join(map(str,s))
def tag(k,s,flat):return names[k]+('-fixed-' if flat else '-')+hashlib.sha256(textspec(s).encode()).hexdigest()[:16]
def clockwait(t):
    while t>time.time():time.sleep(max(0,min(10,t-time.time())))
def draw(rng,branch,last):
    choose=rng.choice;num=rng.randrange
    s=[branch,num(6),num(6),choose([3,5,7,10,13,17]),choose([120,250,500,1000,2200,4600,7500]),choose([0,200,500,900,1500,2800,5000,9000,14500]),choose([2,4,6,8,12,16]),choose([0,200,500,1000,1800,3400,6600]),choose([0,50,200,600,1300]),choose([0,500,1400,2700,5500,10000,20000]),choose([8,16,32,50,80,120]),choose([0,0,0,400,1000,2000,3900])]
    if branch==3:s[10]=choose([30,60,90,135])
    if last and rng.random()<.86:
        g=list(last)
        for i in rng.sample(range(1,12),rng.randint(1,6)):
            if i>=3 and rng.random()<.6:
                lim={3:22,4:10000,5:16500,6:22,7:10000,8:2500,9:25000,10:180,11:6000}
                g[i]=min(lim[i],max(1,int(g[i]*rng.uniform(.48,1.75)+rng.random()*8)))
            else:g[i]=s[i]
        return tuple(g)
    return tuple(s)
def priority(x):return (x['value'],x['p3'],x['retained'],-x['fallback'])
class Eval:
    def __init__(self,t,p,n):
        self.proc=subprocess.Popen(['./engine','select',str(t),str(p),str(n)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        self.size=n*150
    def calc(self,k,s):
        self.proc.stdin.write(str(k)+' '+textspec(s)+'\n');self.proc.stdin.flush()
        v=list(map(int,self.proc.stdout.readline().split()))
        assert len(v)==13 and v[0]==self.size and all(v[i]>=v[i+3] for i in [4,5,6]),(v,k,s)
        n=v[0];z=3 if k==271 else 30-k
        score=50*((v[4]-v[7])/v[7]+(v[5]-v[8])/v[8])
        return dict(spec=list(s),sig=str(v[1]),value=score,rows=n,p5=100*v[4]/n/N,p4=100*v[5]/n/N,p3=100*v[6]/n/N,a5=100*v[7]/n/N,a4=100*v[8]/n/N,retry=v[2],fallback=v[3],fromD=v[10]/(n*z),exactD=v[11]/n,retained=v[12]/(n*z))
    def close(self):
        self.proc.stdin.close();assert self.proc.wait()==0
def run(i):
    stop=start+1800*i;clockwait(stop-1800)
    assert time.time()<stop-340
    conf={};seen={};out={};tested={};rng={};size={};mark=time.time()
    prev=read(slot(i-1))['choices'] if i>1 else {}
    for k in levels:
        old=prev.get(str(k));branch=old['next'] if old else 0
        conf[k]=dict(branch=branch,local=bool(old and old['improved']),topic=directions[branch])
        seen[k]=set();out[k]={};tested[k]=[];size[k]=0
        rng[k]=random.Random(2026122016+103*k+11*i)
    for m in range(1,i):
        for l in open(f'records/scan{m}.jsonl'):
            k,v=json.loads(l);seen[k].add(tuple(v['spec']))
    def sample(k):
        cfg=conf[k];r=rng[k]
        for n in range(500):
            old=prev[str(k)]['best']['spec'] if cfg['local'] else None
            s=draw(r,cfg['branch'],old)
            if s not in seen[k]:seen[k].add(s);return s
        raise RuntimeError(k)
    f=Path(f'records/scan{i}.jsonl')
    if f.exists():
        for line in f.open():
            k,v=json.loads(line);assert tuple(v['spec'])==sample(k)
            out[k].setdefault(v['sig'],v);size[k]+=1
    print('start',i,clock(time.time()),[(k,c['branch'],c['local']) for k,c in conf.items()],flush=True)
    worker=Eval(655,3321,1)
    with f.open('a',buffering=1) as dest:
        while time.time()<stop-325:
            k=min(levels,key=lambda k:size[k]);s=sample(k);z=worker.calc(k,s)
            print(json.dumps([k,z],separators=(',',':')),file=dest)
            out[k].setdefault(z['sig'],z);size[k]+=1
            if time.time()-mark>180:
                mark=time.time()
                print('progress',i,clock(mark),sum(size.values()),round(max(out[27].values(),key=priority)['p5'],6),flush=True)
    worker.close()
    ranked={k:sorted(out[k].values(),key=priority,reverse=True) for k in levels}
    dest=Path(f'records/review{i}.jsonl')
    if dest.exists():
        for line in dest.open():
            k,z=json.loads(line);tested[k].append(z)
    worker=Eval(805,3341,6)
    with dest.open('a',buffering=1) as f:
        while time.time()<stop-7:
            k=min(levels,key=lambda k:len(tested[k]))
            z=worker.calc(k,ranked[k][len(tested[k])]['spec'])
            print(json.dumps([k,z],separators=(',',':')),file=f);tested[k].append(z)
    worker.close()
    for k in levels:
        current=max(tested[k],key=priority)
        last=prev[str(k)]['best'] if prev else None
        win=max([current,last],key=priority) if last else current
        delta=win['value']-(last['value'] if last else 0)
        cfg=conf[k];improved=delta>=.02
        cfg.update(scanned=size[k],unique=len(ranked[k]),rechecked=len(tested[k]),wave=current,best=win,gain=delta,improved=improved,next=cfg['branch'] if improved else ((cfg['branch']+1)%4))
    print('review',i,clock(time.time()),[(k,round(c['best']['p5'],5),round(c['best']['p4'],5),round(c['gain'],5),c['next']) for k,c in conf.items()],flush=True)
    clockwait(stop)
    save(slot(i),dict(at=clock(time.time()),i=i,choices=conf))
if __name__=='__main__':
    for i in range(1,5):
        if not slot(i).exists():run(i)
