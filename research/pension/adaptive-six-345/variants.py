from review import *
work=Path(sys.argv[1]);phase=int(sys.argv[2])
names=list(range(1,phase+1)) if phase<6 else [3,6]
text=[]
for i in names:
    code=Path(f'case{i}.cpp').read_text()
    assert sha(f'case{i}.cpp')==read(f'review{i}.json')['evidence'][f'case{i}.cpp']
    text.append(code.replace('#include "base.hpp"','').replace('#include "priority.hpp"','').replace('#include "search.hpp"','').replace('struct Model{',f'struct Case{i}{{').replace('struct Model {',f'struct Case{i} {{'))
(work/f'group{phase}.hpp').write_text('\n'.join(text))
