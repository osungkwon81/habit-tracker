from score import *
alt_dt=np.dtype([('games','<u8',(4,10)),('wins','<i4',(4,2)),('n','<i4'),('empty','<i4')])
rows=[['시드군','방식','기간','자체 확률%','합산 확률%','자체 관측%','단독 평균','합산 관측%','동시 상승','동시 하락','선택지 부족 대체 수']]
for seq,key in zip(groups,['주 실험','추가 확인']):
    while any(not Path(f'runs/{p}.alt').is_file() or Path(f'runs/{p}.alt').stat().st_size!=150*alt_dt.itemsize for p in seq) and time.time()<1797515445:time.sleep(1)
    vals=np.stack([np.fromfile(f'runs/{p}.alt',alt_dt) for p in seq])
    x,v,g=inputs(seq)
    y=vals['games'];z=vals['wins']
    assert (np.bitwise_count(y)==6).all() and (np.diff(np.sort(y,axis=-1),axis=3)>0).all()
    assert (np.bitwise_count(y[:,:,:,:,None]&x[:,:,None,None,:])<=2).all()
    assert ((y==g[:,:,4,None,:]).sum(-1)>=9).all()
    val=np.concatenate([v[:,:,[2,3,4,5]],z],axis=2);t=np.concatenate([g[:,:,[2,3,4,5]],y],axis=2)
    a=val[:,:,:,0];b=val[:,:,:,1]
    priority=b*10000000+a
    top=3+priority[:,:,3:].argmax(2)
    shield=np.where((val>=val[:,:,:1]).all(-1)&(np.isin(np.arange(8),[0,3,4,5,6,7])),priority,-1).argmax(2)
    idx=np.stack([top,shield],axis=2)
    coord=(np.arange(len(seq))[:,None,None],np.arange(150)[None,:,None],idx)
    pp=np.concatenate([val,val[coord]],axis=2)
    tickets=np.concatenate([t,t[coord]],axis=2)
    hit=grade(tickets).sum(-1)>0;miss=grade(x.reshape(len(x),150,2,10)).sum((2,3))==0
    for i,k in enumerate(['S1','F32','L1','L2','대안1','대안2','대안3','대안4','합산 최대','S1 하한']):
        for label,start,_ in windows[:3]:
            m=pp[:,start:,i];w=hit[:,start:,i];lost=miss[:,start:];d=np.diff(m,axis=1)
            rows.append([key,k,label,*m.mean((0,1))*factor,w.mean()*100,(w&lost).sum()/len(seq),(w|~lost).mean()*100,(d>0).all(-1).sum(),(d<0).all(-1).sum(),(vals['n'][:,start:]<=i-4).sum() if 4<=i<8 else 0])
    print(key,int(time.time()),flush=True)
write('L2교체민감도',rows)
