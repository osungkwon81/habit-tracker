import sys,os,time,csv,contextlib,hashlib,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
td=root.parent/'1105-1254-lab1-td-20261218'
sys.path.insert(0,str(td))
with contextlib.chdir(td):
    import finalists as f
    from finalists import read,save,sha,groups,np,N,typ,prev,old,grade,ci,bands,mu,dataType,ThreadPoolExecutor,orig,cov
from collections import Counter
start=1797602617
end=start+600
out=Path('결과')
base=['기존','G-001-90-4','H-001-60-4']
def rows(file):
    with Path(file).open(encoding='utf-8-sig') as fp:return list(csv.reader(fp))[1:]
def table(name,lines):
    with (out/(name+'.csv')).open('x',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(lines)
def seedfile(seed):return Path(f'state/{seed}.bin')
def init():
    for path in [out,Path('state'),Path('logs'),Path('runs'),Path('sel')]:path.mkdir()
    assert read(td/'종료기록.json')['archive']==sha(td/'검증기록.json')
    before=read(td/'검증기록.json')
    for path in ['결과/사후조건대조.csv','결과/전체설정.csv','결과/추가전체설정.csv','결과/후보확정.json','결과/요약.json','결과/추가요약.json','mix.hpp','frontier.hpp','pair.cpp','pair','ledger','ledger.cpp']:
        assert sha(td/path)==before['files'][path]
    candidates=[r[0] for r in rows(td/'결과/사후조건대조.csv') if r[2]=='True']
    assert len(candidates)==298 and Counter(k[0] for k in candidates)=={'Z':279,'J':15,'D':4}
    save('등록.json',dict(start=start,end=end,when=time.time(),archive=sha(td/'검증기록.json'),prior=sha(td/'종료기록.json'),base=base,keys=candidates,seeds=groups,draws=[1105,1254],files={str(p):sha(p) for p in ['계획.md','hz.py',cov/'draws.tsv',td/'결과/사후조건대조.csv']}))
    proof={}
    for i,seq in enumerate(groups):
        with contextlib.chdir(td):
            p=f.freezeplan()
            s,z=f.games(i,f.baseline+base[1:])
            r=f.combined('H',i)[0][:,:,:5]
            for t in 'GZHD':f.loadset(t,i)
        for j,seed in enumerate(seq):
            name=seedfile(seed)
            with name.open('xb') as fp:np.concatenate([r[j],z[j,:,4:]],axis=1).tofile(fp)
            proof[str(name)]=sha(name)
        print(i,z.shape,int(time.time()),flush=True)
    save('state/基準.json',dict(files=proof,when=time.time()))
def source(i):
    d=read('state/基準.json')
    for k in groups[i]:assert sha(seedfile(k))==d['files'][str(seedfile(k))]
    with contextlib.chdir(td):s,_=f.source(i)
    return s,np.stack([np.fromfile(seedfile(k),typ).reshape(150,7) for k in groups[i]])
if __name__=='__main__':init()
