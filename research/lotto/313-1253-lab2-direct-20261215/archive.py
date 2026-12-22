from generate import *
from zipfile import ZipFile,ZIP_DEFLATED
def collect(work):
    root=Path.cwd()
    with ZipFile('sources.zip','x',compression=ZIP_DEFLATED) as z:
        for p in sorted(root.iterdir()):
            if p.suffix in {'.kt','.sh','.py','.cpp','.hpp','.md','.tsv','.sha256'} and p.name!='결과.md':
                z.write(p,root.name+'/'+p.name)
        for name in ('LottoLaboratoryPool.kt','LottoHedgePool.kt','area.hpp'):
            z.write(work/name,root.name+'/'+name)
        opt=root.parent/'1001-1250-case10-exact-swap-20261207'/'optimizer.cpp'
        z.write(opt,opt.parent.name+'/optimizer.cpp')
    with ZipFile('sources.zip') as z:
        assert z.testzip() is None
        for line in Path('freeze.sha256').read_text().splitlines():
            h,name=line.split(None,1)
            assert hashlib.sha256(z.read(root.name+'/'+Path(name).name)).hexdigest()==h
    print('archive',digest('sources.zip'))
def manifest():
    names=[p for root in [Path('.'),Path('results')] for p in root.iterdir() if p.is_file() and not p.name.startswith('.')]
    with Path('manifest.txt').open('x') as out:
        for name in sorted(names):
            print(digest(name),name,sep='  ',file=out)
    print('files',len(names),'manifest',digest('manifest.txt'))
if __name__=='__main__':
    if len(sys.argv)>1:collect(Path(sys.argv[1]))
    else:manifest()
