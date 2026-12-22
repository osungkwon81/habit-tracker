from confirm import *
from report import read_summary
def identify_final():
    with (HERE/'main-전체.csv').open(encoding='utf-8-sig') as f:table=list(csv.reader(f))[1:]
    ids=[names.index(row[1]) for row in table[4:412] if int(row[12])>0]
    assert list(map(names.__getitem__,ids))==['I09-03','I16-01','I16-05','P08-02']
    return ids
def setup(ids):
    note='기본 24시드에서 최종 10게임까지 1등이 남은 일반 설정 네 개를 사후 확인한다. 추가 8시드, 앞 시기 4시드, 새 24시드에서 후보 및 최종 등수를 모두 표시한다. 선발 결과는 수정하지 않는다.'
    src=(HERE/'select.cpp').read_text()
    src=src.replace('for(int k=0;k<signs;k++){','for(int k:{9,16}){')
    a=src.index('    void build(){');b=src.index('struct Entry{')
    src=src[:a]+'''    void build(){
        singles(9);singles(16);whole(8);
        assert(next==30);
    }
};
'''+src[b:]
    src=src.replace('for(int t=0;t<cases;t++){','for(int t:{2,12,16,25}){')
    proof=compile_cpp(src,'high')
    put('post-first.json',dict(time=now(),plan=note,ids=ids,compiled=proof,source=digest(HERE/'post_first.py')))
def apply(t,p,ids):
    tick=time.monotonic()
    while not (HERE/f'pool-{t}-{p}.npz').exists():
        if time.monotonic()-tick>1200:raise TimeoutError(t)
        time.sleep(2)
    path=work(t,p);bank=path.with_suffix('.bank')
    src=subprocess.run([WORK/'high',WORK/'draws.tsv',bank,str(p),'1001','1253'],stdout=subprocess.PIPE,check=True)
    x=np.frombuffer(src.stdout,schema).reshape(253,len(ids))
    if t in PRIMARY:
        old=np.memmap(path.with_suffix('.idx'),schema,mode='r',shape=(253,504))
        assert np.array_equal(x,old[:,ids])
        print('verified primary',p,now(),flush=True)
        return
    d=np.memmap(bank,'<u8',mode='r',shape=(253,12000))
    g=d[np.arange(253)[:,None,None],np.take_along_axis(x['ids'],x['k'],axis=-1)]
    r=np.arange(1001,1254)
    s=num(results(d[np.arange(253)[:,None,None],x['ids']],r))
    grade=results(g,r)
    assert np.all(s>=num(grade))
    assert np.all(np.diff(np.sort(x['ids']),axis=2)>0) and np.all(np.diff(np.sort(g),axis=2)>0)
    save(f'finalist-{p}',games=g,counts=s,grades=grade,fair=x['fair'],proof=hashlib.sha256(src.stdout).hexdigest())
    if p%4==1:print('finished through',p,now(),flush=True)
def summarize(ids):
    table=[['구간','ID','묶음수','당첨묶음','당첨률%','5등','4등','3등','2등','1등','후보 1등','공정추첨 5등이상%']]
    for label,tags in [('기본 24시드',PRIMARY),('추가 8시드',EXTRA),('이전 321~600',['early']),('새 24시드',NEW)]:
        if tags==NEW:
            data=[np.load(HERE/f'finalist-{p}.npz') for p in range(102,126)]
            g,s,a=[np.concatenate([x[k] for x in data]) for k in ('grades','counts','fair')]
        else:
            for t,p in pairs(tags):
                path=HERE/f'score-{t}-{p}.npz'
                while not path.exists() or not zipfile.is_zipfile(path):time.sleep(3)
            data=[np.load(HERE/f'score-{t}-{p}.npz') for t,p in pairs(tags)]
            g,s,a=[np.concatenate([x[k][:,ids] for x in data]) for k in ('grades','counts','fair')]
        for j,k in enumerate(ids):
            grade=g[:,j,:];hit=(grade>0).any(-1)
            table.append([label,names[k],len(hit),int(hit.sum()),hit.mean()*100,*num(grade).sum(0).tolist(),s[:,j,4].sum(),a[:,j].mean()*100/D])
    rows('최종1등설정',table)
if __name__=='__main__':
    ids=identify_final()
    setup(ids)
    for t,p in [('x2',5),('x78',81),*pairs(NEW)]:apply(t,p,ids)
    summarize(ids)
