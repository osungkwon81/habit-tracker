from pathlib import Path
import time,datetime as dt,hashlib,json,shutil
H=Path('../30games-hybrid-3h-20261220')
M=Path('../30games-9h-20261220')
P=Path('../1105-1254-lab1-coverage-20261217')
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def read(f):return json.loads(Path(f).read_text())
def clock(t):return dt.datetime.fromtimestamp(t,dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')
def save(f,obj):
    dest=Path(f);assert not dest.exists()
    tmp=dest.with_suffix('.temp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=1))
    tmp.replace(dest)
def pin():
    start=int(time.time())
    with open('start.time','x') as f:print(start,file=f)
    for d in ['data','base','logs','records','results','boards']:Path(d).mkdir(exist_ok=True)
    manifest={}
    def put(f,dest):
        shutil.copyfile(f,dest);manifest[str(dest)]=digest(dest)
    for f in ['실험계획.md','pin.py','start.time']:manifest[f]=digest(f)
    for f,v in read(H/'results/종료기록.json')['files'].items():assert digest(H/f)==v,f
    for f,h in read(H/'base/DE.json')['files'].items():assert digest(H/f)==h,f
    for f in ['runs/locked.json','base/DE.json','hybrid.hpp','core.hpp','results/기본비교.csv','results/종료기록.json']:
        put(H/f,Path('base')/Path(f).name)
    for f in ['groups.hpp','couple.hpp','blind.cpp','geometry30.cpp','Board.kt','signals.bin','draws.tsv']:
        put(M/f,Path('base')/f)
    for f in ['draws.tsv','signals.bin']:
        put(M/f,Path(f))
    put(H/'base/layout18.tsv','base/layout18.tsv')
    for f in ['LottoBalancedI09','LottoLaboratoryPool','LottoHedgePool','LotteryPrizeDiagnostics']:
        app=Path('../../../app/src/main/java/com/habittracker/data/lotto')/(f+'.kt')
        assert digest(app)==digest(P/'source'/app.name)
    rules=read('base/DE.json')
    sets={k:rules[k] for k in ['configB','configD']}
    for d in read('base/locked.json')['files']:
        if d['tier'] not in [27,29]:continue
        assert digest(H/d['file'])==d['sha']
        tag='H'+str(d['tier']);sets[tag]=d['rule']
        put(H/d['file'],'base/'+tag+'.raw')
    for p in list(range(2101,2201))+list(range(3001,3011)):
        put(H/f'base/X{p}.raw',f'base/X{p}.raw')
    for p in range(2101,2117):
        row=(P/f'fixed/{p}.tsv').read_text().splitlines()[0].split()[:33]
        assert int(row[0])==1105 and int(row[1])==p
        dest=Path(f'base/pre{p}.tsv');dest.write_text(' '.join(row)+'\n');manifest[str(dest)]=digest(dest)
    for f in (H/'hands').glob('*.origin'):put(f,Path('data')/f.name)
    assert len(list(Path('data').glob('*.origin')))==174
    lines=[' '.join(map(str,sets[k])) for k in ['configB','configD','H27','H29']]
    Path('base/config.txt').write_text('\n'.join(lines)+'\n')
    manifest['base/config.txt']=digest('base/config.txt')
    save('base/fixed.json',dict(start=clock(start),end=clock(start+7200),seeds=sets,files=manifest))
    print(clock(start),clock(start+7200),start,len(manifest))
if __name__=='__main__':pin()
