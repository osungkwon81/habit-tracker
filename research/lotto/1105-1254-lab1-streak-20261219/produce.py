from seqbase import *
def folder(tag):return Path('work')/tag
def produce(tag,width,workers,which=seeds):
 path=folder(tag)
 path.mkdir()
 deps=['engine.hpp','produce.py',tag+'.cpp',tag,'등록.json','고정.json',td/'mix.hpp',prev/'evolve.hpp',prev/'study.hpp',prev/'tally',cov/'draws.tsv']
 save(path/'start.json',dict(time=time.time(),tag=tag,width=width,workers=workers,sequence=which,inputs={str(k):sha(k) for k in deps}))
 def task(k):
    start1=time.time()
    raw=subprocess.check_output([str(root/tag),str(k),str(root/path)],cwd=prev)
    assert len(raw)==150*12000*8
    fn=path/f'{k}.bin';res=np.fromfile(fn,dataTypeFor(width));assert len(res)==150
    assert (res['basis']['qty']==12000).all() and res['options']['v'].min()>0
    grades=subprocess.check_output([str(prev/'tally')],input=raw,cwd=prev)
    assert len(grades)==3000
    with fn.with_suffix('.raw').open('xb') as fp:fp.write(grades)
    result=dict(input=sha(f'state/{k}.ref'),source=hashlib.sha256(raw).hexdigest(),exact=sha(fn),tally=sha(fn.with_suffix('.raw')),elapsed=time.time()-start1)
    save(path/f'{k}.json',result)
    if k%5==1 or k in (2102,3010):print(tag,k,round(result['elapsed'],2),round(res['basis']['keep'].mean(),1),int(time.time()),flush=True)
    return str(k),result
 with ThreadPoolExecutor(max_workers=workers) as pool:files=dict(pool.map(task,which))
 save(path/'done.json',dict(time=time.time(),files=files,tag=tag,width=width))
def dataTypeFor(width):return pre.dataType(width)
def fetch(tag,which=seeds):
 path=folder(tag);meta=read(path/'done.json')
 data=[];raw=[]
 for k in which:
    rec=meta['files'][str(k)];f=path/f'{k}.bin'
    assert sha(f)==rec['exact'] and sha(f.with_suffix('.raw'))==rec['tally']
    data.append(np.fromfile(f,dataTypeFor(meta['width'])))
    raw.append(np.fromfile(f.with_suffix('.raw'),'i4').reshape(150,5))
 return np.stack(data),np.stack(raw)
if __name__=='__main__':produce(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
