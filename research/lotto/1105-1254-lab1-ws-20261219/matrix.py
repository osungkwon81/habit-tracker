from decide import *
def selected(stage):
    where=path(stage)
    ds=read(where/'설정.json')
    q=read(where/'점검.json')
    for p,h in q['proof'].items():assert sha(where/p)==h
    for p,h in ds['source'].items():assert sha(p)==h
    assert q['label']==ds['rules'][q['best']][0]
    return ds,q
def held(stage,b):
    ds,q=selected(stage)
    card,h=replay(b,getphase(stage),ds,[q['best']])
    return card[:,:,0],h[:,:,0]
def compare(a,b):
    cards,h=held(a,b)
    raw=aggregate(h)
    fixed=aggregate(b.ref[:,:,:3])
    delta,loo=margins(raw[:,None],fixed)
    return dict(stage=a,name=selected(a)[1]['label'],generation=b.regime,n=b.n,totals=raw.sum(0),base=fixed.sum(0),delta=delta[0],min=loo[0],digest=fingerprint(h),winner=fingerprint(cards))
def stagefile(stage):return path(stage)/'교차.json'
def cross(stage):
    add=[]
    for k in range(1,stage+1):
        b=Bank(k)
        for v in (range(1,stage+1) if k==stage else [stage]):
            if v==k:
                chk=read(path(k)/'재생성검산.json')
                x=read(path(k)/'점검.json');s=x['second']
                ent=dict(stage=k,name=x['label'],generation=k,n=s['n'],totals=s['winner'],base=s['reference'],delta=s['diff'],min=s['robust'],winner=chk['replay'])
            else:ent=compare(v,b)
            add.append(ent)
            print(k,v,ent['totals'],stamp(),flush=True)
        del b
    assert len(add)==2*stage-1
    save(stagefile(stage),dict(when=time.time(),engine=sha('matrix.py'),records=add))
def lock():
    record=[];H={}
    for i in range(1,7):
        d,c=selected(i)
        x=c['first']
        record.append(dict(stage=i,name=c['label'],generation=0,n=x['n'],totals=x['winner'],base=x['reference'],delta=x['diff'],min=x['robust'],winner=read(path(i)/'기본검산.json')['replay']))
        r=read(stagefile(i));assert sha('matrix.py')==r['engine']
        record.extend(r['records'])
        for j in ['점검.json','기본검산.json','재생성검산.json','교차.json']:H[str(path(i)/j)]=sha(path(i)/j)
    record.sort(key=lambda x:(x['stage'],x['generation']))
    assert [(x['stage'],x['generation']) for x in record]==[(i,j) for i in range(1,7) for j in range(7)]
    a=np.array([np.array(row['min']).min(0)/row['n'] for row in record]).reshape(6,7,4)
    w=a.min(1)
    cat,values=quality(w);seq=order(w)
    labels=[selected(i)[1]['label'] for i in range(1,7)]
    write('결과/교차비교.csv',['후보','원본','시드수',*metric,*['최저'+q for q in metric]],[[x['name'],x['generation'],x['n'],*x['totals'],*m] for x,m in zip(record,a.reshape(-1,4))])
    write('결과/후보고정.csv',['이름','단계','등급','점수',*['최저'+s for s in metric]],[[labels[j],j+1,cat[j],values[j],*w[j]] for j in seq])
    k=int(seq[0]);frozen=dict(when=time.time(),stamp=stamp(),stage=k+1,name=labels[k],labels=labels,order=seq,level=cat,score=values,min=w,rows=record,designs=sum(selected(i)[1]['k'] for i in range(1,7)),ref=H,criterion=sha('selection.md'))
    save('고정.json',frozen)
    print('locked',labels[k],w[k],stamp(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='lock':lock()
    else:cross(int(sys.argv[1]))
