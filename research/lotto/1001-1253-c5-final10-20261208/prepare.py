from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib, json, os, subprocess, sys, zipfile

here=Path(__file__).resolve().parent
work=Path(sys.argv[1]).resolve()
prior=here.parent/'1001-1253-first160-coverage-20261208'
case394=here.parent/'1001-1253-case394-1000-20261208'
source_hashes=json.loads((prior/'summary.json').read_text())['sources']
extra=json.loads((prior/'followup.json').read_text())['sources']
assert hashlib.sha256((prior/'followup-rounds.bin.gz').read_bytes()).hexdigest()==extra['followup-rounds.bin.gz']
for file,expected in source_hashes.items():
    if file.endswith(('.cpp','.java','.zip','rounds.bin.gz')):
        assert hashlib.sha256((here.parent/file).read_bytes()).hexdigest()==expected
freeze=here.parent/'1001-1253-overlap50-tail1000-20261208'/'Freeze.java'
raw=here.parent/'1001-1253-raw-overlap-20261208'/'RawCases.java'
with zipfile.ZipFile(here.parent/'1001-1253-current-ten-20261207'/'source.zip') as z:
    meta=json.loads(z.read('manifest.json'))
    for name,key in [('run.jar','compiledSha256'),('support.jar','supportSha256'),('draws.tsv','drawsSha256')]:
        b=z.read(name);assert hashlib.sha256(b).hexdigest()==meta[key];(work/name).write_bytes(b)
text=freeze.read_text()
needle='0x5441494C42303032L};'
assert text.count(needle)==1
salts=[0x513339344E455741,0x513339344E455742,*range(0x46313630434F5631,0x46313630434F5635),
       *range(0x46343846494E3031,0x46343846494E3035)]
(work/'Freeze.java').write_text(text.replace(needle,'0x5441494C42303032L,'+','.join(hex(v)+'L' for v in salts)+'};'))
jdk=Path(subprocess.check_output(['/usr/libexec/java_home','-v','21'],text=True).strip())
stdlib=Path('/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc/lib/kotlin-stdlib.jar')
assert hashlib.sha256(stdlib.read_bytes()).hexdigest()==meta['stdlibSha256']
cp=os.pathsep.join(map(str,[work,work/'run.jar',work/'support.jar',stdlib]))
subprocess.run([jdk/'bin/javac','-cp',cp,'-d',work,raw,work/'Freeze.java'],check=True)
def generate(job):
    p,r=job
    subprocess.run([jdk/'bin/java','-Xmx620m','-XX:ActiveProcessorCount=2','-cp',cp,'Freeze',work,str(p),
                    str(r),str(min(1253,r+31))],check=True)
with ThreadPoolExecutor(max_workers=4) as ex:
    list(ex.map(generate,[(p,r) for p in range(12,16) for r in range(1001,1254,32)]))
print('Generated 1,012 new inputs',flush=True)
