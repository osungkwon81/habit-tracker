from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib, json, gzip, os, subprocess, sys, zipfile

here=Path(__file__).resolve().parent
previous=here.parent/'1001-1253-case394-1000-20261208'
work=Path(sys.argv[1]).resolve()
cache=Path(sys.argv[2]).resolve()
ref=json.loads((previous/'summary.json').read_text())['sources']
def verify(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==ref[str(path.relative_to(here.parent))]
freeze=here.parent/'1001-1253-overlap50-tail1000-20261208'/'Freeze.java'
raw=here.parent/'1001-1253-raw-overlap-20261208'/'RawCases.java'
snapshot=here.parent/'1001-1253-current-ten-20261207'/'source.zip'
archive=previous/'finalist-rounds.jsonl.gz'
for f in [freeze,raw,snapshot,archive,previous/'family.cpp',freeze.with_name('compare.cpp')]:
    verify(f)
with gzip.open(archive,'rt') as f:
    for row in map(json.loads,f):
        src=cache/f"{row['panel']}-{row['round']}.bin"
        data=src.read_bytes()
        assert len(data)==96444 and hashlib.sha256(data[8:96008]).hexdigest()==row['poolHash']
        os.link(src,work/src.name)
with zipfile.ZipFile(snapshot) as z:
    manifest=json.loads(z.read('manifest.json'))
    for name,key in [('run.jar','compiledSha256'),('support.jar','supportSha256'),('draws.tsv','drawsSha256')]:
        data=z.read(name)
        assert hashlib.sha256(data).hexdigest()==manifest[key]
        (work/name).write_bytes(data)
jdk=Path(subprocess.check_output(['/usr/libexec/java_home','-v','21'],text=True).strip())
stdlib=Path('/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc/lib/kotlin-stdlib.jar')
assert hashlib.sha256(stdlib.read_bytes()).hexdigest()==manifest['stdlibSha256']
cp=os.pathsep.join(map(str,[work,work/'run.jar',work/'support.jar',stdlib]))
source=freeze.read_text()
needle='0x5441494C42303032L};'
assert source.count(needle)==1
(work/'Freeze.java').write_text(source.replace(needle,
    '0x5441494C42303032L,0x513339344E455741L,0x513339344E455742L,0x46313630434F5631L,0x46313630434F5632L};'))
subprocess.run([jdk/'bin/javac','-cp',cp,'-d',work,raw,work/'Freeze.java'],check=True)
def generate(job):
    p,r=job
    subprocess.run([jdk/'bin/java','-Xmx620m','-XX:ActiveProcessorCount=2','-cp',cp,'Freeze',work,str(p),str(r),str(min(r+31,1253))],check=True)
with ThreadPoolExecutor(max_workers=4) as e:
    list(e.map(generate,[(p,r) for p in (8,9) for r in range(1001,1254,32)]))
print('Verified 2,024 prior inputs and prepared 506 new inputs.')
