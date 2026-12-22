from rank_pool import *
diffprogram=Path('../1105-1254-lab1-l7273-20261218/differences')
def analyze(part,p):
    pre='' if part=='main' else '추가'
    q=p['selected']
    keys=list(dict.fromkeys(['W-F7-S10','W-F7-A01','E-P7-21','기존',q['main'],q['own_guarded'],q['high'],q['up'],q['single']]))
    assert len(keys)>=6
    src,items,lut,_=combined(part)
    # The four archived references occupy the first four entries, in a different order.
    h=selected_h(part,lut,keys)
    n=len(src)
    data=np.empty((n,150),np.dtype([('fixed','<u8',20),('items',typ,len(keys))]))
    data['fixed']=src['anchor']
    data['items']=items[np.arange(n)[:,None,None],np.arange(150)[None,:,None],h]
    del items
    def one(i):
        begin=time.time();input0=np.int32(len(keys)).tobytes()+data[i].tobytes()
        out=subprocess.check_output([str(diffprogram)],input=input0)
        counts=np.frombuffer(out,'i4').reshape(150,len(keys),4)
        assert np.array_equal(counts[:,:,::2]-counts[:,:,1::2],data[i]['items']['v']-data[i]['items']['v'][:,:1])
        if i%10==0:print(part,i,round(time.time()-begin,3),time.time(),flush=True)
        return counts
    with ThreadPoolExecutor(max_workers=2) as w:x=np.stack(list(w.map(one,range(n))))
    with (result/(pre+'교체점검.bin')).open('xb') as f:x.tofile(f)
    rows=[]
    for j,k in enumerate(keys):
        for span in (150,100,50):
            y=x[:,-span:,j];powers=y.mean((0,1))*100/N
            z=np.ones((n,1))
            for t in range(span):
                win=y[:,t,2:3]/N;lose=y[:,t,3:4]/N
                nxt=np.zeros((n,z.shape[1]+2))
                nxt[:,2:]+=win*z;nxt[:,:-2]+=lose*z;nxt[:,1:-1]+=(1-win-lose)*z
                z=nxt
            assert np.allclose(z.sum(1),1)
            movement=z.mean(0)*100
            exp=movement@np.arange(-span,span+1)/100
            assert abs(exp-(powers[2]-powers[3])*span/100)<1e-10
            rows.append([k,span,*powers,powers[0]-powers[1],powers[2]-powers[3],movement[span+1:].sum(),movement[span],movement[:span].sum(),exp])
    write(pre+'교체효과',[['방식','기간','자체새적중%','자체소실%','합산새적중%','합산소실%','자체차이%p','합산차이%p','합산승%','합산무%','합산패%','기대적중회차차이']]+rows)
    return keys
if __name__=='__main__':
    while not (result/'선발확정.json').exists():
        if time.time()>1797595935:raise TimeoutError()
        time.sleep(5)
    time.sleep(27)
    plan=frozen()
    a=analyze('main',plan);b=analyze('extra',plan);assert a==b
    save(result/'교체검증.json',dict(keys=a,program=sha(diffprogram),source=sha(str(diffprogram)+'.cpp'),time=time.time()))
