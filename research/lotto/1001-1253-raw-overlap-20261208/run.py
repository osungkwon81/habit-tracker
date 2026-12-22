from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib, json, os, subprocess, sys, zipfile

here=Path(__file__).resolve().parent
work=Path(sys.argv[1]).resolve()
previous=here.parent/'1001-1253-current-ten-20261207'
with zipfile.ZipFile(previous/'source.zip') as archive:
    meta=json.loads(archive.read('manifest.json'))
    lab='app/src/main/java/com/habittracker/data/lotto/LottoLaboratoryPool.kt'
    assert (here.parents[2]/lab).read_bytes()==archive.read(lab)
    for name,key in [('run.jar','compiledSha256'),('support.jar','supportSha256'),('draws.tsv','drawsSha256')]:
        data=archive.read(name)
        assert hashlib.sha256(data).hexdigest()==meta[key]
        (work/name).write_bytes(data)
jdk=Path(subprocess.check_output(['/usr/libexec/java_home','-v','21'],text=True).strip())
stdlib=Path('/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc/lib/kotlin-stdlib.jar')
assert hashlib.sha256(stdlib.read_bytes()).hexdigest()==meta['stdlibSha256']
cp=os.pathsep.join(map(str,[work,work/'run.jar',work/'support.jar',stdlib]))
subprocess.run([jdk/'bin/javac','-cp',cp,'-d',work,here/'RawCases.java'],check=True)
def run(task):
    panel,start=task
    end=min(start+31,1253)
    subprocess.run([jdk/'bin/java','-Xmx650m','-XX:ActiveProcessorCount=2','-cp',cp,'RawCases',
                    work/'draws.tsv',str(panel),str(start),str(end),work],check=True)
    print(panel,start,end,flush=True)
if not any(work.glob('*.dat')):
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,[(p,r) for r in range(1001,1254,32) for p in range(2)]))
else:
    raise RuntimeError('Use a fresh scratch directory for generation')
