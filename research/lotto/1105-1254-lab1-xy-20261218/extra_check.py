from extra_score import *
def wait_for_file(path):
    while not path.is_file():
        if time.time()>1797599520:raise TimeoutError(path)
        time.sleep(4)
def csvrows(name):
    with (ext/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
def check20(plan,i):
    pre=['','추가'][i];wait_for_file(ext/(pre+'요약.json'));wait_for_file(ext/(pre+'설정수.json'))
    data=info(i);keys=finalists(plan)
    s,x=getnew(keys,i)
    draws=np.loadtxt(cov/'draws.tsv',dtype='i8')[1104:1254];assert list(draws[:,0])==list(range(1105,1255))
    w=np.left_shift(np.uint64(1),draws[:,1:].astype('u8')-1)
    masks=w[:,:6].sum(-1)
    pri=3<=np.bitwise_count(s['anchor']&masks[None,:,None]).max(-1)
    matches=np.bitwise_count(x['g']&masks[None,:,None,None]);bonus=(x['g']&w[None,:,6,None,None])>0
    hits=matches.max(-1)>=3;solo=hits&~pri[:,:,None];total=hits|pri[:,:,None]
    it=csvrows(pre+'단독회차');assert len(it)==len(keys)*len(s)
    for row in it:
        k,u,a,b,c,e,f,ids=row;j=keys.index(k);t=groups[i].index(int(u))
        z=np.flatnonzero(solo[t,:,j])+1105
        assert list(map(int,ids.split()))==list(z)
        assert [int(a),int(b),int(c),int(e),int(f)]==[(z>=1205).sum(),(z>=1155).sum(),len(z),hits[t,:,j].sum(),total[t,:,j].sum()]
    core={r[0]:r for r in csvrows(pre+'핵심비교')};allrows=csvrows(pre+'전체설정');allmap={r[0]:r for r in allrows}
    assert len(allrows)==len(allmap)==plan['counts']['all']
    for j,k in enumerate(keys):
        m=data['details'][k];r=core[k]
        assert r[1]==tagof(k)
        assert np.allclose(np.asarray(r[5:7],float),x['v'][:,:,j].mean((0,1))*100/N,rtol=0,atol=1e-10)
        if j>=8:
            assert np.allclose(np.array(allmap[k][-9:],float),np.array(r[9:18],float),rtol=0,atol=1e-10)
        for title,l,h in bands:
            b=m['bins'][title];n=matches[:,l:h,j];q=bonus[:,l:h,j]
            assert [(n==3).sum(),(n==4).sum(),((n==5)&~q).sum(),((n==5)&q).sum(),(n==6).sum()]==b['grades']
            assert [b['h'],b['b'],b['j']]==[hits[:,l:h,j].sum(),solo[:,l:h,j].sum(),total[:,l:h,j].sum()]
        assert list(map(int,r[-5:]))==m['bins']['최근150']['grades']
    threshold=len(s)*150
    up,down=ecounts(i);allow=0;maxkey=None;rise=0
    for row in allrows:
        b=np.array(row[11:17],float).reshape(2,3)
        assert np.allclose(b.mean(1),np.array(row[2:4],float),rtol=0,atol=1e-10)
        steady=bool((np.diff(b,axis=1)>0).all());rise+=int(steady);assert str(steady)==row[17]
        if not i:
            a,j=float(row[4]),float(row[5])
            if int(row[8])!=threshold or min(a,j)<=0 or plan['sd'][row[0][0]]>=data['raw']['Y']['theory']:continue
            edge=min(int(row[6])-up,down-int(row[7]))
            if edge<=0:continue
            allow+=1
            score=steady,edge,min(a,j),j,-plan['sd'][row[0][0]]
            if maxkey is None or score>maxkey:best=row[0];maxkey=score
    if not i:assert rise==plan['counts']['steady'] and best==plan['goals']['main'] and allow==plan['counts']['joint']
    print(i,len(it),len(allrows),rise,time.time(),flush=True)
    return dict(count=len(allrows),solo=len(it),keys=keys,steady=rise,snapshot=sha(ext/(pre+'핵심비교.csv')))
if __name__=='__main__':
    p=waitExt()
    save(ext/'대조기록.json',dict(main=check20(p,0),extra=check20(p,1)))
