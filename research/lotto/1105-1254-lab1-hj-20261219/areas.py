from scoring import *
def cover(games,workers=3):
    n,t,size=games.shape[:3]
    qty=size-2
    dt=np.dtype([('qty','i4'),('choices','u8',(size,10))])
    def job(idx):
        data=np.empty(t,dt);data['qty']=qty;data['choices']=games[idx]
        outbuf=subprocess.check_output([str(here/'area')],input=data.tobytes())
        x=np.frombuffer(outbuf,'i4').reshape(t,6+5*qty)
        if idx%20==0:print('covered',idx,stamp(),flush=True)
        return x
    with ThreadPoolExecutor(max_workers=workers) as ex:z=np.stack(list(ex.map(job,range(n))))
    return z[:,:,:6],z[:,:,6:].reshape(n,t,qty,5)
def store(tag,data,names):
    base,g=cover(data)
    for col,name in enumerate(names):
        if name not in ['기존','미선택균등','독립균등']:assert (g[:,:,col,1]==113500).all()
    with open(f'cache/area{tag}.npz','xb') as fp:np.savez_compressed(fp,base=base,g=g)
    save(f'cache/area{tag}.json',dict(names=names,when=time.time(),dims=g.shape,selection=eng.fingerprint(data),source=sha('areas.py'),checker=sha('area'),file=sha(f'cache/area{tag}.npz')))
    print(tag,names,stamp(),flush=True)
def initial(start,stop):
    b=panel(0)
    names=[];a=[b.base[:,:,1],b.base[:,:,2]]
    if start==1:a.append(b.base[:,:,0]);names.append(controls[0])
    for j in range(start,stop+1):
        d,r=chosen(j)
        g,h=replay(j,b)
        assert eng.fingerprint(g)==r['proof'][0]['deck']
        a.append(g);names.append(r['name'])
    store(start,np.stack(a,2),names)
def later():
    lock=locked()
    with np.load(out/'기본게임.npz') as fp:deck=fp['deck'][:71,100:,:13]
    store(99,deck[:,:,[1,2,0,*range(3,13)]],[controls[0]]+lock['labels'])
def combine():
    l=locked()
    codes=[1,5,8,99]
    pieces={};first=None
    for j in codes:
        z=read(f'cache/area{j}.json')
        assert z['source']==sha('areas.py') and z['checker']==sha('area') and z['file']==sha(f'cache/area{j}.npz')
        with np.load(f'cache/area{j}.npz') as f:
            if j==99:
                data=np.concatenate([first,f['base']],axis=1)
            elif first is None:first=f['base']
            else:assert np.array_equal(first,f['base'])
            for i,x in enumerate(z['names']):
                if j==99:pieces[x]=np.concatenate([pieces[x],f['g'][:,:,i]],axis=1)
                else:pieces[x]=f['g'][:,:,i]
    for i,name in enumerate(controls[1:]):
        pieces[name]=np.concatenate([data[:,:,2*i:2*i+2],np.zeros((71,150,3))],axis=2)
    previous={row[0]:row[-2] for row in read(prior/'결과/구조.json')['raw']}
    rows=[]
    for p,a,t in periods[:4]:
        xx=data[:,a:t].mean((0,1))
        for name in controls+l['labels']:
            val=pieces[name][:,a:t].mean((0,1))
            row=[p,name,*[x*100/ws.N for x in val],100*val[2]/(ws.N-xx[4]),100*(xx[4]+val[2])/ws.N]
            rows.append(row)
            if name in previous and p=='최근150':assert abs(previous[name]-row[2])<1e-7
    write(out/'당첨범위.csv','기간 방식 자체5등이상 자체4등이상 단독5등이상 단독4등이상 HJ상위실패시추가 단독조건부 HJ합산',rows)
    save(out/'당첨범위.json',dict(when=time.time(),rows=rows,source=sha('areas.py'),sets=71*150*13))
if __name__=='__main__':
    if sys.argv[1]=='late':later();combine()
    else:initial(int(sys.argv[1]),int(sys.argv[2]))
