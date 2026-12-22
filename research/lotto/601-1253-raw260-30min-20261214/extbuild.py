from refs import *
from build import OPT
import subprocess
src=(HERE/'screening.cpp').read_text()
base=(WORK/'screening.cpp').read_text()
assert base.endswith(src)
text=base[:base.index('int main(int argc')]
extra=(BLEND/'count.cpp').read_text()
text+='#include <climits>\n'+extra[extra.index('struct Shared'):extra.index('int main(int argc')]
variance=(HERE/'variance.cpp').read_text()
text+='namespace variance {\n'+variance[:variance.index('int main(int argc')]+'}\n'
text+=(HERE/'extended.cpp').read_text()
path=WORK/'extended.cpp'
path.write_text(text)
subprocess.run(['clang++','-mcpu=native','-O3','-std=c++17',str(path),'-o',str(WORK/'extended')],check=True)
print('extended built',flush=True)
