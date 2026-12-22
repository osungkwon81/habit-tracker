from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json, sys, subprocess
import numpy as np

here=Path(__file__).resolve().parent
work=Path(sys.argv[1]).resolve()
previous=here.parent/'1001-1253-case394-1000-20261208'
names=['C1','C2','C3','C4','C5','C6','V0818','221','uniform']
dtype=np.dtype([('grades','u1',(3,5)),('positions','<u2',(10,))])
def records(p):
    path=work/f'coverage-{p}.out'
    assert path.stat().st_size==253*len(names)*dtype.itemsize
    return np.memmap(path,dtype=dtype,mode='r',shape=(253,len(names)))

if __name__=='__main__':
    head,match,_=(previous/'family.cpp').read_text().partition('int main(int argc,char** argv){')
    assert match
    (work/'old_family.hpp').write_text(head)
    subprocess.run(['clang++','-O3','-std=c++17','-I',work,'-I',previous,here/'first160.cpp','-o',work/'first160'],check=True)
    subprocess.run(['clang++','-O3','-std=c++17',here.parent/'1001-1253-current-ten-20261207'/'coverage.cpp','-o',work/'exact'],check=True)
    def simulate(p):
        subprocess.run([work/'first160',work,str(p)],check=True)
        print(f'Completed panel {p}',flush=True)
    with ThreadPoolExecutor(max_workers=4) as e:
        list(e.map(simulate,range(4)))
        cut=np.stack([records(i)['grades'][:170,:6].sum(axis=-1) for i in range(4)])
        ranking=[]
        for i in range(6):
            g=cut[:,:,i]
            ranking.append([int((g[:,:,0]>0).sum()),int(g[:,:,0].sum()),int((g[:,:,-1]>0).sum()),-i])
        lead=names[max(range(6),key=ranking.__getitem__)]
        frozen=dict(primary=lead,selectionCounts=ranking)
        (here/'selection.json').write_text(json.dumps(frozen,indent=2)+'\n')
        print('Frozen:',lead,ranking,flush=True)
        list(e.map(simulate,range(4,10)))
