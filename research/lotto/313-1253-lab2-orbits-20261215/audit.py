from study import *
from zipfile import ZipFile,ZIP_DEFLATED
def check(work):
    assert int(Path('start.utc').read_text())-int((src/'start.utc').read_text())==1800
    total=0
    for manifest in [*Path('.').glob('*-lock.json'),'experiment.json','area-selection.json','fixed.json','best.json']:
        for name,d in read(manifest)['sources'].items():
            assert sha(name)==d,(manifest,name)
            total+=1
    for proof in Path('.').glob('*.sha256'):
        for line in proof.read_text().splitlines():
            h,name=line.split(None,1)
            assert sha(name)==h,name
            total+=1
    lines=Path('study.log').read_text().splitlines()
    assert len(lines)==72
    assert lines[10].split()[0]<=read('fixed.json')['created']<=lines[11].split()[0]<lines[12].split()[0]
    assert lines[34].split()[0]<=read('best.json')['created']<=lines[35].split()[0]<lines[36].split()[0]
    for i,l in enumerate(lines,1):
        parts=l.split()
        assert int(parts[1])==i and sha(f'results/part-{i:02d}.npz')==parts[-1]
    blocks=list(Path('results/locked').glob('*.json'));assert len(blocks)==444
    for f in blocks:
        v=read(f);assert sha(work/('select-'+v['key']+'.part'))==v['selection']
    for l in Path('spread-hashes.txt').read_text().splitlines():
        h,name=l.split();assert sha(work/name)==h
    for l in (src/'manifest.txt').read_text().splitlines():
        h,name=l.split(None,1);assert sha(src/name)==h,name
    code=[*Path('.').glob('*.cpp'),*Path('.').glob('*.py'),*Path('.').glob('*.hpp'),*Path('.').glob('*.md'),*Path('.').glob('R[0-8].tsv'),Path('criteria.npz'),*Path('.').glob('*.sha256')]
    with ZipFile('sources.zip','x',compression=ZIP_DEFLATED) as z:
        for name in sorted(code):
            if name.name!='결과.md':z.write(name,Path.cwd().name+'/'+name.name)
        for name in ['base.hpp','select.hpp']:z.write(work/name,Path.cwd().name+'/'+name)
        z.write(work.parent/'area.hpp',Path.cwd().name+'/area.hpp')
        z.write(src/'sources.zip','first-experiment.zip')
    with ZipFile('sources.zip') as z:assert z.testzip() is None
    save('audit.json',dict(files=total,parts=len(lines),blocks=len(blocks),sources=sha('sources.zip'),verified=now()))
    print('verified',total,'sources and settings, 72 panels and',len(blocks),'selection digests')
def seal():
    files=[p for p in Path('.').rglob('*') if p.is_file() and '__pycache__' not in p.parts and not p.name.startswith('.') and p.name!='manifest.txt']
    with Path('manifest.txt').open('x') as f:
        for p in sorted(files):print(sha(p),p,sep='  ',file=f)
    print('manifest',len(files),sha('manifest.txt'))
if __name__=='__main__':
    if len(sys.argv)>1:check(Path(sys.argv[1]))
    else:seal()
