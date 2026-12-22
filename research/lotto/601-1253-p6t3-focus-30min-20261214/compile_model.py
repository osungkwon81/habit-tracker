from base import *
deps={}
def source(p):
    deps[str(p.relative_to(HERE.parent))]=digest(p)
    return p.read_text()
def body(p):return source(p).split('int main(int argc')[0]
for name in ['screening-deps.json','count-deps.json','variance-deps.json']:
    for f,v in json.loads(verified(name).read_text()).items():assert digest(HERE.parent/f)==v
cpp='#include <climits>\n#include <memory>\n#include <random>\n'
source(OPT)
cpp+=body(BLEND/'combine.cpp').replace('../1001-1250-case10-exact-swap-20261207/optimizer.cpp',str(OPT)).replace('for(int model:{0,1,2,3,8})','for(int model:{0})')
cover=body(BLEND/'count.cpp')
cpp+=cover[cover.index('struct Shared'):]
cpp+='namespace independent {\n'+body(verified('variance.cpp'))+'}\n'
screen=body(verified('screening.cpp'))
screen=screen[:screen.index('void populate(')]+screen[screen.index('struct Features'):]
cpp+=screen[:screen.index('struct Source')]+'struct Source {Mask seed,focus;};\n'+screen[screen.index('inline Mask ball'):screen.index('struct Choice')]
cpp+=body(verified('extended.cpp'))
cpp+=source(HERE/'model.cpp')
(WORK/'model.cpp').write_text(cpp)
for src,out in [(WORK/'model.cpp','model'),(BLEND/'count.cpp','count'),(OLD.parent/'1001-1253-current-ten-20261207/coverage.cpp','check')]:
    subprocess.run(['clang++','-mcpu=native','-std=c++17','-O3',src,'-o',WORK/out],check=True)
    if src.parent!=WORK:source(src)
with (HERE/'build.json').open('x') as f:json.dump({'files':deps,'compiled':digest(WORK/'model'),'time':time.strftime('%H:%M:%S')},f,indent=1)
print('ready',time.strftime('%H:%M:%S'))
