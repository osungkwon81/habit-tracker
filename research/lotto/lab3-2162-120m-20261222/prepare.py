from pathlib import Path
import datetime as dt,time,hashlib,shutil,json
P=Path('../lab2-6h-20261220')
def clock(t):return dt.datetime.fromtimestamp(t,dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def read(f):return json.loads(Path(f).read_text())
def save(f,x):
    dest=Path(f);assert not dest.exists()
    tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(x,ensure_ascii=False,indent=1));tmp.replace(dest)

import random
old=Path('../dual23-210m-20261221')
letters='ABCD'
N=8145060
def stream(b):
    r=random.Random(2162000+b);pick=r.choice;seen=set()
    while len(seen)<16384:
        s=[b,r.randrange(4),r.randrange(8),pick([1,2,3,5,8,13,21,34,55,89,144]),pick([0,1,3,5,10,20,30,60,100]),pick([0,1,5,20,40,90,140]),pick([0,2,5,10,20,30,50,100]),pick([-2000,-500,-100,0,100,500,2000]),pick([0,300,1500,5000,13000]),pick([0,100,900,3000,14000,50000]),r.randrange(6),r.randrange(6)]
        if b==0:s[7:]=[0,0,0,0,0]
        if b==1:s[8]=pick([32,64,128,250,400,600]);s[10]=r.randint(6,9)
        if b==2:s[8]=pick([15,45,90,160,350,700,1300,2100]);s[10]=r.randrange(3);s[11]=0
        if b==3:s[7]=r.randrange(4);s[8]=pick([8,16,32,52,104]);s[9]=0;s[10]=pick([0,1,2,3,5]);s[11]=pick([0,1,2,3,5])
        if tuple(s) not in seen:seen.add(tuple(s));yield s
def setup():
    for d in ['base','data','records','results','boards','logs']:Path(d).mkdir()
    known=read(old/'base/pinned.json');prior=read(old/'results/종료기록.json')['files']
    pinned={}
    def copy(f,to,h):
        assert digest(f)==h,str(f)
        shutil.copyfile(f,to);pinned[to]=h
    for p in ['draws.tsv','data/set0.bin','data/set1.bin','data/set2.bin','base/R5.tsv','base/groups.tsv']:
        copy(old/p,p,known[p])
    for p in ['실험실별.csv','세방식합산.csv']:
        copy(old/'results'/p,'base/'+p,prior['results/'+p])
    for p,h in known.items():
        if p.startswith('../') and p.endswith('.hpp'):assert digest(p)==h;pinned[p]=h
    for row in (P/'pin.sha256').read_text().splitlines():
        h,p=row.split(maxsplit=1)
        if p=='signals.bin':copy(P/p,p,h)
    assert 'signals.bin' in pinned
    for b,key in enumerate(letters):
        name=f'base/{key}.tsv'
        with open(name,'x') as f:
            for i,s in enumerate(stream(b),1):print(f'{key}{i:05d}',*s,sep='\t',file=f)
        pinned[name]=digest(name)
    for p in ['prepare.py','실험계획.md']:pinned[p]=digest(p)
    save('base/protocol.json',pinned)
    print(clock(time.time()),'pinned',len(pinned),'settings',4*16384)
if __name__=='__main__':setup()
