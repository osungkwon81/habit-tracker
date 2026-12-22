from stress_report import *
import io
def check():
    s,_=allrefs()
    meta=read('고정메뉴.json')
    records=[]
    for prefix in alts:
        for seed in jobs:wait(folder(prefix+'united')/f'{seed}.json',-60)
        details,selected=loadgroup(prefix,meta)
        def task(idx):
            seed=jobs[idx];j=seeds.index(seed)
            dst=io.StringIO();expected=[]
            for t in range(150):
                hands={}
                anchor=tuple(map(int,s['anchor'][j,t]))
                fixed=int(s['fixed'][j,t])
                for q in selected[idx,t]:
                    g=tuple(sorted(map(int,q['g'])))
                    p=tuple(map(int,q['v']))
                    assert len(set(anchor+g))==30 and hands.setdefault(g,p)==p
                print(seed,1105+t,fixed,len(hands),*anchor,file=dst)
                for pos,(hand,(a,b)) in enumerate(hands.items()):
                    print(a,b,*hand,file=dst)
                    expected.append([seed,1105+t,pos,fixed,a,b])
            buf=subprocess.check_output([str(orig/'audit')],input=dst.getvalue(),text=True)
            assert [list(map(int,row.split(','))) for row in buf.splitlines()]==expected
            upper=np.frombuffer(subprocess.check_output(['./upper'],input=np.ascontiguousarray(selected[idx,:,1:]['g']).tobytes()),'i4').reshape(150,-1,2)
            assert (upper==[113500,2350]).all()
            print(prefix,seed,len(expected),int(time.time()),flush=True)
            return dict(prefix=prefix,seed=seed,items=len(expected),sha=hashlib.sha256(buf.encode()).hexdigest())
        with ThreadPoolExecutor(max_workers=4) as pool:records.extend(pool.map(task,range(len(jobs))))
    save(out/'난수검산.json',dict(when=time.time(),rows=records,total=len(jobs)*len(alts)*150*len(details),distinct=sum(x['items'] for x in records),keys=list(details)))
if __name__=='__main__':check()
