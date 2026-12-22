from pathlib import Path
import time,datetime as dt,hashlib,json,shutil
HD=Path('../30games-HD-2h-20261220')
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def read(f):return json.loads(Path(f).read_text())
def clock(t):return dt.datetime.fromtimestamp(t,dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')
def save(f,obj):
    path=Path(f);assert not path.exists()
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=1))
    tmp.replace(path)
def pin():
    start=int(time.time())
    for d in ['base','data','logs','records','boards','results']:Path(d).mkdir(exist_ok=False)
    files={}
    for f,h in read(HD/'results/종료기록.json')['files'].items():
        assert digest(HD/f)==h,f
        if f.startswith('data/') or f in ['base.hpp','transfer.hpp']:files[str(HD/f)]=h
    previous=read(HD/'base/fixed.json')
    for f,h in previous['files'].items():assert digest(HD/f)==h
    def copy(f,to):
        shutil.copyfile(HD/f,to)
        files[to]=digest(to)
    for f in ['base/H27.raw','base/layout18.tsv','draws.tsv','base/fixed.json','records/locked.json','results/반복별비교.csv','results/종료기록.json']:
        copy(f,'base/'+Path(f).name)
    config={k:previous['seeds'][k] for k in ['H27','configD','configB']}
    for row in read('base/locked.json')['files']:
        if row['flat'] and row['k'] in [27,29]:
            assert digest(HD/row['file'])==row['sha']
            k='T'+str(row['k'])
            copy(row['file'],'base/'+k+'.raw');config[k]=row['spec']
    Path('base/t27.txt').write_text(' '.join(map(str,config['T27']))+'\n')
    for f in ['pin.py','실험계획.md','base/t27.txt']:files[f]=digest(f)
    for path in [Path('../30games-hybrid-3h-20261220')/f for f in ['core.hpp','hybrid.hpp']]+[Path('../30games-9h-20261220')/f for f in ['blind.cpp','groups.hpp','couple.hpp']]:
        assert digest(path)==digest(HD/'base'/path.name)
        files[str(path)]=digest(path)
    save('base/plan.json',dict(start=start,end=start+10800,KST=[clock(start),clock(start+10800)],config=config,files=files))
    print(start,clock(start),clock(start+10800),len(files))
if __name__=='__main__':pin()
