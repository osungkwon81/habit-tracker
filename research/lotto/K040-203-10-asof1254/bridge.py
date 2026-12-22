import sys,os,json,hashlib,subprocess,re,tempfile,shutil,time,contextlib,types
from pathlib import Path
import numpy as np
from concurrent.futures import ThreadPoolExecutor
out=Path(__file__).resolve().parent
lab=out.parent
def folder(word):
    y=list(lab.glob('1105-1254-lab1-'+word+'-20*'));assert len(y)==1
    return y[0]
c,a,j,u,l,d,e,p,x,t,hz,z,s,w,f,h=map(folder,'coverage hybrid joint sf lb l7273 ep7 pool xy td hz zpair streak ws fse hj'.split())
k='2101'
rng=0x4449524543543235+2101*0x1D2BA63
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,v):
    with Path(p).open('x') as q:json.dump(v,q,ensure_ascii=False,indent=1,default=lambda a:a.tolist())
def println(*v):print(*v,flush=True)
def tmp(q):return root/q.name
if not (out/'input.json').exists():
    draw=np.loadtxt(c/'draws.tsv',dtype=int)
    assert draw.shape==(1254,8) and (draw[:,0]==np.arange(1,1255)).all()
    assert sha(c/'draws.tsv')==read(h/'시작.json')['proof'][str(c/'draws.tsv')]
    seed=(rng^(1255*1000003))
    line=(out/'anchor.tsv').read_text().strip().split()
    assert len(line)==33 and list(map(int,line[:3]))==[1255,2101,seed]
    root=Path(tempfile.mkdtemp(prefix='k040-',dir='/private/tmp'))
    save(out/'input.json',dict(cutoff=1254,excluded=1255,asof=1255,code='K-040-203-10',seedno=2101,seed=seed,base='기본 원본 0',draws=sha(c/'draws.tsv'),anchor=sha(out/'anchor.tsv'),root=str(root),plan=sha(h/'part8/설정.json')))
root=Path(read(out/'input.json')['root'])
typ=np.dtype([('g','<u8',10),('v','<i4',2)])
def dt(n,r):return np.dtype([('games','<u8',(n,10)),('wins','<i4',(n,2)),('meta','u1',r)])
def loc(q,r):
    dest=tmp(q)/r;dest.parent.mkdir(parents=True,exist_ok=True);return dest
def native(file):
    file=file.resolve()
    dest=root/file.relative_to(lab)
    if dest.exists():return dest
    dest.parent.mkdir(parents=True,exist_ok=True)
    src=file.read_text()
    for child in re.findall(r'^\s*#include\s+"([^"]+)"',src,re.M):
        native(file.parent/child)
    src=src.replace('r<=1254;r++','r<=1255;r++').replace('t<=1254;t++','t<=1255;t++')
    if file==c/'common.hpp':src=src.replace('v.size()==150','v.size()==151')
    if file in (t/'pair.cpp',t/'ledger.cpp',hz/'vote.cpp',z/'slope.cpp'):src=re.sub(r'\b150\b','151',src)
    if file in (u/'near.cpp',l/'swap.cpp'):src=src.replace('r<150;r++','r<151;r++')
    if file==d/'domain.hpp':src=src.replace('r<150;r++','r<151;r++')
    if file in (d/'selector.cpp',e/'policy.cpp'):src=re.sub(r'\b150\b','151',src).replace('data(),600','data(),604')
    if file in (p/'policy.cpp',x/'choose.cpp',x/'path_rules.cpp'):src=re.sub(r'\b150\b','151',src)
    if file==p/'bank.hpp':src=src.replace('for(int t=1105;', 'in.seekg(149*sizeof(Source));for(int t=1254;')
    if file.parent==p:src=src.replace('round==1105','round==1254')
    if file==x/'fill.hpp':src=src.replace('for(int t=1105;', 'if(getenv("K_LAST")){data.f.seekg(149*sizeof(Source));data.g.seekg(149*sizeof(Baselines));}for(int t=getenv("K_LAST")?1254:1105;')
    if file==x/'moves.hpp':src=src.replace('round==1105','round==(getenv("K_LAST")?1254:1105)')
    if file==x/'families.hpp':src=src.replace('48:k==\'H\'?40:k==\'C\'||k==\'Y\'||k==\'B\'?24:32);','48:k==\'H\'?40:k==\'C\'||k==\'Y\'||k==\'B\'?24:32); if(getenv("K_LAST"))files.back().seekg(149*(sizeof(Basis)+sizes.back()*sizeof(Game)));')
    if file==x/'adapt.hpp':
        src=src.replace('assert(refs);','assert(refs);if(getenv("K_LAST"))refs.seekg(149*8*sizeof(Game));')
        src=src.replace('assert(streams.back());','assert(streams.back());if(getenv("K_LAST"))streams.back().seekg(149*(sizeof(Basis)+widths.back()*sizeof(Game)));')
    if file==c/'propose.cpp':src=src.replace('generate(r,state,&pools)','generate(r,state,nullptr)')
    src=src.replace('raw.write(', 'if(false)raw.write(').replace('banks.write(', 'if(false)banks.write(')
    dest.write_text(src)
    return dest
def build(job):
    q,file=job
    cpp=native(q/(file+'.cpp'));ex=cpp.with_suffix('.exe' if file=='fit' else '')
    if ex.exists():return ex
    subprocess.run(['c++','-O3','-std=c++20','-Wno-return-type','-Wno-unqualified-std-cast-call',str(cpp),'-o',str(ex)],check=True,cwd=tmp(q))
    return ex
def batch(jobs):
    for q,b in jobs:native(q/(b+'.cpp'))
    with ThreadPoolExecutor(3) as pool:list(pool.map(build,jobs))
def run(q,b,*args,where=None,stdout=subprocess.DEVNULL):
    println('run',b,args)
    return subprocess.run([str(tmp(q)/(b+'.exe' if b=='fit' else b)),k,*[str(a0) for a0 in args]],cwd=tmp(where or q),check=True,stdout=stdout)
def confirm(q,file):
    src=(q/file).read_bytes()
    v=(tmp(q)/file).read_bytes()
    assert len(v)*150==len(src)*151,(file,len(src),len(v))
    assert v.startswith(src),(file,next(i for i,b in enumerate(src) if v[i]!=b))
    println('verified 150',q.name,file)
def defs(q,name,st,en,extra=None):
    txt=(q/name).read_text().split(st,1)[1]
    if en:txt=txt.split(en,1)[0]
    env=dict(np=np,Path=Path,sys=sys,time=time,subprocess=subprocess);env.update(extra or {})
    exec(txt.replace('150','151'),env)
    return types.SimpleNamespace(**env)
def select(v,g,idx):
    return v[np.arange(len(v))[:,None,None],np.arange(v.shape[1])[None,:,None],idx],g[np.arange(len(v))[:,None,None],np.arange(v.shape[1])[None,:,None],idx]
