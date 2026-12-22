from finalists import *
def rows(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
def cross(p,i):
    pre=['','추가'][i]
    seq=groups[i];keys=keylist(p);s,x=games(i,keys)
    ref=read(out/(pre+'요약.json'))
    assert ref['plan']==sha(out/'후보확정.json')
    draws=np.loadtxt(cov/'draws.tsv','i8')[1104:1254]
    assert np.array_equal(draws[:,0],np.arange(1105,1255))
    masks=(1<< (draws[:,1:].astype('u8')-1))
    assert all(len(set(line))==7 for line in masks)
    answers=masks[:,:6].sum(1)
    other=np.bitwise_count(s['anchor']&answers[None,:,None]).max(-1)>=3
    fit=np.bitwise_count(x['g']&answers[None,:,None,None])
    bonus=(x['g']&masks[None,:,6,None,None])>0
    m=fit.max(-1)>=3;single=m&~other[:,:,None];joint=m|other[:,:,None]
    ids=rows(out/(pre+'단독회차.csv'))
    assert len(ids)==len(seq)*len(keys)
    for label,seed,last,prev0,total,draw in ids:
        j=keys.index(label);k=seq.index(int(seed));v=np.flatnonzero(single[k,:,j])+1105
        assert list(v)==list(map(int,draw.split()))
        assert [sum(v>=1205),sum(v>=1155),len(v)]==[int(last),int(prev0),int(total)]
    a=rows(out/(pre+'핵심비교.csv'));assert len(a)==len(keys)
    for j,k in enumerate(keys):
        r=ref['details'][k]
        assert a[j][0]==k
        assert np.allclose(x['v'][:,:,j].mean((0,1))*100/N,np.asarray(a[j][5:7],float),atol=1e-10,rtol=0)
        assert np.allclose(np.array(a[j][9:18],float),np.array([[m[:,-q:,j].mean()*100,single[:,-q:,j].sum()/len(seq),joint[:,-q:,j].mean()*100] for q in [50,100,150]]).flatten(),atol=1e-10,rtol=0)
        for title,l,h in bands:
            metric=r['bins'][title]
            n=fit[:,l:h,j];b=bonus[:,l:h,j]
            assert metric['grades']==[(n==3).sum(),(n==4).sum(),((n==5)&~b).sum(),((n==5)&b).sum(),(n==6).sum()]
            assert [m[:,l:h,j].sum(),single[:,l:h,j].sum(),joint[:,l:h,j].sum()]==[metric['h'],metric['b'],metric['j']]
    # The combined row includes the union of every frontier. Recheck the negative bound
    # directly with integer arithmetic, including all candidates at the original widths.
    cert=read(out/'가능범위.json')['data'][i][-1]
    c=round(cert[4]*10**6);w=np.array([c,10**6-c],dtype='i8')
    target=x['v'][:,:,2:4].sum((0,1)).max(0)
    best=np.zeros((len(seq),150),dtype='i8');raw=[]
    for t in common:
        a=loadset(t,i)
        val=np.stack([a['options']['v'][:,:,start:start+8]@w for start in range(0,a['options'].shape[2],8)],axis=2).max((2,3))
        best=np.maximum(best,val)
        if t!='T':
            assert (a['basis']['qty']==12000).all()
            raw.append([t,int(a['basis']['qty'].sum())])
    num=int(best[:,:50].sum()+2*best[:,100:].sum()-target@w)
    upper=num*100/(len(seq)*150*10**6*N)
    assert abs(upper-cert[3])<1e-10
    if not i:assert num<0
    print(i,len(ids),num,upper,int(time.time()),flush=True)
    return dict(seeds=len(seq),hands=len(seq)*150*len(keys),solo=len(ids),methods=len(keys),num=num,weight=c,maxSimultaneousGain=upper,raw=raw)
if __name__=='__main__':
    p=freezeplan()
    result=[cross(p,i) for i in range(2)]
    save(out/'대조기록.json',dict(time=time.time(),checked=result,source=sha('crosscheck.py')))
