from extcalc import *
from pathlib import Path
import re
def check():
    for name in ['locked.json','extended-lock.json','quota-lock.json']:
        d=json.loads((HERE/name).read_text())
        for f,h in d.get('source',d.get('sources')).items():assert checked((HERE/f).read_bytes())==h
    for file in HERE.glob('*-deps.json'):
        for f,h in json.loads(file.read_text()).items():assert checked((HERE.parent/f).read_bytes())==h
    for file in HERE.glob('*.md'):
        for link in re.findall(r'\]\(([^)]*)\)',file.read_text()):assert (HERE/link).exists(),link
    full=np.load(HERE/'전수검산20종.npz')
    assert full['hist'].shape==(253,20,4,11)
    assert np.all(full['hist'].sum(3)==D)
    assert np.all((full['hist']@np.arange(11))==[1941300,113500,2350,10])
    print('verified direct draws',253*20,time.strftime('%H:%M:%S'),flush=True)
    total=0
    for tag in ['train',*[f'ref{p}' for p in P],'early']:
        with gzip.open(HERE/(tag+'-hashes.json.gz')) as src:rows=json.load(src)
        for p,r,s,prior,h in rows:
            f=WORK/f'{p}-{r}.bin'
            assert seed_for(p,r)==s and checked(f.read_bytes())==h
            total+=1
    assert total==8792
    print('input hashes',total,time.strftime('%H:%M:%S'),flush=True)
    checks=0
    for tag,(p,lo,hi,_) in EXT.items():
        extra=json.loads((HERE/f'{tag}-proofs.json').read_text())
        fixed=np.load(HERE/f'h{tag}-inputs.npz')['checks']
        for j in range(4):
            for k,h in enumerate(extra[j][1]):
                assert checked((WORK/f'{tag}x{k}-{p+j}.in').read_bytes())==h
                checks+=hi-lo+1
            for k,h in enumerate(fixed[j]):
                assert checked((WORK/f'h{tag}z{k}-{p+j}.in').read_bytes())==h
                checks+=hi-lo+1
    assert checks==8792*40
    manifest={'inputBatches':total,'extendedAndQuota260':checks,'exhaustiveBatchesInFinalCheck':5060,
              'time':time.strftime('%Y-%m-%d %H:%M:%S %z'),
              'files':{f.name:checked(f.read_bytes()) for f in sorted(HERE.iterdir()) if f.is_file()}}
    with (HERE/'run-manifest.json').open('x') as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
    print('checked',checks,'shortlists',len(manifest['files']),'files',manifest['time'],flush=True)
if __name__=='__main__':check()
