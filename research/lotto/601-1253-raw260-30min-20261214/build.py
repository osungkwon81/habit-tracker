from source import HERE,WORK,PREV,ORIG
import subprocess,sys,json,hashlib
BLEND=HERE.parent/'321-1253-c096-c260-30min-20261214'
OPT=HERE.parent/'1001-1250-case10-exact-swap-20261207/optimizer.cpp'
def make(which):
    dep={}
    def read(p):
        dep[str(p.relative_to(HERE.parent))]=hashlib.sha256(p.read_bytes()).hexdigest()
        return p.read_text()
    def body(p):
        return read(p).split('int main(int argc')[0].replace('#include "blend.hpp"','')
    def wrap(name,text):
        return 'namespace '+name+' {\n'+text+'\n}\n'
    flag=['clang++','-O3','-std=c++17','-mcpu=native']
    if which=='count':
        read(OPT)
        read(BLEND/'count.cpp')
        args=flag+[str(BLEND/'count.cpp')]
    else:
        read(OPT)
        cpp='#include <random>\n#include <memory>\n#include <limits>\n'
        cpp+=body(BLEND/'combine.cpp').replace('../1001-1250-case10-exact-swap-20261207/optimizer.cpp',str(OPT))
        if which=='deep':
            old=body(PREV/'final10.cpp')
            cpp+=wrap('legacy',old[old.index('constexpr int N=260'):])
            cpp+=body(BLEND/'exchange.cpp')
            cpp+=wrap('r1',body(BLEND/'rare.cpp'))+wrap('r2',body(BLEND/'deeper.cpp'))
        else:
            cpp=cpp.replace('for(int model:{0,1,2,3,8})','for(int model:{0})')
        cpp+=read(HERE/(which+'.cpp'))
        path=WORK/(which+'.cpp')
        path.write_text(cpp)
        args=flag+[str(path)]
    subprocess.run(args+['-o',str(WORK/which)],check=True)
    (HERE/(which+'-deps.json')).write_text(json.dumps(dep,indent=2)+'\n')
    print('built',which,flush=True)
if __name__=='__main__':
    for a in sys.argv[2:]:make(a)
