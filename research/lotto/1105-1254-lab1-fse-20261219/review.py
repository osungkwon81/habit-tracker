from search import *
out=Path('결과')
def cross(j):
    records=[]
    for i in range(1,j+1):
        d,r=chosen(i)
        for k in ([0,*range(1,j+1)] if i==j else [j]):
            if k==0 or k==i:
                n=0 if k==0 else 1
                totals=r['raw'][n];worst=r['worst'][n];base=r['references'][n];digest=r['digest'][n]
            else:
                b=panel(k)
                g,h=repeat(i,b)
                v=eng.aggregate(h)
                c=eng.aggregate(b.r[:,:,:4])
                _,m=eng.margins(v[:,None,:],c)
                totals=v.sum(0);worst=m[0];base=c.sum(0);digest=eng.fingerprint(g)
            records.append(dict(stage=i,label=r['id'],k=k,raw=totals,low=worst,refs=base,digest=digest))
    assert len(records)==2*j
    save(ws.path(j)/'교차.json',dict(stamp=stamp(),source=sha('review.py'),data=records))
    print('cross',j,len(records),stamp(),flush=True)
def freeze():
    traces={};data=[];count=0;names=[];distinct=[]
    for j in range(1,5):
        d,r=chosen(j)
        count+=r['count'];names.append(r['id']);distinct.append(r['unique'])
        p=ws.path(j)
        rec=read(p/'교차.json')
        assert rec['source']==sha('review.py')
        data+=rec['data']
        for f in ['교차.json','선발.json','조건.json','기본.json','재생성.json','비교.csv']:
            traces[str(p/f)]=sha(p/f)
    data.sort(key=lambda x:(x['stage'],x['k']))
    assert [(v['stage'],v['k']) for v in data]==[(i,k) for i in range(1,5) for k in trials]
    w=np.stack([np.min(row['low'],0) for row in data]).reshape(4,5,4)
    vals=np.min(w,axis=1)/71
    cat,score=eng.quality(vals);seq=eng.order(vals)
    top=int(seq[0])
    write(out/'선발교차.csv',['후보','원본',*metric,*['최저차이'+v for v in metric]],[[r['label'],r['k'],*r['raw'],*np.min(r['low'],0)] for r in data])
    write(out/'선발순서.csv',['후보','등급','점수',*['최저차이'+v for v in metric]],[[names[i],cat[i],score[i],*w[i].min(0)] for i in seq])
    save('고정.json',dict(stamp=stamp(),when=time.time(),designs=count,unique=distinct,winner=names[top],index=top,labels=names,scores=score,grade=cat,rows=data,proof=traces))
    print('final choice',names[top],count,stamp(),flush=True)
def inspect(j,note):
    p=ws.path(j)
    d,r=chosen(j)
    assert (p/'교차.json').is_file()
    hashes={f:sha(p/f) for f in ['원본등록.json','원본완료.json','교차.json','조건.json','비교.csv','선발.json','기본.json','재생성.json']}
    save(p/'판단.json',dict(when=time.time(),stamp=stamp(),scheduled=start+1800*j,choice=r['id'],decision=note,hashes=hashes))
    print('recorded',j,stamp())
if __name__=='__main__':
    if sys.argv[1]=='record':inspect(int(sys.argv[2]),sys.argv[3])
    elif sys.argv[1]=='lock':freeze()
    else:cross(int(sys.argv[1]))
