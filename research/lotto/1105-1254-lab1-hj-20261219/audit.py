from scoring import *
def run():
    l=locked();ns=names(l)
    stats=read('cache/result0.json')['detail']
    raw=np.loadtxt(o.cov/'draws.tsv',dtype='i4')[-150:]
    assert np.array_equal(raw[:,0],np.arange(1105,1255))
    with np.load(out/'기본게임.npz') as z:
        g=z['deck'];orig=z['rank'];m=z['new']
    assert eng.fingerprint(g)==read('cache/check0.json')['cards'] and g.shape==(81,150,15,10)
    labels=np.zeros_like(orig)
    for t,row in enumerate(raw.tolist()):
        hits=set(row[1:7]);bonus=row[7];memo={}
        assert len(hits)==6 and bonus not in hits
        for a,methods in enumerate(g[:,t].tolist()):
            both=set(methods[1]+methods[2])
            for j,ten in enumerate(methods):
                assert len(set(ten))==10
                for v,x in enumerate(ten):
                    if x not in memo:
                        p=set();y=x
                        while y:
                            low=y&-y;y-=low;p.add(low.bit_length())
                        assert len(p)==6 and 1<=min(p)<=max(p)<=45
                        n=len(p&hits)
                        memo[x]=5 if n==6 else 4 if n==5 and bonus in p else 3 if n==5 else 2 if n==4 else 1 if n==3 else 0
                    labels[a,t,j,v]=memo[x]
                    if 3<=j<13:assert bool(m[a,t,j-3,v])==(x not in both)
    assert np.array_equal(labels,orig)
    h=labels.max(-1)
    def sums(x):
        w=x>0;links=w[:,1:]&w[:,:-1]
        return np.stack([q.sum((0,1)) for q in (links,x>1,links&(x[:,1:]>x[:,:-1]),w)],axis=1)
    tests=0
    for tag,ix in [('기본',slice(0,71)),('추가',slice(71,81))]:
        for title,a,b in periods:
            y=h[ix,a:b];r=labels[ix,a:b];v=sums(y)
            for i,nm in enumerate(ns):
                line=stats[tag][nm][title]
                assert v[i].tolist()==line['totals']
                assert [int((r[:,:,i]==j).sum()) for j in range(1,6)]==line['grades']
                assert abs(100*v[i,-1]/(len(y)*(b-a))-line['rate'])<1e-9
            if not title.startswith('최근'):continue
            om=[]
            for t in range(b-a):
                tmp=y.copy();tmp[:,t]=0
                sub=sums(tmp)
                om.append(sub[3:13,None]-sub[None,:3])
            local=np.array(om)
            for j,name in enumerate(l['labels']):
                for f,ref in enumerate(controls):
                    s=stats[tag][name][title]['versus'][ref]
                    assert s['floor']==local[:,j,f].min(0).tolist()
                    assert s['both']==(local[:,j,f,:2]>0).all(1).sum()
                    tests+=b-a
    save(out/'재검산.json',dict(when=time.time(),source=sha('audit.py'),archive=sha(out/'기본게임.npz'),games=g.size,tests=tests,names=ns))
    print('verified',g.size,tests,stamp())
if __name__=='__main__':run()
