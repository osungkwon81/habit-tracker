from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import gzip, hashlib, json, os, subprocess, sys, zipfile

here=Path(__file__).resolve().parent
old=here.parent/'1001-1253-overlap50-tail1000-20261208'
raw=here.parent/'1001-1253-raw-overlap-20261208'/'RawCases.java'
work=Path(sys.argv[1]).resolve()
cache=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else None
prior=json.loads((old/'summary.json').read_text())['sources']
for src in (old/'compare.cpp',old/'Freeze.java',old/'finalist-rounds.jsonl.gz',raw):
    assert hashlib.sha256(src.read_bytes()).hexdigest()==prior[str(src.relative_to(here.parent))]
with zipfile.ZipFile(here.parent/'1001-1253-current-ten-20261207'/'source.zip') as z:
    meta=json.loads(z.read('manifest.json'))
    lab='app/src/main/java/com/habittracker/data/lotto/LottoLaboratoryPool.kt'
    assert z.read(lab)==(here.parents[2]/lab).read_bytes()
    for name,key in [('run.jar','compiledSha256'),('support.jar','supportSha256'),('draws.tsv','drawsSha256')]:
        b=z.read(name); assert hashlib.sha256(b).hexdigest()==meta[key]; (work/name).write_bytes(b)
jdk=Path(subprocess.check_output(['/usr/libexec/java_home','-v','21'],text=True).strip())
stdlib=Path('/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc/lib/kotlin-stdlib.jar')
assert hashlib.sha256(stdlib.read_bytes()).hexdigest()==meta['stdlibSha256']
cp=os.pathsep.join(map(str,[work,work/'run.jar',work/'support.jar',stdlib]))
src=(old/'Freeze.java').read_text()
needle='0x5441494C42303032L};'
assert src.count(needle)==1
(work/'Freeze.java').write_text(src.replace(needle,'0x5441494C42303032L,0x513339344E455741L,0x513339344E455742L};'))
subprocess.run([jdk/'bin/javac','-cp',cp,'-d',work,raw,work/'Freeze.java'],check=True)
with gzip.open(old/'finalist-rounds.jsonl.gz','rt') as stream:
    hashes={(v['panel'],v['round']):v['poolHash'] for v in map(json.loads,stream)}
assert len(hashes)==1518
def run(job):
    panel,first=job; last=min(first+31,1253)
    def cached(r): return cache/f'{panel}-{r}.bin'
    if panel<6 and cache and all(cached(r).is_file() for r in range(first,last+1)):
        for r in range(first,last+1):
            b=cached(r).read_bytes()
            assert len(b)==96444 and hashlib.sha256(b[8:96008]).hexdigest()==hashes[panel,r]
            os.link(cached(r),work/cached(r).name)
    else:
        subprocess.run([jdk/'bin/java','-Xmx620m','-XX:ActiveProcessorCount=2','-cp',cp,'Freeze',work,
                        str(panel),str(first),str(last)],check=True)
        if panel<6:
            for r in range(first,last+1):
                assert hashlib.sha256((work/f'{panel}-{r}.bin').read_bytes()[8:96008]).hexdigest()==hashes[panel,r]
with ThreadPoolExecutor(max_workers=4) as workers:
    list(workers.map(run,[(p,r) for p in range(8) for r in range(1001,1254,32)]))
print('Verified previous 1,518 pools; froze 506 new-seed pools',flush=True)
