from search import *
desc=['부족한 번호와 번호쌍 직접 채우기','두 게임 간 교환 병행','합산 4회 미만인 번호 우선']
def extra_slot(i):return Path(f'records/c{i}.json')
class Side(Engine):
    def __init__(self,idx):
        self.process=subprocess.Popen(['./extra','screen',str(idx)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        self.rows=150*(6 if idx else 1)
def run_extra(i):
    stop=start+i*1800;wait(stop-1800)
    assert time.time()<stop-340
    prior=read(extra_slot(i-1)) if i>10 else None
    prev=prior['best'] if prior else max((v['best'] for v in read(slot(9))['choices'].values()),key=lambda v:priority(0,v))
    b=prior['next'] if prior else 0
    local=prior and prior['improved']
    r=random.Random(72112387+103*i);q=r.choice
    seen=set();unique={}
    for t in range(10,i):
        for l in open(f'records/cscan{t}.jsonl'):seen.add(tuple(json.loads(l)['spec']))
    def sample():
        for u in range(500):
            v=[b,r.randrange(3),q([0,200,700,2000,6000]),q([0,1000,5000,16000,30000]),q([500,1400,2300,3300,4900,7000]),q([0,120,400,800,1900,3700]),q([0,180,500,1200,2500]),q([0,50,200,550,1500,4000]),q([0,700,1200,3000]),q([1,2,3,4]),q([500,1000,2400,7000]),q([60,150,300,500,800,1200])]
            if local and r.random()<.83:
                p=prev['spec'].copy()
                for j in r.sample(range(1,12),r.randint(2,5)):
                    if j not in [1,9] and r.random()<.5:
                        p[j]=min(25000 if j!=11 else 1600,int(p[j]*r.uniform(.5,1.65)+50*r.random()))
                    else:p[j]=v[j]
                v=p
            if tuple(v) not in seen:seen.add(tuple(v));return v
        raise RuntimeError('보완 설정 소진')
    print('start',i,clock(time.time()),b,flush=True)
    tracker=Side(0);size=0
    with open(f'records/cscan{i}.jsonl','x',buffering=1) as f:
        while time.time()<stop-330:
            v=tracker.assess(4,sample());size+=1
            print(json.dumps(v,separators=(',',':')),file=f);unique.setdefault(v['sig'],v)
    tracker.close()
    ranked=sorted(unique.values(),key=lambda v:priority(0,v),reverse=True)
    tracker=Side(1);reviewed=[]
    with open(f'records/creview{i}.jsonl','x',buffering=1) as f:
        while time.time()<stop-9 and len(reviewed)<len(ranked):
            v=tracker.assess(4,ranked[len(reviewed)]['spec'])
            reviewed.append(v);print(json.dumps(v,separators=(',',':')),file=f)
    tracker.close()
    wave=max(reviewed,key=lambda v:priority(0,v))
    best=wave if not prior else max([prev,wave],key=lambda v:priority(0,v))
    gain=best['union']-prev['union'];improved=gain>=.01
    print('review',i,clock(time.time()),size,len(reviewed),best['union'],gain,flush=True)
    wait(stop)
    save(extra_slot(i),dict(i=i,at=clock(time.time()),branch=b,direction=desc[b],scanned=size,unique=len(unique),rechecked=len(reviewed),wave=wave,best=best,gain=gain,improved=improved,next=b if improved else b+1))
def capture(s):
    key=tag(4,s);file='boards/'+key+'.bin';log='logs/'+key+'.txt'
    if not Path(file).exists():
        with open(log,'w') as f:subprocess.run(['./extra','capture','4',rule(s),file],stdout=f,check=True)
    vals=list(map(int,Path(log).read_text().split()))
    assert vals[:2]==[152,18900] and Path(file).stat().st_size==18900*104
    return dict(k=4,name='C-보완',spec=s,path=file,sha=digest(file),log=log,summary=digest(log))
def publish_side():
    wait(start+21600-140)
    v=read(extra_slot(11))['best']
    if Path('records/creview12.jsonl').exists():
        for l in open('records/creview12.jsonl'):
            if l.endswith('\n'):v=max([v,json.loads(l)],key=lambda u:priority(0,u))
    capture(v['spec'])
    while not extra_slot(12).exists():time.sleep(1)
    row=capture(read(extra_slot(12))['best']['spec'])
    save('records/c-lock.json',dict(at=clock(time.time()),program=digest('extra'),last=digest(extra_slot(12)),file=row))
    print('locked',clock(time.time()))
if __name__=='__main__':
    if '--capture' in sys.argv:publish_side()
    else:
        for i in (10,11,12):run_extra(i)
