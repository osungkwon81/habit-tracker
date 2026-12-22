from pathlib import Path
import datetime as dt,time,hashlib,shutil,json
P=Path('../lab2-6h-20261220')
def clock(t):return dt.datetime.fromtimestamp(t,dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def read(f):return json.loads(Path(f).read_text())
def save(f,x):
    dest=Path(f);assert not dest.exists()
    tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(x,ensure_ascii=False,indent=1));tmp.replace(dest)
def pin():
    start=int(time.time())
    for d in ['data','base','boards','logs','records','results']:Path(d).mkdir()
    old=read(P/'results/종료기록.json')['files']
    for name in ['extra.sha256','search.sha256','pin.sha256','records/locked.json','records/c-lock.json','results/기본비교.csv','data/set2.bin','records/c12.json']:
        assert digest(P/name)==old[name],name
    manifest={}
    for f in ['extra.sha256','search.sha256','pin.sha256']:
        for row in (P/f).read_text().splitlines():
            h,p=row.split(maxsplit=1);assert digest(P/p)==h,p
            manifest[str(P/p)]=h
    def copy(f,name):
        dest=Path(name)
        shutil.copyfile(P/f,dest);manifest[str(dest)]=digest(dest)
    for i in range(3):copy(f'data/set{i}.bin',f'data/set{i}.bin')
    for f in ['draws.tsv','base/groups.tsv','base/R5.tsv','records/locked.json','records/c-lock.json','results/기본비교.csv','results/종료기록.json']:
        copy(f,'base/'+Path(f).name)
    c=read('base/c-lock.json')['file']
    b=read('base/locked.json')['files'][0]
    assert b['k']==-1 and c['k']==4 and c['spec']==read(P/'records/c12.json')['best']['spec']
    for item,n in [(b,'R5'),(c,'C')]:
        assert digest(P/item['path'])==item['sha']==old[item['path']]
        copy(item['path'],'base/'+n+'.bin')
    Path('base/case.txt').write_text(' '.join(map(str,c['spec']))+'\n')
    for f in ['실험계획.md','pin.py','base/case.txt']:manifest[f]=digest(f)
    save('base/frozen.json',dict(start=start,end=start+10800,kst=[clock(start),clock(start+10800)],spec=c['spec'],files=manifest))
    print(start,clock(start),clock(start+10800),len(manifest))
if __name__=='__main__':pin()
