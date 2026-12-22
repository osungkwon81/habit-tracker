from hz_pick import *
engine=td.parent/'1105-1254-lab1-l7273-20261218/differences'
def changes(i,p):
    chosen=[p['goals'][q] for q in ('main','maxgain','near')]
    s,x=games(i,p,base+chosen)
    order=[2,0,1,3,4,5]
    b=np.empty((len(s),150),dtype=[('a','u8',20),('g',typ,6)])
    b['a']=s['anchor'];b['g']=x[:,:,order]
    def one(j):
        buf=np.int32(6).tobytes()+b[j].tobytes()
        v=np.frombuffer(subprocess.check_output([str(engine)],input=buf),'i4').reshape(150,6,4)
        assert np.array_equal(v[:,:,::2]-v[:,:,1::2],b['g'][j]['v']-b['g'][j]['v'][:,:1])
        if j%20==0:print(i,j,int(time.time()),flush=True)
        return v
    with ThreadPoolExecutor(max_workers=3) as w:z=np.stack(list(w.map(one,range(len(s)))))
    q=[]
    for j in range(1,6):
        for span in [50,100,150]:
            for col,label in [(0,'자체'),(2,'합산')]:
                gain,loss=z[:,-span:,j,col:col+2].mean((0,1))*100/N
                q.append([base[2],(base+chosen)[order[j]],span,label,gain,loss,gain-loss,span*(gain-loss)/100])
    table(['','추가'][i]+'교체효과',['기준 후보 기간 구분 새당첨% 당첨소실% 차이%p 기대회차변화'.split()]+q)
if __name__=='__main__':
    p=plan()
    for i in range(2):changes(i,p)
