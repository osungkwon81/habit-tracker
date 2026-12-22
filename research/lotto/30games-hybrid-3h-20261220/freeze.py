from pathlib import Path
import time,hashlib,json,shutil,datetime as dt
P=Path('../30games-9h-20261220')
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,obj):
    with Path(p).open('x') as f:json.dump(obj,f,indent=1,ensure_ascii=False)
def clock(t):return dt.datetime.fromtimestamp(t,dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')
def check():
    for folder in ['base','logs','results','runs','hands']:Path(folder).mkdir(exist_ok=True)
    ts=int(time.time())
    with open('start.time','x') as f:print(ts,file=f)
    old=read(P/'results/종료기록.json')
    for f,h in old['files'].items():assert digest(P/f)==h,f
    keys={}
    for mode in ['X','E']:
        for file,h in read(P/f'records/blind{mode}.json')['files'].items():
            assert digest(P/file)==h
            path=Path('base')/Path(file).name
            shutil.copyfile(P/file,path);keys[str(path)]=h
    for f in ['records/06.json','records/12.json','records/18.json','records/layout18.tsv','results/핵심비교.csv','draws.tsv','input.sha256','groups.hpp','couple.hpp','blind.cpp','geometry30.cpp','Board.kt']:
        dst=Path('base')/Path(f).name
        shutil.copyfile(P/f,dst);keys[str(dst)]=digest(dst)
    for x in (P/'input.sha256').read_text().splitlines():
        h,f=x.split();assert digest(P/f)==h;keys[str(P/f)]=h
    for x in (P/'plan.sha256').read_text().splitlines():
        h,f=x.split();assert digest(P/f)==h;keys[str(P/f)]=h
    for a in ['LottoBalancedI09','LottoLaboratoryPool','LottoHedgePool','LotteryPrizeDiagnostics']:
        f=Path('../../../app/src/main/java/com/habittracker/data/lotto')/(a+'.kt')
        assert digest(f)==digest(Path('../1105-1254-lab1-coverage-20261217/source')/f.name)
    d=read('base/12.json')['arms']['D']['winner']['spec']
    b=read('base/06.json')['arms']['B']['winner']['spec']
    e=read('base/18.json')['arms']['E']['winner']
    assert list(map(int,Path('base/layout18.tsv').read_text().split()[4:34]))==e['spec']
    save('base/DE.json',dict(start=clock(ts),configB=b,configD=d,layoutE=e,files=keys,plan=digest('설계.md')))
    print(ts,clock(ts),clock(ts+10800),len(keys),d,e['area'],flush=True)
if __name__=='__main__':check()
