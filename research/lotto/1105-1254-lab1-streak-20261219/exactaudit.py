from observed import *
import io
def check():
 meta,m,ix=loadmenu();s,ref=allrefs()
 truth=rowdata()
 def task(index):
    text=io.StringIO();expected=[];seed=seeds[index]
    for j in range(150):
        hands={}
        anchor=tuple(map(int,s['anchor'][index,j]))
        for pair in m[index,j]:
            for game in pair:
                g=tuple(sorted(map(int,game['g'])));v=tuple(map(int,game['v']))
                assert len(set(g+anchor))==30
                assert hands.setdefault(g,v)==v
        fixed=int(s['fixed'][index,j])
        print(seed,1105+j,fixed,len(hands),*anchor,file=text)
        for pos,(g,(a,b)) in enumerate(hands.items()):
            print(a,b,*g,file=text);expected.append([seed,1105+j,pos,fixed,a,b])
    buf=subprocess.check_output([str(orig/'audit')],input=text.getvalue(),text=True)
    assert [list(map(int,row.split(','))) for row in buf.splitlines()]==expected
    upper=np.frombuffer(subprocess.check_output(['./upper'],input=np.ascontiguousarray(m[index]['g']).tobytes()),'i4').reshape(*m[index].shape,2)
    assert np.all(upper[:,8:]==[113500,2350])
    assert np.all(upper[:,1:5]==[113500,2350])
    if seed%5==1 or seed==3010:print(seed,len(expected),int(time.time()),flush=True)
    save(f'audit/{seed}.json',dict(when=time.time(),seed=seed,count=len(expected),fingerprint=hashlib.sha256(buf.encode()).hexdigest()))
    return upper
 with ThreadPoolExecutor(max_workers=5) as pool:q=np.stack(list(pool.map(task,range(ns))))
 with open('rounds/upper.npy','xb') as fp:np.save(fp,q[:,:,:,0])
 assert np.array_equal(q[:,:,:7,0],np.load('state/upper.npy'))
 rec=[read(f'audit/{seed}.json') for seed in seeds]
 save(out/'검산.json',dict(when=time.time(),distinct=sum(h['count'] for h in rec),total=ns*150*len(meta['keys'])*2,rows=rec,source=sha(orig/'audit.cpp'),audit=sha(orig/'audit'),upper=sha('rounds/upper.npy')))
if __name__=='__main__':check()
