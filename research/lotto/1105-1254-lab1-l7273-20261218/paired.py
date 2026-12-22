from rank import *
from concurrent.futures import ThreadPoolExecutor
import subprocess
pairkeys=['L72','기존','R32','L2','L73','E-P7-02','E-P7-21','E-P7-20','A-P8-14','D-P7-14','E-P7-N03','Z-K5-101','Z-P7-102','E-P7-04']
def run(part):
    tag0='' if part=='main' else '추가'
    keys,h,d,proof=compiled('OABCDE',part)
    s,v,g=stages('E',part);n=len(g)
    ix=(np.arange(n)[:,None,None],np.arange(150)[None,:,None],h[:,:,[keys.index(q) for q in pairkeys]])
    inp=np.empty((n,150),np.dtype([('fixed','<u8',20),('items',typ,len(pairkeys))]))
    inp['fixed']=s['x'];inp['items']['v']=v[ix];inp['items']['g']=g[ix]
    del g,h,v
    f=result/'교체검사'
    def one(i):
        t=time.time()
        values=np.int32(len(pairkeys)).tobytes()+inp[i].tobytes()
        res=subprocess.check_output(['./differences'],input=values)
        x=np.frombuffer(res,'<i4').reshape(150,len(pairkeys),4)
        assert np.array_equal(x[:,:,::2]-x[:,:,1::2],inp[i]['items']['v']-inp[i]['items']['v'][:,0:1])
        with (f/f"{s['seq'][i]}.dat").open('xb') as z:z.write(res)
        print(s['seq'][i],round(time.time()-t,3),int(time.time()),flush=True)
        return x
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes=np.stack(list(pool.map(one,range(n))))
    rows=[];exact={}
    for j,name in enumerate(pairkeys):
        z=outcomes[:,:,j]
        for length in [50,100,150]:
            cut=z[:,-length:,:];p=cut.mean((0,1))*100/N
            rows.append([name,length,*p,p[0]-p[1],p[2]-p[3],(p[0]+p[1]),(p[2]+p[3])])
            if length==150:
                exact[name]=dict(prob=p,total=cut.sum((0,1))/N,changed=(cut.sum(-1)>0).sum())
    write(tag0+'교체시득실',[['비교후보','기간','자체추가%','자체소실%','합산추가%','합산소실%','자체차이%p','합산차이%p','자체엇갈림%','합산엇갈림%']]+rows)
    save(f/(part+'.json'),dict(time=time.time(),keys=pairkeys,summary=exact,source={x:sha(x) for x in ['differences.cpp','differences','paired.py']}))
if __name__=='__main__':
    (result/'교체검사').mkdir()
    for key in ['main','extra']:run(key)
