from scoring import *
proof=['보완대조계획.md','samepool.cpp','samepool','repeat.py','고정.json']
def one_pool(k):
    lock=locked();i=lock['index']+3
    b=panel(k,True)
    if not k:
        with np.load(out/'기본게임.npz') as f:g=f['deck'][:71,:,i]
    else:g=replay(i-2,b)[0][:71]
    with np.load(f'cache/out{k}.npz') as f:
        new=f['new'][:71,:,i-3]
        miss=(f['h'][:71,:,1:3]==0).all(2)
        assert np.array_equal(f['rank'][:71,:,i],src.levels(g,b.win))
    def work(j):
        y=np.empty(150,dtype=[('noise','u8'),('no','u8',(2,10)),('held','u8',10),('pool','u8',12000)])
        y['noise']=b.noise[j];y['no']=b.base[j,:,1:3]
        y['held']=np.where(new[j],0,g[j]);y['pool']=recover(k,seeds[j])
        packet=subprocess.check_output([str(here/'samepool')],input=y.tobytes())
        cards=np.frombuffer(packet,'u8').reshape(150,64,10)
        confirm(cards)
        x=rank(cards[None],b.win)[0]
        if j==0:
            for t in range(150):
                parent=set(y['no'][t].ravel().tolist())
                hold=set(g[j,t][~new[j,t]].tolist())
                for v,line in enumerate(cards[t].tolist()):assert set(line)&parent==(set() if v%2 else hold)
        return x.reshape(150,32,2,10),eng.fingerprint(cards)
    with ThreadPoolExecutor(max_workers=3) as pool:z=list(pool.map(work,range(71)))
    ranks=np.stack([a for a,h in z]);top=ranks.max(-1)
    rows=[]
    for p,a,t in periods[:3]:
        y=top[:,a:t];mask=miss[:,a:t,None,None]
        sums=eng.cells(y).sum((0,1),dtype='i4')
        grades0=[(ranks[:,a:t]==m).sum((0,1,4)) for m in range(1,6)]
        solo=((y>0)&mask).sum((0,1));upper=((y>1)&mask).sum((0,1))
        for rep in range(32):
            for tag,label in enumerate(['기존자리유지','전부신규']):
                r=sums[rep,tag]
                rows.append([k,p,label,rep+1,100*r[-1]/(71*(t-a)),*r,*[w[rep,tag] for w in grades0],mask.sum(),solo[rep,tag],upper[rep,tag]])
    save(f'cache/more{k}.json',dict(stamp=stamp(),proof={f:sha(f) for f in proof},fingerprints=[d for x,d in z],rows=rows))
    print('done',k,stamp(),flush=True)
def finish():
    full=[];means=[]
    for k in trials+reserved:
        v=read(f'cache/more{k}.json')
        for f,h in v['proof'].items():assert sha(f)==h
        full+=v['rows']
    for head,seq in [('기본',[0]),('신규10',trials[1:]),('이전4',reserved)]:
        for p,a,t in periods[:3]:
            for label in ['기존자리유지','전부신규']:
                v=np.array([r[4:] for r in full if r[0] in seq and r[1:3]==[p,label]])
                assert len(v)==len(seq)*32
                w=v.mean(0)
                means.append([head,p,label,*w,w[-2]*100/w[-3]])
    cols=['당첨률',*metric,*grades,'동시낙첨','보완','보완상위']
    write(out/'32회반복.csv',['원본','기간','방식','반복',*cols],full)
    write(out/'32회평균.csv',['원본','기간','방식',*cols,'회복률'],means)
    save(out/'가상대조.json',dict(stamp=stamp(),rows=means,full=sha(out/'32회반복.csv'),plan=sha('보완대조계획.md')))
if __name__=='__main__':
    for token in sys.argv[1:]:
        if token=='finish':finish()
        else:one_pool(int(token))
