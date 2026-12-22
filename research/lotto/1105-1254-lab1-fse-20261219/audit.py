from performance import *
def validate():
    lock=locked()
    name=refs+lock['labels']+['독립균등']
    base=read('cache/eval0.json')
    raw=np.loadtxt(o.cov/'draws.tsv',dtype='i4')[-150:]
    assert np.array_equal(raw[:,0],np.arange(1105,1255))
    with np.load(out/'고정게임.npz') as fp:
        g=fp['deck'];h=fp['h'];grades=fp['r']
    assert base['digest']==eng.fingerprint(g)
    assert g.shape==(81,150,9,10)
    labels=np.zeros_like(grades)
    for t,row in enumerate(raw.tolist()):
        wins=set(row[1:7]);bonus=row[7];memo={}
        assert len(wins)==6 and bonus not in wins
        for i,way in enumerate(g[:,t].tolist()):
            for j,tickets in enumerate(way):
                assert len(set(tickets))==10
                for ticket in tickets:
                    if ticket not in memo:
                        values=set()
                        rest=ticket
                        while rest:
                            low=rest&-rest;rest-=low;values.add(low.bit_length())
                        assert len(values)==6 and 1<=min(values)<=max(values)<=45
                        count=len(wins&values)
                        memo[ticket]=5 if count==6 else 4 if count==5 and bonus in values else 3 if count==5 else 2 if count==4 else 1 if count==3 else 0
                    a=memo[ticket]
                    if a:labels[i,t,j,a-1]+=1
    assert np.array_equal(labels,grades)
    x=np.where(labels>0,np.arange(1,6),0).max(-1)
    assert np.array_equal(x,h)
    def stats(x):
        win=x>0
        adj=win[:,:-1]&win[:,1:]
        up=adj&(x[:,1:]>x[:,:-1])
        return np.stack([f.sum((0,1)) for f in [adj,x>1,up,win]],1)
    tests=0
    for tag,ix in [('기본',slice(0,71)),('추가',slice(71,81))]:
        details=base['details'][tag]
        for title,a,b in periods:
            sub=x[ix,a:b]
            result=stats(sub)
            for j,method in enumerate(name):
                rec=details[method][title]
                assert result[j].tolist()==rec['totals'] and grades[ix,a:b,j].sum((0,1)).tolist()==rec['grade']
                assert abs(rec['own']-100*result[j,-1]/(len(sub)*(b-a)))<1e-8
            if not title.startswith('최근'):continue
            om=[]
            for t in range(b-a):
                local=sub.copy();local[:,t]=0
                v=stats(local);om.append(v[4:8,None,:]-v[None,:4,:])
            delta=np.array(om)
            for i,method in enumerate(lock['labels']):
                for j,ref in enumerate(refs):
                    z=details[method][title]['against'][ref]
                    assert z['low']==delta[:,i,j].min(0).tolist()
                    assert z['both']==(delta[:,i,j,:2]>0).all(1).sum()
                    tests+=b-a
    archive=dict(when=time.time(),source=sha('audit.py'),raw=sha(o.cov/'draws.tsv'),games=g.size,checks=tests,proof=sha(out/'고정게임.npz'),names=name)
    save(out/'독립검산.json',archive)
    print('verified',g.size,tests,stamp(),flush=True)
if __name__=='__main__':validate()
