from results import *
def checkfile(f,deadline=1797598335):
    while not f.exists():
        if time.time()>deadline:raise TimeoutError(str(f))
        time.sleep(3)
def listed(stem):
    with (out/(stem+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
def review(p,i):
    pre=['','추가'][i];checkfile(out/(pre+'요약.json'));checkfile(out/(pre+'전체건수.json'))
    q=summary(i);keys=capture(p)
    s,v=cards(keys,i);num=len(s)
    a=np.loadtxt(cov/'draws.tsv',dtype=int)[1104:1254]
    assert list(a[:,0])==list(range(1105,1255))
    winmask=sum(np.left_shift(np.uint64(1),np.uint64(a[:,j]-1)) for j in range(1,7))
    bonus=np.left_shift(np.uint64(1),np.uint64(a[:,7]-1))
    fixed=(np.bitwise_count(s['anchor']&winmask[None,:,None]).max(-1)>=3)
    grades=np.bitwise_count(v['g']&winmask[None,:,None,None])
    add=(v['g']&bonus[None,:,None,None])!=0
    hits=grades.max(-1)>=3;solo=hits&~fixed[:,:,None];union=hits|fixed[:,:,None]
    solo_list=listed(pre+'단독회차');assert len(solo_list)==num*len(keys)
    for k,seed,num50,num100,num150,own,merged,d in solo_list:
        j=keys.index(k);u=groups[i].index(int(seed))
        exped=(np.flatnonzero(solo[u,:,j])+1105).tolist()
        assert exped==list(map(int,d.split()))
        assert [int(num50),int(num100),int(num150),int(own),int(merged)]==[sum(t>=1205 for t in exped),sum(t>=1155 for t in exped),len(exped),hits[u,:,j].sum(),union[u,:,j].sum()]
    compare={x[0]:x for x in listed(pre+'핵심비교')}
    grid=listed(pre+'전체설정')
    assert len(grid)==p['counts']['all']
    full={r[0]:r for r in grid}
    for j,k in enumerate(keys):
        ref=q['details'][k];z=compare[k];scope=q['raw'][tagof(k)]
        assert np.allclose([scope['mean'],scope['sd'],scope['sdDraw']],np.array(z[2:5],float),atol=1e-11,rtol=0)
        assert np.allclose(v['v'][:,:,j].mean((0,1))*100/N,np.array(z[6:8],float),atol=1e-10,rtol=0)
        if j>=4:
            assert np.allclose(np.array(full[k][-9:],float),np.array(z[11:20],float),atol=1e-11,rtol=0)
        for title,l,h in bands:
            b=ref['bins'][title]
            assert [b['h'],b['b'],b['j']]==[hits[:,l:h,j].sum(),solo[:,l:h,j].sum(),union[:,l:h,j].sum()]
            g=grades[:,l:h,j];v2=add[:,l:h,j]
            assert [(g==3).sum(),(g==4).sum(),((g==5)&~v2).sum(),((g==5)&v2).sum(),(g==6).sum()]==b['grades']
        assert np.array_equal(np.array(z[-5:],int),ref['bins']['최근150']['grades'])
    # Check all aggregation, including chronological gains, straight from the three fifty-draw blocks.
    tally=0;pk=0;possible=0
    for r in grid:
        v0=np.array(r[14:20],float).reshape(2,3)
        assert np.allclose(v0.mean(1),np.array(r[2:4],float),atol=1e-10,rtol=0)
        ok=(np.diff(v0,axis=1)>0).all();tally+=int(ok)
        assert ok==(r[7]=='True')
        if not i and p['dev'][r[0][0]]<p['dev']['Y'] and min(float(r[4]),float(r[5]))>0:
            possible+=1
            score=(int(ok),float(r[6]),float(r[5]),int(r[9]),-p['dev'][r[0][0]])
            if pk==0 or score>pk:pk=score;best=r[0]
    if not i:assert tally==p['counts']['steady'] and best==p['chosen']['main'] and possible==p['counts']['both']
    print('verified',i,len(keys),len(solo_list),len(grid),tally,time.time(),flush=True)
    return dict(keys=keys,rows=len(solo_list),trials=len(grid),trend=tally,source=sha('review.py'))
if __name__=='__main__':
    p=wait_chosen()
    save(out/'검토.json',dict(main=review(p,0),extra=review(p,1)))
