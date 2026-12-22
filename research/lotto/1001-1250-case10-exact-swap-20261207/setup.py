from pathlib import Path
import gzip, hashlib, json, runpy, subprocess, sys, zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'1001-1250-raw10-donors-95998-seven-three-20261206'
ARCH=OLD/'run-20261206T134104Z-3857ba8f'
PANELS=[f'{kind}-{n}' for kind in ('reference','fresh') for n in range(3)]

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def inputs(tmp):
    parent=runpy.run_path(str(OLD/'replay.py'))
    ancestor=parent['prior']['prior']['prior']['prior']['previous']['previous']['previous']['old']
    refs,manifest=ancestor['old']['old']['old']['prior']['third']['inputs']()
    history=[parent['mask'](r[:6]) for r in parent['engine']['load_draws']()]
    prior=json.loads((ARCH/'summary.json').read_text())
    assert prior['status']=='complete' and sha(ARCH/'source.zip')==prior['sourceSha256']
    assert [sha(ARCH/f'{p}.jsonl.gz') for p in PANELS]==prior['logHashes']
    with zipfile.ZipFile(ARCH/'source.zip') as z:
        for name in z.namelist():
            if name.endswith(('.hpp','.cpp')) and name!='driver.cpp':
                (tmp/name).write_bytes(z.read(name))
    subprocess.run(['clang++','-std=c++17','-O3','-I',str(tmp),str(ROOT/'pools.cpp'),'-o',str(tmp/'pools')],check=True)
    def prepare(panel):
        lines=[]; meta=[]
        with gzip.open(ARCH/f'{panel}.jsonl.gz','rt') as f:
            for back,ref in zip(f,refs,strict=True):
                row=json.loads(back); d=ref['draw']; past=history[d-313:d-1][::-1]
                assert row['draw']==d and len(past)==312 and past[:52][::-1]==ref['recent']
                lines.append(' '.join(map(str,(d,row['seed'],*ref['panels'],*past))))
                meta.append((d,row['rawHashes'][1],row['finalMasks'][1]))
        proc=subprocess.run([tmp/'pools',tmp/f'{panel}.raw'],input='\n'.join(lines)+'\n',capture_output=True,text=True,check=True)
        assert proc.stdout.splitlines()==[f'{d} {h}' for d,h,_ in meta]
        assert (tmp/f'{panel}.raw').stat().st_size==12000*8*250
        (tmp/f'{panel}.start').write_text(''.join(' '.join(map(str,(d,*games)))+'\n' for d,_,games in meta))
        print('원본 250회 해시 일치',panel,flush=True)
    with ThreadPoolExecutor(max_workers=3) as workers: list(workers.map(prepare,PANELS))
    (tmp/'draws.json').write_text(json.dumps([r['winning'] for r in refs]))
    (tmp/'input-sha').write_text(manifest['inputSha256'])

if __name__=='__main__': inputs(Path(sys.argv[1]))
