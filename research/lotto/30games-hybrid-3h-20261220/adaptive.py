from freeze import *
import random,subprocess,json,sys,os
start=int(Path('start.time').read_text())
N=8145060
tiers=[27,29,24,21,18,271,272]
titles={27:'유형마다 9게임 유지',29:'전체 한 게임만 조정',24:'유형마다 8게임 유지',21:'유형마다 7게임 유지',18:'유형마다 6게임 유지',271:'유형마다 첫 5게임 보호·9게임 유지',272:'유형마다 한 게임에서 번호 하나만 변경'}
branches=['반복 사용과 겹침 최소화','E 배치의 빈자리 보완','원래 번호 한 개부터 교체','E 배치와 개별 교환 조합','원본 안의 일부 번호 고정','여러 후보와 임시 손해 허용']
def state(i):return Path(f'runs/step{i}.json')
def textspec(s):return ','.join(map(str,s))
def identity(k,s):return str(k)+'-'+hashlib.sha256(textspec(s).encode()).hexdigest()[:16]
def candidate(r,k,q,zoom,old):
    opt=r.choice;num=r.randrange
    s=[q,num(6),num(6),opt([0,200,800,1200,2400,4800,12000]),opt([0,0,0,500,1600,3000,6000,10000]),opt([1,2,3,5,7]),opt([8,20,45,85,175,340]),opt([0,0,300,800,1500,4500,12000]),num(9),opt([0,300,1200,3200,7200,14000]),num(5),opt([0,0,50,250,750,1800])]
    if q==0:s[4]=opt([0,0,600,1500])
    if q==1:s[5]=opt([1,4,10,22,32]);s[6]=opt([4,12,40,140,320])
    if q==2:s[6]=opt([0,1,6,24,45,95]);s[4]=opt([500,2000,5500,8500,14000])
    if q==3:s[6]=opt([20,65,130,220,330])
    if q==4:s[4]=opt([1000,2000,4500,9000,17000])
    if q==5:s[7]=opt([1500,3000,5000,7000,9500,18000]);s[6]=opt([120,200,370,500])
    if k==272:
        if q==1:s[2]=opt([2,3])
        if q==2:s[9]=opt([2500,5000,12000,24000])
        if q==3:s[3]=opt([0,100,200])
        if q==4:s[11]=opt([1200,3000,4800])
        if q==5:s[1]=5;s[2]=5
    if zoom and r.random()<.87:
        g=list(old)
        for pos in r.sample(range(1,12),num(5)+1):
            if pos in [3,4,6,7,9,11] and r.random()<.6:g[pos]=max(0,min(560 if pos==6 else 25000,int(g[pos]*r.uniform(.4,1.6))+r.randint(-90,90)))
            else:g[pos]=s[pos]
        s=g
    if k==29:s[8]=6
    if q in [1,2]:s[10]=0
    if q==2:s[5]=1
    if k==272:s[4]=s[5]=s[7]=s[10]=0;s[6]=int(r.random()<.77)
    return tuple(s)
def priority(d):return (d['gain'],d['p4'],d['p3'],d['sameGames'],d['sameNumbers'])
class Worker:
    def __init__(self,first,p,n):
        self.job=subprocess.Popen(['./runner','batch',str(first),str(p),str(n)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        self.n=n*150
    def run(self,k,s):
        self.job.stdin.write(str(k)+' '+textspec(s)+'\n');self.job.stdin.flush()
        row=list(map(int,self.job.stdout.readline().split()));n=self.n
        assert len(row)==18 and row[0]==n and row[5]>=0,(row,k,s)
        assert all(row[i]>=row[i+3] for i in (6,7,8))
        a,b,c=[100*row[i]/(n*N) for i in (6,7,8)]
        return dict(spec=list(s),n=n,hash=str(row[1]),sameGames=row[2]/n,sameNumbers=row[3]/n,revert=row[4],worstDiff=row[5],p5=a,p4=b,p3=c,base5=row[9]*100/(n*N),gain=(row[6]-row[9])*100/(n*N),gains=[v*300/(n*N) for v in row[12:15]],kept=[v/n for v in row[15:]])
    def close(self):
        self.job.stdin.close();assert self.job.wait()==0
def waitto(t):
    while time.time()<t:time.sleep(min(15,max(0,t-time.time())))
def run(i):
    stop=start+i*1800
    waitto(stop-1800)
    assert time.time()<stop-315
    prev=read(state(i-1))['tier'] if i>1 else None
    clockstart=clock(time.time())
    plan={};seen={};screen={};promoted={};rng={}
    for k in tiers:
        last=prev[str(k)] if prev else None;old=last['winner'] if last else None
        q=last['next'] if last else 0
        plan[k]=dict(branch=q,topic=branches[q],local=last['improved'] if last else False,previous=old)
        screen[k]={};seen[k]=set();promoted[k]=[];rng[k]=random.Random(12201200+1009*i+13*k)
    for b in range(1,i):
        for l in open(f'runs/screen{b}.jsonl'):
            k,z=json.loads(l);seen[k].add(tuple(z['spec']))
    def get(k):
        v=plan[k];old=v['previous']
        for _ in range(500):
            s=candidate(rng[k],k,v['branch'],v['local'],old['spec'] if old else None)
            if s not in seen[k]:
                seen[k].add(s);return s
        raise RuntimeError(k)
    scan=Path(f'runs/screen{i}.jsonl')
    sizes={k:0 for k in tiers}
    if scan.exists():
        for l in scan.open():
            k,z=json.loads(l);assert list(get(k))==z['spec']
            screen[k].setdefault(z['hash'],z);sizes[k]+=1
    print('start',i,clockstart,[(k,p['branch'],p['local']) for k,p in plan.items()],flush=True)
    mark=time.time();worker=Worker(505,3301,1)
    with scan.open('a',buffering=1) as f:
        while time.time()<stop-306:
            k=min(tiers,key=lambda k:sizes[k])
            z=worker.run(k,get(k))
            print(json.dumps([k,z],separators=(',',':')),file=f)
            screen[k].setdefault(z['hash'],z);sizes[k]+=1
            if time.time()-mark>150:
                mark=time.time()
                print('screen',i,clock(mark),sum(sizes.values()),round(max(d['gain'] for d in screen[27].values()),6),flush=True)
    worker.close()
    order={k:sorted(screen[k].values(),reverse=True,key=priority) for k in tiers}
    worker=Worker(655,3321,6)
    valida=Path(f'runs/confirm{i}.jsonl')
    if valida.exists():
        for l in valida.open():
            k,z=json.loads(l);promoted[k].append(z)
    with valida.open('a',buffering=1) as f:
        while time.time()<stop-7:
            eligible=[k for k in tiers if len(promoted[k])<len(order[k])]
            if not eligible:break
            k=min(eligible,key=lambda v:len(promoted[v]))
            s=order[k][len(promoted[k])]['spec']
            z=worker.run(k,s)
            print(json.dumps([k,z],separators=(',',':')),file=f);promoted[k].append(z)
    worker.close()
    for k,v in plan.items():
        assert promoted[k]
        old=v.pop('previous')
        win=max(promoted[k]+([old] if old else []),key=priority)
        delta=win['gain']-(old['gain'] if old else 0)
        v.update(winner=win,scanned=sizes[k],distinct=len(order[k]),checked=len(promoted[k]),gain=delta,improved=delta>=.02,next=v['branch'] if delta>=.02 else (v['branch']+1)%6)
    doc=dict(cycle=i,started=clockstart,deadline=clock(stop),checked=clock(time.time()),tier=plan)
    print('decide',i,doc['checked'],[(k,round(v['winner']['p5'],5),round(v['gain'],5),v['next']) for k,v in plan.items()],flush=True)
    waitto(stop);doc['end']=clock(time.time())
    save(state(i),doc)
    with open('runs/history.tsv','a') as f:
        for k,v in plan.items():
            w=v['winner']
            print(i,k,doc['end'],v['topic'],v['scanned'],v['distinct'],v['checked'],w['p5'],w['p4'],w['p3'],w['sameGames'],v['gain'],'종료' if i==6 else '심화' if v['improved'] else '변경',textspec(w['spec']),file=f,sep='\t')
if __name__=='__main__':
    for i in range(1,7):
        if not state(i).exists():run(i)
