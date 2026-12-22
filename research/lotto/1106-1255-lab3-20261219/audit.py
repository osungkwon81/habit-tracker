from metrics import *
from collections import Counter
def check_pair(tags,idxs,first):
    cols=0
    for tag in tags:
        n=len(getcodes(tag));cols+=n
        for p in idxs:
            x=deck(tag,p,first,True)
            assert x.shape==(150,n,10)
            if getcodes(tag)[0]==0:
                old=np.loadtxt(f'base/{p}.tsv',dtype='<u8')
                assert old.shape==(150,13) and np.all(old[:,0]==np.arange(first,first+150))
                assert np.all(old[:,1]==p)
                assert np.array_equal((np.uint64(0x4449524543543235+p*0x1D2BA63)^(1000003*old[:,0])),old[:,2])
                g=np.fromfile(out/tag/f'{p}.decks','<u8').reshape(150,n,10)
                assert np.array_equal(old[:,3:],g[:,0])
                if p==2101:
                    fixed=list(map(int,Path('../K040-203-10-asof1254/anchor.tsv').read_text().split()))
                    assert fixed[:13]==old[-1].tolist()
    assert cols==38
def probe(tag,seed,first):
    src=np.loadtxt('draws.tsv',dtype='i4')
    g=np.fromfile(out/tag/f'{seed}.decks','<u8').reshape(150,-1,10)
    z=np.fromfile(out/tag/f'{seed}.scores','u1').reshape(150,-1,10)
    for t in [0,49,50,98,99,100,149]:
        d=src[first-1+t]; win=set(d[1:7])
        for i,ten in enumerate(g[t]):
            c=Counter()
            for game in ten:
                a={j+1 for j in range(45) if int(game)&(1<<j)}
                n=len(a&win)
                if n>=3:c[1 if n==6 else (2 if d[7] in a else 3) if n==5 else (4 if n==4 else 5)]+=1
            assert [c[k] for k in [5,4,3,2,1]]==list(z[t,i,:5])
def verify():
    for path,sha in plan['sources'].items():assert digest(path)==sha
    a=read(out/'첫선정.json');b=read(out/'학습선정.json')
    for d in [a,b]:
        for path,sha in d['inputs'].items():assert digest(path)==sha
    assert read('secondary.done')['plan']==digest('comparison-plan.json')
    check_pair(['main','prediction'],test,1106)
    check_pair(['reserve','extra'],more,1106)
    for tag in ['main','prediction']:
        for p in [2101,2171,2200]:probe(tag,p,1106)
    for tag in ['reserve','extra']:probe(tag,3001,1106)
    print('rechecked',len(primary)*150*110*10,'games',now(),flush=True)
    summary=read(out/'comparison.json')
    for name,sha in summary['tables'].items():assert sha==digest(name)
    a,c=totals()
    assert c.shape==(100,150,728,5)
    rows=list(csv.reader(open(out/'전체비교.csv',encoding='utf-8-sig')))[1:]
    assert len(rows)==2184
    for r in rows:
        idx=keys.index(int(r[0]));n=int(r[3])
        gg=c[:,-n:,idx]
        assert tuple(map(int,r[9:14]))==tuple(gg.sum((0,1)))
        assert int(r[7])==int(np.count_nonzero(gg.any(-1)))
        assert abs(float(r[8])-int(r[7])/int(r[6]))<1e-12
    save(out/'verification.json',dict(ends=now(),cases=len(keys),primary=len(primary),raw_shape=c.shape,panel=[2101,2200],sample_check=[2101,2171,2200,3001],rows=len(rows),draws=digest('draws.tsv'),anchor=digest('base.sha256'),plan=digest('comparison-plan.json')))
if __name__=='__main__':verify()
