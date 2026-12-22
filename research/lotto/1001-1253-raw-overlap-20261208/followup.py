from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import gzip, hashlib, json, os, subprocess, sys
import numpy as np

here=Path(__file__).resolve().parent
work=Path(sys.argv[1])
base=json.loads((here/'summary.json').read_text())
assert base['selected']=='overlap50'
assert hashlib.sha256((work/'draws.tsv').read_bytes()).hexdigest()==base['drawsHash']
jdk=Path(subprocess.check_output(['/usr/libexec/java_home','-v','21'],text=True).strip())
stdlib=Path('/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc/lib/kotlin-stdlib.jar')
cp=os.pathsep.join(map(str,[work,work/'run.jar',work/'support.jar',stdlib]))
subprocess.run([jdk/'bin/javac','-cp',cp,'-d',work,here/'Followup.java'],check=True)
def run(job):
    panel,start=job
    subprocess.run([jdk/'bin/java','-XX:ActiveProcessorCount=2','-Xmx650m','-cp',cp,'Followup',work,
                    str(panel),str(start),str(min(start+31,1253))],check=True)
with ThreadPoolExecutor(max_workers=4) as workers:
    list(workers.map(run,[(p,r) for r in range(1001,1254,32) for p in range(2)]))
lookup={}
for source in work.glob('extra-*.txt'):
    for line in source.read_text().splitlines():
        r,p,seed,arm,*values=map(int,line.split())
        assert len(values)==20 and (r,p,arm) not in lookup
        expected=(0x145B2+r*1000003) ^ [0x6e6f76656c413031,0x6e6f76656c423032][p]
        assert seed==expected
        lookup[r,p,arm]=dict(round=r,panel=p,arm=arm,seed=seed,raw1to5=values[:5],final1to5=values[5:10],finalMasks=values[10:])
assert len(lookup)==1012
sections={}
for key,start,end in [('early',1001,1170),('later',1171,1253),('all',1001,1253)]:
    section={}
    hits=[]
    for a,name in enumerate(['original','overlap50']):
        ordered=[lookup[r,p,a] for r in range(start,end+1) for p in range(2)]
        raw=np.array([v['raw1to5'] for v in ordered])
        final=np.array([v['final1to5'] for v in ordered])
        hit=(final.sum(axis=1)>0).reshape((-1,2))
        hits.append(hit)
        section[name]=dict(n=len(raw),rawLow4=int((raw[:,3]<=2).sum()),rawUpper=int((raw[:,:3].sum(axis=1)>0).sum()),
            rawMean=float(raw.sum(axis=1).mean()),rawQ10=int(np.quantile(raw.sum(axis=1),.1,method='inverted_cdf')),
            rawSD=float(raw.sum(axis=1).std()),raw1to5=raw.sum(axis=0).tolist(),final1to5=final.sum(axis=0).tolist(),
            finalHits=int(hit.sum()),finalBySeed=hit.sum(axis=0).tolist())
    diff=(hits[1].astype(int)-hits[0].astype(int)).mean(axis=1)
    rng=np.random.default_rng(2026120802)
    boot=100*diff[rng.integers(0,len(diff),size=(30000,len(diff)))].mean(axis=1)
    section['paired']=dict(diffPp=100*diff.mean(),ci95=np.quantile(boot,[.025,.975]).tolist())
    sections[key]=section
payload=''.join(json.dumps(lookup[k],separators=(',',':'))+'\n' for k in sorted(lookup)).encode()
(here/'extra-rounds.jsonl.gz').write_bytes(gzip.compress(payload,mtime=0))
(here/'extra-summary.json').write_text(json.dumps(dict(stats=sections,initialHash=base['rowsHash'],
    rowsHash=hashlib.sha256(payload).hexdigest(),sources={n:hashlib.sha256((here/n).read_bytes()).hexdigest()
    for n in ['Followup.java','followup.py','followup-plan.md']}),indent=2)+'\n')
print(json.dumps(sections['all']))
