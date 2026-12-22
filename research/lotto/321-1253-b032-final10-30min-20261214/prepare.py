from pathlib import Path
import sys,zipfile,hashlib,json,time
HERE=Path(__file__).resolve().parent
WORK=Path(sys.argv[1])
PREV=HERE.parent/'601-1253-balanced-20min-20261214'
sys.path.insert(0,str(PREV))
import freeze
def start():
    sha=lambda b:hashlib.sha256(b).hexdigest()
    with zipfile.ZipFile(PREV/'source.zip') as z:
        meta=json.loads(z.read('inputs.json'))
        for n in ['balanced.jar','support.jar','draws.tsv']:
            b=z.read(n)
            assert sha(b)==meta[n]
            with (WORK/n).open('xb') as f:f.write(b)
        for name in meta:
            if name.endswith('.kt') and name!='BalancedReplay.kt':
                assert sha((freeze.data/name).read_bytes())==meta[name],name
        for f in [freeze.stdlib,freeze.jsonjar]:assert sha(f.read_bytes())==meta[f.name]
    (HERE/'inputs.json').write_text(json.dumps(dict(sourceSha=sha((PREV/'source.zip').read_bytes()),hashes=meta),indent=2))
    print('Verified prior replay and current generators',time.strftime('%H:%M:%S'),flush=True)
def run(p,a,b):
    begin=time.monotonic()
    freeze.run(list(range(p,p+4)),a,b)
    print('DONE',p,a,b,time.strftime('%H:%M:%S'),round(time.monotonic()-begin,1),flush=True)
if __name__=='__main__':
    if sys.argv[2]=='start':
        start()
        run(2,321,800)
        run(2,801,1000)
        for p in [2,6,10,14,18,22]:run(p,1001,1253)
    else:
        for p in map(int,sys.argv[2:]):run(p,1001,1253)
