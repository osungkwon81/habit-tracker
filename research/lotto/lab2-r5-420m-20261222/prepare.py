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
letters="ABCDEFGHIJKLMN"
titles=['기존 7~9게임 유지','4·5개 일치 구성','구성별 기간 변경','번호쌍','세 번호','사용량 분산','비슷한 추첨의 후속 번호','단기 변화·미출현','여러 기간 합의','구성 중복 조절','1·3과의 겹침','흐름별 기준 전환','번호 간격·홀짝','세 요소 결합']
N=8145060
def generate(k):
    r=random.Random(2026122202+2971*k);q=r.choice;used=set()
    while len(used)<16384:
        cap=q([80,160,260,400,640,900,1400,2200,3600,6000,12000])
        if k in [3,4,6,13]:cap=q([120,240,360,600,900,1500,2400,3600,6000,12000])
        n=r.randint(7,9) if k==0 else r.randrange(10)
        style=r.randrange(6) if cap<12000 else 0
        w=r.randrange(4);mode=r.randrange(8)
        value=q([40,90,240,600,1200,2400,5000,8000])
        if k in [3,4,6,7,12,13] and r.random()<.5:value=-value
        priority=q([0,20,60,130,260,500,1200,2400])
        dispersal=q([0,250,750,1500,4000,8000,14000,28000,50000])
        other=q([0,0,0,2,8,15,35,70,100])
        jitter=q([0,10,80,300,800,1500,3500,6500,16000,32000])
        keep=r.randrange(7) if n else 0
        if k==0:w=0
        if k==1:mode=q([1,2])
        if k==2:mode=3
        if k==5:dispersal=q([5000,12000,20000,40000,75000]);w=0
        if k==8:w=0;mode=r.randrange(4)
        if k==9:w=0
        if k==10:other=q([25,50,100,130,180,250]);w=0
        if k==12:w=0
        v=(k,n,cap,style,w,mode,value,priority,dispersal,other,jitter,keep)
        if v not in used:used.add(v);yield v
def pin():
    for f in ['base','data','logs','boards','records','results']:Path(f).mkdir()
    h=read(old/'base/pinned.json');done=read(old/'results/종료기록.json')['files'];files={}
    for p in ['data/set0.bin','data/set1.bin','data/set2.bin','draws.tsv','base/R5.tsv','base/groups.tsv','base/기본비교.csv']:
        assert digest(old/p)==h[p]
        shutil.copyfile(old/p,p);files[p]=h[p]
    for p,v in h.items():
        if p.startswith('../') and (p.endswith('.hpp') or p.endswith('/blind.cpp')):
            assert digest(p)==v;files[p]=v
    for p in ['실험실별.csv','세방식합산.csv']:
        assert digest(old/'results'/p)==done['results/'+p]
        shutil.copyfile(old/'results'/p,'base/'+p);files['base/'+p]=done['results/'+p]
    for b,k in enumerate(letters):
        path=f'base/{k}.tsv'
        with open(path,'x') as f:
            for i,s in enumerate(generate(b),1):print(f'{k}{i:05d}',*s,sep='\t',file=f)
        files[path]=digest(path)
    for p in ['실험계획.md','prepare.py','ranks.py']:files[p]=digest(p)
    save('base/sources.json',files)
    print(clock(time.time()),14*16384)
if __name__=='__main__':pin()
