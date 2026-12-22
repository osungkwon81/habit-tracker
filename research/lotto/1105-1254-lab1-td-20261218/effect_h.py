from effects import *
def evaluate_h(i,p):
    names=[p['goals']['both'],*baseline,p['goals']['main'],p['goals']['trend']]
    s,x=games(i,baseline+[names[0],*names[5:]])
    a=np.empty((len(s),150),np.dtype([('anchor','u8',20),('games',typ,len(names))]))
    a['anchor']=s['anchor'];a['games']=x[:,:,[4,0,1,2,3,5,6]]
    def task(j):
        data=np.int32(len(names)).tobytes()+a[j].tobytes()
        b=np.frombuffer(subprocess.check_output([str(engine)],input=data),'i4').reshape(150,len(names),4)
        assert np.array_equal(b[:,:,::2]-b[:,:,1::2],a[j]['games']['v']-a[j]['games']['v'][:,:1])
        if j%20==0:print(i,j,int(time.time()),flush=True)
        return b
    with ThreadPoolExecutor(max_workers=3) as w:y=np.stack(list(w.map(task,range(len(s)))))
    data=[]
    for j,baseline0 in enumerate(names[1:],1):
        for span in [50,100,150]:
            for k,label in [(0,'자체'),(2,'합산')]:
                loss,gain=y[:,-span:,j,k:k+2].mean((0,1))*100/N
                data.append([baseline0,names[0],label,span,gain,loss,gain-loss,(gain-loss)*span/100])
    table(times(i)+'H교체효과',['기준 후보 구분 회차수 새적중% 적중소실% 순증%p 기대회차차이'.split()]+data)
    return sha(out/(times(i)+'H교체효과.csv'))
if __name__=='__main__':
    p=freezeplan()
    values=[evaluate_h(i,p) for i in range(2)]
    save(out/'H검산.json',dict(time=time.time(),source=sha('effect_h.py'),outputs=values))
