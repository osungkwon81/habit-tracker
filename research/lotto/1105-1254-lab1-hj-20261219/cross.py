from kernel import *
out=Path('결과')
def assess(j):
    records=[]
    for k in range(j+1):
        b=None
        for phase in (range(1,j+1) if k==j else [j]):
            d,r=chosen(phase)
            if k in [0,phase]:
                col=int(k>0)
                raw=r['totals'][col];m=r['low'][col];proof=r['proof'][col]
                digest=proof['deck'];new=proof['new']
            else:
                if b is None:b=panel(k)
                g,h=replay(phase,b)
                fresh=detail(b,g)
                y=eng.aggregate(h)
                _,minima=eng.margins(y[:,None],eng.aggregate(b.ref[:,:,:3]))
                m=minima[0];raw=y.sum(0);digest=eng.fingerprint(g)
                new=fresh.sum(2).mean()
            records.append(dict(k=k,stage=phase,name=r['name'],raw=raw,low=m,deck=digest,new=new))
    assert len(records)==2*j
    save(ws.path(j)/'교차.json',dict(stamp=stamp(),when=time.time(),records=records,script=sha('cross.py')))
    print('cross',j,len(records),stamp(),flush=True)
def record(j,note):
    d,r=chosen(j);p=ws.path(j)
    files=[p/s for s in ['설정.json','기본.json','변경.json','대표.json','순위.csv','교차.json','원본완료.json']]
    save(p/'판단.json',dict(stamp=stamp(),when=time.time(),goal=start+1800*j,main=r['name'],note=note,proof={str(f):sha(f) for f in files}))
    print(j,r['name'],stamp())
def freeze():
    names=[];data=[];designs=0;paths=[];proof={}
    for j in range(1,11):
        p=ws.path(j);d,r=chosen(j);names.append(r['name'])
        designs+=r['count'];paths.append(r['unique'])
        chk=read(p/'교차.json')
        assert chk['script']==sha('cross.py')
        data.extend(chk['records'])
        for key in ['설정.json','대표.json','교차.json','기본.json','변경.json']:
            proof[str(p/key)]=sha(p/key)
    data.sort(key=lambda z:(z['stage'],z['k']))
    assert [(z['stage'],z['k']) for z in data]==[(j,k) for j in range(1,11) for k in trials]
    mins=np.array([np.min(r['low'],0) for r in data]).reshape(10,11,4)
    worst=mins.min(1)/71
    tier,score=eng.quality(worst);seq=eng.order(worst);top=int(seq[0])
    write(out/'선발원본별.csv',['후보','원본','신규평균',*metric,*['최저'+p for p in metric]],[[z['name'],z['k'],z['new'],*z['raw'],*np.min(z['low'],0)] for z in data])
    write(out/'선발순서.csv',['후보','등급','점수',*['최저차'+p for p in metric]],[[names[i],tier[i],score[i],*mins[i].min(0)] for i in seq])
    save('고정.json',dict(stamp=stamp(),when=time.time(),designs=designs,paths=paths,winner=names[top],index=top,labels=names,proof=proof,records=data))
    print('locked',names[top],designs,stamp(),flush=True)
def locked():
    lock=read('고정.json')
    for k,h in lock['proof'].items():assert sha(k)==h
    return lock
if __name__=='__main__':
    if sys.argv[1]=='record':record(int(sys.argv[2]),sys.argv[3])
    elif sys.argv[1]=='freeze':freeze()
    else:assess(int(sys.argv[1]))
