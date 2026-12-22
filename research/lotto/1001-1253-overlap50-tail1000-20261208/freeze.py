from pathlib import Path
import concurrent.futures, hashlib, json, os, subprocess, sys, zipfile

here=Path(__file__).resolve().parent
old=here.parent/'1001-1253-raw-overlap-20261208'
work=Path(sys.argv[1]).resolve()
archive=here.parent/'1001-1253-current-ten-20261207'/'source.zip'
with zipfile.ZipFile(archive) as z:
    meta=json.loads(z.read('manifest.json'))
    app='app/src/main/java/com/habittracker/data/lotto/LottoLaboratoryPool.kt'
    assert z.read(app)==(here.parents[2]/app).read_bytes()
    for name,key in [('run.jar','compiledSha256'),('support.jar','supportSha256'),('draws.tsv','drawsSha256')]:
        blob=z.read(name)
        assert hashlib.sha256(blob).hexdigest()==meta[key]
        (work/name).write_bytes(blob)
assert hashlib.sha256((old/'RawCases.java').read_bytes()).hexdigest()==json.loads((old/'summary.json').read_text())['sources'][str((old/'RawCases.java').relative_to(here.parent))]
jdk=Path(subprocess.check_output(['/usr/libexec/java_home','-v','21'],text=True).strip())
stdlib=Path('/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc/lib/kotlin-stdlib.jar')
assert hashlib.sha256(stdlib.read_bytes()).hexdigest()==meta['stdlibSha256']
cp=os.pathsep.join(map(str,[work,work/'run.jar',work/'support.jar',stdlib]))
subprocess.run([jdk/'bin/javac','-cp',cp,'-d',work,old/'RawCases.java',here/'Freeze.java'],check=True)
def run(task):
    panel,start=task
    subprocess.run([jdk/'bin/java','-Xmx620m','-XX:ActiveProcessorCount=2','-cp',cp,'Freeze',work,
                    str(panel),str(start),str(min(start+31,1253))],check=True)
    print(panel,start,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(run,[(p,r) for p in range(6) for r in range(1001,1254,32)]))
