from pathlib import Path
from sys import argv
import subprocess
w=Path(argv[1])
def core(name,new):
    z=Path(name).read_text().split('#include "search.hpp"')[0]
    return z.replace('struct Model{','struct '+new+'{').replace('struct Model {','struct '+new+' {')
items=[core('../adaptive-six-345/case3.cpp','Order')]+[core('step%d.cpp'%i,'Layer%d'%i) for i in range(1,5)]
(w/'suite.hpp').write_text('\n'.join(items))
subprocess.run(['clang++','-O3','-std=c++17','-I.','-I'+str(w),'-I../adaptive-six-345','virtual.cpp','-o',str(w/'virtual')],check=True)
subprocess.run([str(w/'virtual'),str(w/'virtual.dat'),str(w/'layers.dat'),'partial'],check=True)
