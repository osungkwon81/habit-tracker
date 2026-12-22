from summary import *
from replay import validate
from zipfile import ZipFile,ZIP_DEFLATED
def check(work):
    q=read('config.json')
    for name,k in q['files'].items():assert sha(name)==k,name
    for f in ['before.sha256','app.sha256']:
        for row in Path(f).read_text().splitlines():
            key,p=row.split(None,1);assert sha(p)==key,p
    trace=Path('trace.tsv').read_text().splitlines()
    last=read('done.json')['last'];assert len(trace)==last
    for i,line in enumerate(trace,1):
        p,stamp,h=line.split()
        assert int(p)==i and sha(f'results/p{p}.npz')==h
        e=read(f'results/select-{p}.json')
        assert e['p']==i and q['at']<=e['at']<=float(stamp)
    assert read('locked.json')['at']<read('results/select-13.json')['at']
    assert read('history.json')['at']<read('results/select-73.json')['at']
    verified=np.loadtxt('verified.tsv',dtype=int)
    for p in [1,13,37,73]:
        z=verified[verified[:,0]==p];assert (load(p)['area'][0,z[:,1]]==z[:,2]).all()
    old=read('original.json')['합산'];new=read('extra.json')
    events=[]
    with Path('새시드-1등.csv').open(encoding='utf-8-sig') as file:
        for row in list(csv.reader(file))[1:]:
            if row[0]=='R5-5V' and int(row[1])!=301:events.append((int(row[1]),int(row[2])))
    checks=[x for x in read('replay.json') if x['firstSlot']]
    if events:checks+=validate(work,events)
    assert len(checks)==new['R5-5V']['grades'][4] and all(t['firstSlot'] for t in checks)
    assert all(x['grades'][4]==0 and x['grades'][3]==0 for x in (old['R5-5V'],old['R6-6A']))
    chosen=read('locked.json')['names']
    count=sum(old[k]['vs'][c]['adjusted'][j][1]>0 for k in chosen for c in ('현행','7+3','R5-5V','R6-6A') for j in (0,1))
    save('verified.json',dict(last=last,hashes=len(trace),fullSets=len(verified),first=checks,positive=count,seconds=read('done.json')['at']-start))
    print('검산',last,'1등',[(c['draw'],c['panel'],c['firstSlot']) for c in checks],count)
def archive(work):
    result=Path.cwd().name
    with ZipFile('sources.zip','x',compression=ZIP_DEFLATED) as f:
        for p in sorted(Path('.').iterdir()):
            if p.suffix in ('.cpp','.py','.kt','.md','.sha256') or p.name in ['draws.tsv','R5.tsv','R6.tsv','R9.tsv','R10.tsv','start.utc']:
                f.write(p,result+'/'+p.name)
        for file in ['base.hpp','spread.hpp']:f.write(work/file,result+'/'+file)
        for file in ['criteria.py','criteria.npz','pool.hpp','models.hpp','spread.cpp','dist.cpp','make.cpp']:
            f.write(prior/file,prior.name+'/'+file)
        for file in ['LottoLaboratoryPool.kt','LottoHedgePool.kt']:
            f.write(Path('../../../app/src/main/java/com/habittracker/data/lotto')/file,result+'/'+file)
    with ZipFile('sources.zip') as f:assert f.testzip() is None
    files=sorted(p for p in Path('.').rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.txt')
    with Path('manifest.txt').open('x') as f:
        for path in files:print(sha(path),path,sep='  ',file=f)
    print('최종 파일',len(files))
if __name__=='__main__':
    (check if sys.argv[1]=='check' else archive)(Path(sys.argv[2]))
