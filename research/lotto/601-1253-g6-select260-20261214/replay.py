import sys,hashlib,json,subprocess,time,csv,os,math
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'601-1253-p6t3-focus-30min-20261214'
sys.path.insert(0,str(PARENT))
from deliver import WORK,OLD,EXT,D,WIN,DRAWS,seed_for,num,BLEND,results,reference,PRIMARY,EXTRA,verified,digest,prepare
from collections import defaultdict
TAGS=['learn',*PRIMARY,*EXTRA,'early']
def now():return time.strftime('%Y-%m-%d %H:%M:%S %z')
def put(n,x):
    with (HERE/n).open('x') as f:json.dump(x,f,ensure_ascii=False,indent=1)
def save(n,**data):
    with (HERE/(n+'.npz')).open('xb') as f:np.savez_compressed(f,**data)
def rows(n,data):
    with (HERE/(n+'.csv')).open('x',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(data)
def prior(k):return json.loads((PARENT/k).read_text())
def compile_cpp(src,name):
    path=WORK/(name+'.cpp');path.write_text(src)
    subprocess.run(['clang++','-O3','-std=c++17','-mcpu=native',path,'-o',WORK/name],check=True)
    return [digest(path),digest(WORK/name)]
def build():
    assert digest(PARENT/'manifest.json')=='0766cda7f3d0322fa86a1c099917c9de149c11a2f9daaf6a2f6968ca8d5ce8c9'
    meta=prior('manifest.json')
    assert digest(OLD/'run-manifest.json')==meta['parent_sha256']
    for k,x in meta['files'].items():assert digest(PARENT/k)==x,k
    for k,x in prior('build.json')['files'].items():assert digest(HERE.parent/k)==x,k
    if not (WORK/'draws.tsv').exists():prepare()
    assert digest(WORK/'draws.tsv')==json.loads(verified('inputs.json').read_text())['draws.tsv']
    space={}
    code=(PARENT/'compile_model.py').read_text().split('for src,out in')[0]
    exec(code,space)
    code=(PARENT/'compile_guard.py').read_text().split('subprocess.run(')[0]
    code=code.replace("assert digest(WORK/'model')==json.loads((HERE/'build.json').read_text())['compiled']",'')
    exec(code,space)
    assert digest(WORK/'guard.cpp')==prior('guard-build.json')['source']
    cpp=(WORK/'guard.cpp').read_text()
    pre=cpp[:cpp.index('int main(int argc')]
    (WORK/'frozen.hpp').write_text(pre)
    section=cpp[cpp.index('int main(int argc'):]
    section=section[:section.index('        std::streamoff width')]+'        newRaw(d,6,z,h);metric->fill(d);\n'+section[section.index('        auto initial='):]
    section=section.replace('assert(ix[k]==baseline.block[k]);','').replace('pass<3','pass<6').replace('std::array<int,3>{24,72,96}','std::array<int,6>{24,72,96,48,72,96}')
    section=section.replace('if(p==2 && r%17==0)','if(pass==5)').replace('            std::cout.write((const char*)d.data()', '            if(pass<3)continue;\n            std::cout.write((const char*)d.data()')
    section=section[:section.index('        GuardRecord answer')]+'        metric->clear(d);\n    }\n    std::cout.flush();return std::cout?0:4;\n}\n'
    section=section.replace('input(argv[2],std::ios::binary)','unused')
    proof=compile_cpp(pre+section,'regen')
    put('replay-build.json',dict(when=now(),ancestor=meta['time'],script=digest(HERE/'replay.py'),pre=digest(WORK/'frozen.hpp'),compiled=proof,draws=digest(WORK/'draws.tsv')))
def pairs(tags):return [(t,p) for t in tags for p in range(EXT[t][0],EXT[t][0]+4)]
def work(tag,p):return WORK/f'{tag}-{p}'
WIDE=np.dtype([('deck','<u8',12000),('var','<f8')])
def regenerate(t):
    tag,p=t
    tic=time.monotonic();_,a,b,_=EXT[tag]
    path=work(tag,p).with_suffix('.raw')
    with path.open('xb') as f:subprocess.run([WORK/'regen',WORK/'draws.tsv','-',str(p),str(a),str(b)],stdout=f,check=True)
    h=digest(path)
    d=np.memmap(path,WIDE,mode='r',shape=(b-a+1,3))
    assert path.stat().st_size==len(d)*3*WIDE.itemsize
    assert np.all(np.diff(d['var'],axis=-1)<=0)
    v=d['deck'][:,2]
    assert np.all(np.diff(np.sort(v),axis=-1)>0) and np.all(np.bitwise_count(v)==6)
    raw=num(results(v,np.arange(a,b+1)))
    if tag in PRIMARY+EXTRA:
        prev=np.load(PARENT/'extended-var.npz')
        index=prev['p'].tolist().index(p)
        assert prev['proof'][index]==h and np.array_equal(raw,prev['raw'][index,:,2])
        assert np.array_equal(d['var'],prev['var'][index])
    with work(tag,p).with_suffix('.bank').open('xb') as f:v.tofile(f)
    save(f'pool-{tag}-{p}',rounds=np.arange(a,b+1),var=d['var'][:,2],raw=raw,hash=h,deckhash=digest(work(tag,p).with_suffix('.bank')))
    print('verified G6',tag,p,len(raw),round(time.monotonic()-tic,1),now(),flush=True)
    return [tag,p,h]
if __name__=='__main__':
    build()
    with ThreadPoolExecutor(max_workers=4) as e:record=list(e.map(regenerate,pairs(TAGS)))
    put('replay-proof.json',record)
