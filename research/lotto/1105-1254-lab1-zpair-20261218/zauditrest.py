from zpick import *
import io
def check(p,i):
    a=p['goals'];keys=base+list(dict.fromkeys(a[w] for w in ('main','maxgain','pure')))
    s,x=games(i,p,keys);n=len(s)
    seq=groups[i]
    assert i==0 and n==71
    n-=32
    seq=seq[32:]
    s=s[32:]
    x=x[32:]
    print("audit",n,keys,time.time(),flush=True)
    def task(j):
        dst=io.StringIO();expected=[];seed=seq[j]
        for t in range(150):
            hands={}
            for k in range(3,len(keys)):
                g=tuple(sorted(x['g'][j,t,k].tolist()));z=x['v'][j,t,k].tolist()
                assert len(set(g+tuple(s['anchor'][j,t].tolist())))==30
                assert hands.setdefault(g,z)==z
            d=int(s['fixed'][j,t])
            print(seed,t+1105,d,len(hands),*s['anchor'][j,t],file=dst)
            for q,(hand,v) in enumerate(hands.items()):
                print(*v,*hand,file=dst)
                expected.append([seed,1105+t,q,d,*v])
        buf=subprocess.check_output([str(orig/'audit')],input=dst.getvalue(),text=True)
        assert [list(map(int,z.split(','))) for z in buf.splitlines()]==expected
        if j%10==0:print(seed,len(expected),int(time.time()),flush=True)
        return dict(seed=seed,distinct=len(expected),hash=hashlib.sha256(buf.encode()).hexdigest())
    with ThreadPoolExecutor(max_workers=3) as w:rows=list(w.map(task,range(n)))
    save(out/f'잔여검산{i}.json',dict(when=time.time(),keys=keys[3:],count=(len(keys)-3)*n*150,source=sha(orig/'audit.cpp'),program=sha(orig/'audit'),proof=rows))
if __name__=='__main__':
    p=plan()
    check(p,0)
