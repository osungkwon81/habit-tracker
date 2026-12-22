from pathlib import Path
from datetime import timezone,timedelta,datetime
import os,sys,subprocess,hashlib,random,json,math,time,csv
start=int(Path('start.time').read_text())
def stamp(t):return datetime.fromtimestamp(t,timezone(timedelta(hours=9))).isoformat(timespec='seconds')
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def save(dest,obj):
    p=Path(dest);assert not p.exists()
    tmp=p.with_suffix('.new')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding='utf8')
    tmp.replace(p)
def fromfile(p):return json.loads(Path(p).read_text())
def item(n):return Path(f'records/{n:02}.json')
def wait_until(t):
    while t-time.time()>0:time.sleep(max(0,min(30,t-time.time())))
N=8145060
def string(a):return ','.join(map(str,a))
initB=(0,0,0,0,42,0,4,8,1,1,3,0)
plain=(-1,0,0,0,0,0,0,0,0,0,0,0)
concept=['비복원 분할과 번호쌍 회피','집중과 일부 번호 재사용','최근 변화와 반대 흐름','유사 구간과 회귀 순위','간격 배치와 순환','직전 조합·세 번호 관계']
edits=['유형 안의 번호 일괄 치환','한 게임의 한 번호 교체','두 게임 사이 교환','일괄 치환과 부분 교체 혼합','첫 유형 보호·원안 유지','초기 손해를 허용한 순차 개선']
def new_spec(r,q,arm):
    pick=r.choice;num=r.randrange
    if arm=='B':
        g=[num(8),num(32),num(8),num(16),num(48),num(8),r.randint(1,8),num(32),num(4),num(8),num(8),num(16)]
        if q==0:g[0]=pick([0,1,4,7]);g[5]=pick([0,1,2,3,5]);g[9]=pick([0,1]);g[11]=4*num(4)
        if q==1:g[0]=pick([2,3,5,6]);g[5]=pick([4,6,7]);g[11]=num(16)
        if q==2:g[0]=pick([0,1,2,7]);g[1]=num(4)*8+pick([2,3,6,7]);g[4]=pick([0,8,16,24,32,40])+num(4);g[9]=pick([4,5,6])
        if q==3:g[0]=pick([0,4,7]);g[4]=pick([12,20,36,44])+num(4);g[5]=num(6);g[11]=pick([0,4,8,12])
        if q==4:g[0]=pick([0,1,4,7]);g[5]=pick([1,2,3,5]);g[1]=num(4)*8+num(8);g[9]=pick([2,3,4]);g[11]=4*num(4)
        if q==5:g[0]=pick([0,1,4,5,7]);g[5]=num(6);g[9]=pick([2,3,7]);g[10]=num(8);g[11]=4*num(4)+num(2)
        return g
    g=[num(8),r.randint(4,11),num(7),num(11)*10,pick([0,0,0,150,600,1600,3600,8000]),pick([1,2,4,6,10]),0,pick([0,100,500,1250,3500,8000]),num(5)*25,pick([0,0,3000,12000,40000]),0,0]
    if q<=2:g[0]=q
    if q==0:g[5]=4
    if q==2:g[3]=0;g[5]=4;g[7]=0
    if q==3:g[0]=r.randint(3,7)
    if q==4:g[6]=1;g[4]=pick([400,1400,3900,8000,16000])
    if q==5:g[0]=pick([0,1,3,4,5,6,7]);g[9]=pick([1000,4000,8000,18000,35000,60000])
    return g
def get_spec(r,arm,q,local,old,seen):
    for _ in range(5000):
        s=new_spec(r,q,arm)
        if local and r.random()<.86:
            g=list(old)
            for j in r.sample(range(12 if arm=='B' else 10),r.randint(1,6)):
                g[j]=s[j]
            s=g
        if arm=='B':
            if s[0] not in [4,5,6,7]:s[3]=0
            if not s[2]:s[1]=0
        v=tuple(s)
        if v not in seen:seen.add(v);return v
    return get_spec(r,arm,(q+1)%6,False,old,seen)
class Run:
    def __init__(self,first,p,size,b,arm):
        self.job=subprocess.Popen(['./search',str(first),str(p),str(size),string(b),arm],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        self.n=150*size
    def score(self,s):
        self.job.stdin.write(string(s)+'\n');self.job.stdin.flush()
        z=list(map(int,self.job.stdout.readline().split()))
        assert len(z)==17 and z[0]==self.n,(z,s)
        n=z[0]
        return dict(spec=list(s),n=n,sig=str(z[1]),area=sum(z[2:5])/n,thirds=[a*3/n for a in z[2:5]],chance=sum(z[2:5])/n/N*100,observed=sum(z[5:8])/n*100,grades=z[8:13],four=z[13],retain=z[14]/n,overlap=z[15]/n,used=z[16]/n)
    def close(self):
        self.job.stdin.close();assert self.job.wait()==0
def order(row):return (row['area'],min(row['thirds']),row['retain'],-row['overlap'])
def test(arm,first,p,b,ls):
    app=Run(first,p,16,b,arm);vs=[]
    try:
        for s in ls:vs.append(app.score(s))
    finally:app.close()
    return vs
def run(n):
    stage=1 if n<=6 else 2
    local_n=(n-1)%6+1
    first,p,other,otherp=(505,3301,655,3321) if stage==1 else (805,3341,955,2001)
    arms=['B'] if stage==1 else ['C','D']
    b=initB if stage==1 else fromfile(item(6))['arms']['B']['winner']['spec']
    end=start+n*1800
    prev=fromfile(item(n-1))['arms'] if local_n>1 else None
    wait_until(end-1800)
    assert time.time()<end-360
    log=dict(slot=n,stage=stage,start=stamp(time.time()),end=stamp(end),arms={})
    seen={arm:set() for arm in arms}
    for k in range(n-local_n+1,n):
        for arm in arms:
            with open(f'records/{k:02}{arm}.tsv') as f:
                for l in f:
                    if l.strip():seen[arm].add(tuple(map(int,l.split()[0].split(','))))
    options={};screen={};files={};apps={};rng={}
    for arm in arms:
        q=prev[arm]['next'] if prev else 0
        local=prev[arm]['improved'] if prev else False
        winner=prev[arm]['winner'] if prev else None
        options[arm]=(q,local,winner['spec'] if winner else None)
        log['arms'][arm]=dict(branch=q,topic=(concept if stage==1 else edits)[q],refining=local)
        screen[arm]={}
        rng[arm]=random.Random(12600122000+31*n+ord(arm))
        apps[arm]=Run(first,p,1,b,arm)
        path=Path(f'records/{n:02}{arm}.tsv')
        if path.exists():
            for row in path.read_text().splitlines():
                z=row.split()
                spec=get_spec(rng[arm],arm,q,local,options[arm][2],seen[arm])
                assert string(spec)==z[0]
                screen[arm].setdefault(z[1],dict(spec=list(spec),sig=z[1],area=float(z[2]),chance=100*float(z[2])/N,thirds=[float(z[3])],retain=float(z[-1]),overlap=0))
        files[arm]=open(path,'a',buffering=1)
    reserve=(250 if stage==1 else 340)+(95 if local_n==6 else 0)
    mark=time.time()
    def screenone(arm):
        q,local,seed=options[arm]
        settings=get_spec(rng[arm],arm,q,local,seed,seen[arm])
        z=apps[arm].score(settings)
        print(string(settings),z['sig'],round(z['area'],6),round(min(z['thirds']),6),round(z['observed'],6),*z['grades'],round(z['retain'],4),file=files[arm],sep='\t')
        if z['sig'] not in screen[arm]:screen[arm][z['sig']]=z
    print('starting',stamp(time.time()),n,log['arms'],flush=True)
    while time.time()<end-reserve:
        for arm in arms:screenone(arm)
        if time.time()-mark>=120:
            mark=time.time()
            print(stamp(mark),n,[(arm,len(screen[arm]),round(max(v['chance'] for v in screen[arm].values()),5)) for arm in arms],flush=True)
    for arm in arms:apps[arm].close();files[arm].close()
    pool={};check={};submitted={};records={}
    for arm in arms:
        block=log['arms'][arm]
        block['scanned']=sum(1 for _ in open(f'records/{n:02}{arm}.tsv'))
        block['unique_scan']=len(screen[arm])
        assert Path(f'input/{p+15}.tsv').is_file()
        pool[arm]=sorted(screen[arm].values(),key=order,reverse=True)
        check[arm]=Run(first,p,16,b,arm)
        reference=prev[arm]['winner'] if prev else check[arm].score(initB if stage==1 else plain)
        block['before']=reference
        records[arm]=[reference]
        submitted[arm]=set()
    def promote(arm):
        cand=pool[arm][len(submitted[arm])]
        checked=check[arm].score(cand['spec'])
        submitted[arm].add(cand['sig']);records[arm].append(checked)
        with open(f'records/{n:02}{arm}-validated.jsonl','a') as f:
            print(json.dumps(checked),file=f)
    stop2=end-(100 if local_n==6 else 22)
    while time.time()<stop2 and all(len(submitted[a])<len(pool[a]) for a in arms):
        for arm in arms:promote(arm)
    for arm in arms:
        check[arm].close();block=log['arms'][arm]
        assert len(records[arm])>=2
        win=max(records[arm],key=order)
        diff=win['chance']-block['before']['chance']
        q=block['branch']
        block.update(promoted=len(submitted[arm]),winner=win,gain=diff,improved=bool(diff>=.02),next=q if diff>=.02 else (q+1)%6)
    if local_n==6:
        log['frozen']=stamp(time.time())
        save(f'records/stage{stage}-fixed.json',log)
        for arm in arms:
            block=log['arms'][arm]
            block['check']=test(arm,other,otherp,b,[block['winner']['spec']])[0]
        for arm in (['A','F'] if stage==1 else ['A','B','F']):
            log['check_'+arm]=test(arm,other,otherp,b,[b])[0]
    log['checked']=stamp(time.time())
    print('review',n,log['checked'],[(a,log['arms'][a]['winner']['chance'],log['arms'][a]['gain'],log['arms'][a]['next']) for a in arms],flush=True)
    wait_until(end)
    log['closed']=stamp(time.time())
    save(item(n),log)
    with open('records/decisions.tsv','a') as f:
        for a in arms:
            x=log['arms'][a];w=x['winner']
            print(n,a,log['closed'],x['topic'],x['scanned'],x['unique_scan'],x['promoted'],f"{w['chance']:.6f}",f"{x['gain']:.6f}",'심화' if x['improved'] else '전환',string(w['spec']),sep='\t',file=f)
if __name__=='__main__':
    for i in range(1,13):
        if not item(i).is_file():run(i)
