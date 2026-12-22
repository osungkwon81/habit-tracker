from results import *
diff=here.parent/'1105-1254-lab1-l7273-20261218/differences'
def paired(plan,i):
    keys=primarySet(plan)
    s,z=cards(keys,i)
    use=list(dict.fromkeys([3,0,1,2,keys.index(plan['chosen']['main']),keys.index(plan['chosen']['safe']),keys.index(plan['chosen']['rising']),keys.index(plan['chosen']['high'])]))
    if len(use)<6:use=list(range(6));use[0],use[3]=use[3],use[0]
    k=[keys[x] for x in use];n=len(s)
    block=np.empty((n,150),np.dtype([('anchor','u8',20),('games',typ,len(k))]))
    block['anchor']=s['anchor'];block['games']=z[:,:,use]
    def compute(j):
        start=time.time()
        raw=subprocess.check_output([str(diff)],input=np.int32(len(k)).tobytes()+block[j].tobytes())
        x=np.frombuffer(raw,dtype='i4').reshape(150,len(k),4)
        v=block[j]['games']['v']
        assert np.array_equal(x[:,:,::2]-x[:,:,1::2],v-v[:,:1])
        if j%10==0:print(i,j,round(time.time()-start,2),time.time(),flush=True)
        return x
    with ThreadPoolExecutor(max_workers=2) as w:rates=np.stack(list(w.map(compute,range(n))))
    pre=['','추가'][i]
    dest=out/(pre+'교체이득.bin')
    with dest.open('xb') as f:rates.tofile(f)
    rows=[]
    for j,tag in enumerate(k):
        for count in [50,100,150]:
            x=rates[:,-count:,j].mean((0,1))*100/N
            rows.append([tag,count,*x,x[0]-x[1],x[2]-x[3],(x[0]-x[1])*count/100,(x[2]-x[3])*count/100])
    table(pre+'교체이득',['방식 회차수 자체신규% 자체소실% 합산신규% 합산소실% 자체차%p 합산차%p 자체기대차이 합산기대차이'.split()]+rows)
    save(out/(pre+'교체기록.json'),dict(keys=k,reference=k[0],source=sha(str(diff)+'.cpp'),program=sha(diff),path=str(dest),sha=sha(dest)))
if __name__=='__main__':
    plan=wait_chosen()
    for i in [0,1]:paired(plan,i)
