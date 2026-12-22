"""Replay the archived app's lab generator and reuse the matching balanced and random games."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZipFile
import gzip
import hashlib
import json
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / '1001-1253-current-ten-20261207'

def prepare(work):
    with ZipFile(PREVIOUS / 'source.zip') as archive:
        meta = json.loads(archive.read('manifest.json'))
        for filename, key in [('run.jar', 'compiledSha256'), ('support.jar', 'supportSha256'), ('draws.tsv', 'drawsSha256')]:
            data = archive.read(filename)
            assert hashlib.sha256(data).hexdigest() == meta[key]
            (work / filename).write_bytes(data)
        app = 'app/src/main/java/com/habittracker/data/lotto/LottoLaboratoryPool.kt'
        assert archive.read(app) == (HERE.parents[2] / app).read_bytes()
    jdk = Path(subprocess.check_output(['/usr/libexec/java_home','-v','21'], text=True).strip())
    stdlib = Path('/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc/lib/kotlin-stdlib.jar')
    assert hashlib.sha256(stdlib.read_bytes()).hexdigest() == meta['stdlibSha256']
    cp = os.pathsep.join(map(str, [work, work/'run.jar', work/'support.jar', stdlib]))
    subprocess.run([jdk/'bin/javac','-cp',cp,'-d',work,HERE/'LabPools.java'], check=True)
    with gzip.open(PREVIOUS/'rounds.jsonl.gz','rt') as data, (work/'fixed.txt').open('w') as out:
        fixed = sorted(map(json.loads,data), key=lambda r:(r['seedIndex'],r['round']))
        assert [(r['seedIndex'],r['round']) for r in fixed] == [(s,r) for s in range(2) for r in range(1001,1254)]
        for row in fixed:
            assert row['through'] == row['round'] - 1
            print(row['seedIndex'],row['round'],*row['portfolios'][0],*row['portfolios'][2],file=out)
    def job(chunk):
        panel,first = chunk
        last = min(first+31,1253)
        subprocess.run([jdk/'bin/java','-Xmx650m','-XX:ActiveProcessorCount=2','-cp',cp,'LabPools',
                        work/'draws.tsv',str(panel),str(first),str(last),work],check=True)
        print('lab', panel, first, last, flush=True)
    with ThreadPoolExecutor(max_workers=4) as workers:
        list(workers.map(job,[(s,r) for r in range(1001,1254,32) for s in range(2)]))

if __name__ == '__main__':
    prepare(Path(sys.argv[1]).resolve())
