from summary import *
def main(work):
    dtype=np.dtype([('r','<i4'),('p','<i4'),('seed','<u8'),('m','<u8',(12000,)),('a','<u2',(160,)),('b','<u2',(48,)),('final','<u2',(10,)),('origin','<u2',(6000,))])
    assert dtype.itemsize==108452
    picks=list(dict.fromkeys(read('locked.json')['ids']+[1,42,5,18]))
    assert labels[5]=='R5-5T' and labels[18]=='R5-456A'
    names=['현행']+[labels[i] for i in picks]
    data=[];files={};raw=[]
    for p in range(601,607):
        paths=[work/f'raw-{p}-{a}-{min(1253,a+49)}.dat' for a in range(1001,1254,50)]
        if not all(x.exists() for x in paths):break
        files.update({x.name:sha(x) for x in paths})
        v=np.concatenate([np.fromfile(x,dtype=dtype) for x in paths])
        assert np.array_equal(v['r'],np.arange(1001,1254)) and (v['p']==p).all()
        assert all(int(k['seed'])==((0x4449524543543235+p*0x1D2BA63)^(int(k['r'])*1000003)) for k in v)
        match=np.bitwise_count(v['m']&balls[1000:,:6].sum(-1)[:,None])
        bonus=(v['m']&balls[1000:,6,None])!=0
        grades=np.maximum(match,2)-2;grades[match==6]=5;grades[(match==5)&bonus]=4
        raw.append(np.stack([(grades==t).sum(-1) for t in range(1,6)],-1))
        choice=grades[np.arange(253)[:,None],v['final']]
        outcomes=np.stack([(choice==t).sum(-1,dtype='u1') for t in range(1,6)],-1)
        data.append(np.concatenate([outcomes[:,None],load(p)['grades'][:,picks]],axis=1))
    assert len(data)>0
    y=np.stack(data);n=len(data)*253
    with Path('app-control.npz').open('xb') as f:np.savez_compressed(f,names=names,grades=y,raw=raw)
    rates=(y.sum(-1)>0).mean(0);delta=ci((rates-rates[:,:1])*100)
    tabledata=[['방식','시드 수','당첨 묶음','전체 묶음 수','적중률%','4등 이상 게임','5등','4등','3등','2등','1등','현행 대비 차이%p','95%하한','95%상한']]
    out={}
    for i,k in enumerate(names):
        g=y[:,:,i];hits=(g.sum(-1)>0).sum();s=g.sum((0,1),dtype=int);pct=hits*100/n
        out[k]=dict(n=n,hits=hits,pct=pct,upper=s[1:].sum(),grades=s,ci=delta[i])
        tabledata.append([k,len(data),hits,n,pct,s[1:].sum(),*s,*delta[i]])
        print(k,round(pct,2),s)
    table('현행추가비교',tabledata)
    save('app-control.json',dict(panels=len(data),data=out,files=files))
if __name__=='__main__':main(Path(sys.argv[1]))
