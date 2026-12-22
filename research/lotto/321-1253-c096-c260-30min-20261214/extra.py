from evaluate import *
XOUT=np.dtype([('extra',OUT,5),('count','<i4'),('caps','<i4')])
def compile_tools():
    h=(HERE/'combine.cpp').read_text().split('int main(int argc')[0]
    (WORK/'blend.hpp').write_text(h)
    subprocess.run(['clang++','-std=c++17','-O3','-I',WORK,'-I',HERE,HERE/'exchange.cpp','-o',WORK/'exchange'],check=True)
    subprocess.run(['clang++','-std=c++17','-O3',HERE.parent/'1001-1253-current-ten-20261207/coverage.cpp','-o',WORK/'cover'],check=True)
def task(tag,a,b):
    path=WORK/f'x-{tag}-{a}-{b}'
    assert not path.exists()
    subprocess.run([WORK/'exchange',WORK/f'{tag}.dat',WORK/f'{tag}.selected',path,str(a),str(b)],check=True)
    assert path.stat().st_size==(b-a)*XOUT.itemsize
    return np.fromfile(path,dtype=XOUT)
def wait_for(tag):
    start=time.time()
    while not (HERE/f'{tag}-blend.npz').exists():
        if time.time()-start>650:raise TimeoutError(tag)
        time.sleep(5)
def run(tag):
    wait_for(tag)
    start=time.time()
    p,c=prior(tag)
    d=np.load(HERE/f'{tag}-blend.npz')
    cut=np.empty(len(d['rounds']),dtype=OUT)
    cut['cover']=d['cover'][:,128]
    cut['picks']=d['picks'][:,128]
    cut['sim']=d['sim'][:,128]
    with (WORK/f'{tag}.selected').open('xb') as f:cut.tofile(f)
    n=len(cut)
    with ThreadPoolExecutor(max_workers=2) as ex:
        data=np.concatenate(list(ex.map(lambda a:task(tag,a,min(a+128,n)),range(0,n,128))))
    ix=data['extra']['picks'];covered=data['extra']['cover']
    assert (ix<260).all() and np.all(np.diff(np.sort(ix,axis=2),axis=2)>0)
    assert (covered[:,:4]>=cut['cover'][:,None]).all() and (covered[:,4]>=d['cover'][:,0]).all()
    assert (np.diff(covered[:,:3],axis=1)>=0).all()
    grades=c['poolGrade'][np.arange(n)[:,None,None],ix]
    with (HERE/f'{tag}-extra.npz').open('xb') as f:
        np.savez_compressed(f,picks=ix,cover=covered,grades=grades,sim=data['extra']['sim'],count=data['count'],caps=data['caps'])
    print(tag,'extra',round(time.time()-start,2),'s, increased',int((covered[:,2]>cut['cover']).sum()),'of',n,'mean',round(covered[:,2].mean()/81450.6,5),'avg options',round(data['count'].mean(),2),flush=True)
if __name__=='__main__':
    for arg in sys.argv[2:]:
        if arg=='compile':compile_tools()
        elif arg=='old':
            for tag in OLD:run(tag)
        else:run(arg)
