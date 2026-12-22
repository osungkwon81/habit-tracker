from results import *
def process(plan,i):
    s,r=source(i);truth=old.truth()
    n=len(s)
    fixed=(np.bitwise_count(s['anchor']&truth[None,:,0,None])>=3).any(-1)
    view='추가' if i else ''
    repo={}
    rows=[];db={}
    for tag in plan['tags']:
        sel,m=grids(tag,i);a=load(tag,i)['options']
        values=a['v']
        wins=(np.bitwise_count(a['g']&truth[None,:,0,None,None])>=3).any(-1)
        # Canonical order within a ticket set, then two independent halves of a SHA-256 digest identify identical choices.
        canon=np.sort(a['g'],axis=-1)
        ordered=list(m['rows'])
        same={}
        for j,k in enumerate(ordered):
            doc=m['rows'][k];d=doc['digest']
            if d in same:
                val=same[d]
            else:
                pick=sel[:,:,j]
                coord=np.arange(n)[:,None],np.arange(150)[None,:],pick
                digest=hashlib.sha256(canon[coord].tobytes()).hexdigest()
                main=repo.setdefault(digest,k)
                true=wins[coord]
                joint=true|fixed
                actual=[]
                for w in (50,100,150):
                    f=true[:,-w:];j0=joint[:,-w:]
                    actual+=[f.mean()*100,(j0&~fixed[:,-w:]).sum()/n,j0.mean()*100]
                assert np.allclose(values[coord].mean((0,1))*100/N,doc['mean'],rtol=0,atol=1e-9)
                val=[main,*doc['mean'],*doc['delta'],min(doc['delta']),doc['trend'],doc['minSlope'],doc['up'],doc['up']*100/(n*149),doc['x1'],doc['x1strict'],doc['x1seeds'],*np.array(doc['periods']).T.ravel(),*actual]
                same[d]=val
            rows.append([k,*val])
        print(tag,i,len(rows),len(repo),int(time.time()),flush=True)
    assert len(rows)==plan['counts']['all']
    label='방식 동일선발기준 자체% 합산% 자체차%p 합산차%p 작은개선폭%p 연속상승 최소상승폭%p 직전동반상승 직전동반상승% X01이상 X01초과 둘다상승시드 초기자체% 중기자체% 최근자체% 초기합산% 중기합산% 최근합산% 50자체% 50단독평균 50합산% 100자체% 100단독평균 100합산% 150자체% 150단독평균 150합산%'.split()
    assert all(len(row)==len(label) for row in rows)
    table(view+'전체설정',[label]+rows)
    save(out/(view+'전체건수.json'),dict(count=len(rows),unique=len(repo),monotone=sum(1 for row in rows if row[7]),signature=sha(out/(view+'전체설정.csv'))))
if __name__=='__main__':
    p=wait_chosen()
    for i in range(2):process(p,i)
