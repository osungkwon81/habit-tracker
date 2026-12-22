from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json, subprocess, sys
import numpy as np

here=Path(__file__).resolve().parent
work=Path(sys.argv[1]).resolve()
cache=Path(sys.argv[2]).resolve()
previous=here.parent/'1001-1253-first160-coverage-20261208'
case394=here.parent/'1001-1253-case394-1000-20261208'
names=['existing','F1','F2','F3','F4','F5','random']
dtype=np.dtype([('seed','<u8'),('head','<u2',160),('middle','<u2',48),('masks','<u8',48),
                ('choices','u1',(7,10)),('fair','<i4',7)])
def incoming(p):
    if p<10:return cache,p
    if p<12:return cache/'followup',p-2
    return work,p
def read(p):
    filename=work/f'final-{p}.bin'
    assert filename.stat().st_size==253*dtype.itemsize
    return np.fromfile(filename,dtype=dtype)
def grades(masks,draw):
    main=np.uint64(sum(1<<(int(n)-1) for n in draw[1:7]))
    bonus=np.uint64(1<<(int(draw[7])-1))
    h=np.bitwise_count(masks&main)
    return np.select([h==6,(h==5)&((masks&bonus)!=0),h==5,h==4,h==3],[1,2,3,4,5],default=0)
def run(p):
    folder,local=incoming(p)
    subprocess.run([work/'final10',folder,str(local),work/'draws.tsv',work/f'final-{p}.bin',str(p)],check=True)
    print('Completed',p,flush=True)

if __name__=='__main__':
    for path,header in [(case394/'family.cpp','old_family.hpp'),(previous/'first160.cpp','old_first160.hpp')]:
        before,found,_=path.read_text().partition('int main(int argc,char** argv){');assert found
        (work/header).write_text(before)
    subprocess.run(['clang++','-O3','-std=c++17','-I',work,'-I',case394,here/'final10.cpp','-o',work/'final10'],check=True)
    draws=np.loadtxt(work/'draws.tsv',dtype=int)
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(run,range(4)))
        hit=np.zeros(7,int);count=np.zeros((7,5),int)
        for p in range(4):
            for i,row in enumerate(read(p)[:170]):
                g=grades(row['masks'],draws[1000+i])[row['choices']]
                hit+=(g>0).any(axis=1)
                for k in range(5):count[:,k]+=(g==(k+1)).sum(axis=-1)
        primary=max(range(1,6),key=lambda j:(hit[j],*count[j,:4],-j))
        frozen=dict(primary=names[primary],hits=hit.tolist(),grades=count.tolist(),order=names)
        (here/'selection.json').write_text(json.dumps(frozen,indent=2)+'\n')
        print('Frozen',frozen,flush=True)
        list(ex.map(run,range(4,16)))
