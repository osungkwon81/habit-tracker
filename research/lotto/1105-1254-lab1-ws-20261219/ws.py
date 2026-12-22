from pathlib import Path
import sys,os,contextlib,time,hashlib,subprocess,math,json,csv
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
home=Path(__file__).resolve().parent
old=home.parent/'1105-1254-lab1-streak-20261219'
sys.path.insert(0,str(old))
with contextlib.chdir(old):
    import observed as o
np=o.np
N=o.N
read,save,sha=o.read,o.save,o.sha
keys=['기존','W_FW30_A4800','S_A4800','독립균등','통합균등']
seeds=o.seeds
assert seeds==list(range(2101,2172))+list(range(3001,3011))
probe=np.rint(np.linspace(0,70,50)).astype(int).tolist()+list(range(71,81))
jobs=[seeds[j] for j in probe]
start=1797636221
end=start+10800
def stamp():return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec='seconds')
def path(stage):return Path(f'part{stage}')
def write(file,head,rows):
    with Path(file).open('x',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        if type(head)==str:head=head.split()
        w.writerow(head)
        for r in rows:
            assert len(head)==len(r),(head,r)
            w.writerow(r)
def prior_data():
    with contextlib.chdir(old):
        meta,m,ix=o.loadmenu()
        d=dict(o.actual())
        s,ref=o.allrefs()
        truth=o.rowdata()
    c=[meta['keys'].index(k) for k in keys]
    return s,truth,{k:y[:,:,c] if y.ndim>=3 else y for k,y in d.items()},m[:,:,c],ix[:,:,c]
def check_initial():
    stop=read(old/'종료기록.json')
    assert stop['archive']==sha(old/'검증기록.json') and stop['report']==sha(old/'종합결과.md')
    assert [stop['primary'],stop['secondary']]==keys[1:3]
    verified=read(old/'검증기록.json')['sources']
    for k in ['salts','salts.cpp','고정메뉴.json','결과/실측.json','결과/추가실측.json','rounds/actual.npz','rounds/menu.npy','rounds/indexes.npy','state/fixed.npy','observed.py','seqbase.py']:
        assert sha(old/k)==verified[k]
    for d in ['state','work','logs','결과']:Path(d).mkdir()
    for k in seeds:
        f=f'state/{k}.ref';assert sha(old/f)==verified[f]
        with Path(f).open('xb') as fp:fp.write((old/f).read_bytes())
    save('등록.json',dict(start=start,end=end,stamp=stamp(),checkpoints=[start+1800*k for k in range(1,7)],keys=keys,fixed=stop['anchor'],seeds=seeds,probe=jobs,training=[1105,1204],assessment=[1205,1254],fresh=[hashlib.sha256(f'WS-combine-{j}-v01'.encode()).hexdigest()[:16] for j in range(1,7)],proof={str(k):sha(k) for k in [old/'종료기록.json',old/'검증기록.json',old/'salts',o.cov/'draws.tsv','plan.md','ws.py','fresh.py']}))
    print('Registered',stamp(),len(jobs),o.prev,o.orig,flush=True)
if __name__=='__main__':check_initial()
