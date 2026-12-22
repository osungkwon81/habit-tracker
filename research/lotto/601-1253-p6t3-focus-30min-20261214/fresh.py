from base import *
import refs,freeze,build
PNEW=[94,98]
def prep():
    with zipfile.ZipFile(verified('source.zip')) as z:
        meta=json.loads(z.read('inputs.json'))
        for name in ['balanced.jar','support.jar']:
            with (WORK/name).open('xb') as f:f.write(z.read(name))
            assert digest(WORK/name)==meta[name]
        for file in [freeze.jsonjar,freeze.stdlib]:assert digest(file)==meta[file.name]
    for f,h in json.loads(verified('deep-deps.json').read_text()).items():assert digest(OLD.parent/f)==h
    with (HERE/'deep.cpp').open('xb') as f:f.write(verified('deep.cpp').read_bytes())
    build.HERE=HERE
    build.make('deep')
    refs.HERE=HERE
    for p in PNEW:
        freeze.run(list(range(p,p+4)),1001,1253)
        refs.base(p)
if __name__=='__main__':prep()
