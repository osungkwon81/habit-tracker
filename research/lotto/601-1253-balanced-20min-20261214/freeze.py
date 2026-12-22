from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib, json, os, subprocess, sys, time, zipfile

here = Path(__file__).resolve().parent
root = here.parents[2]
work = Path(sys.argv[1])
old = here.parent / '1001-1253-current-ten-20261207'
data = root / 'app/src/main/java/com/habittracker/data/lotto'
studio = Path('/Applications/Android Studio 3.app/Contents')
compiler = studio / 'plugins/Kotlin/kotlinc'
stdlib = compiler / 'lib/kotlin-stdlib.jar'
jsonjar = studio / 'plugins/grazie/lib/org.json-json.jar'
android = Path.home() / 'Library/Android/sdk/platforms/android-35/android.jar'
jdk = Path(subprocess.check_output(['/usr/libexec/java_home','-v','21'],text=True).strip())
classes = root / 'app/build/tmp/kotlin-classes/debug'
jar = work / 'balanced.jar'
support = work / 'support.jar'
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def prepare():
    with zipfile.ZipFile(old/'source.zip') as z:
        meta=json.loads(z.read('manifest.json'))
        for name,key in [('draws.tsv','drawsSha256'),('support.jar','supportSha256')]:
            (work/name).write_bytes(z.read(name))
            assert sha(work/name)==meta[key]
    src = [data/(n+'.kt') for n in ['LottoNumberGenerator','LottoHedgePool','LottoLaboratoryPool',
           'LottoRoundPortfolio','LotteryPrizeDiagnostics','LottoDesignRecordJson']]+[here/'BalancedReplay.kt']
    assert sha(data/'MiddleFrequencyGapComparison.kt')==meta['sourceHashes']['MiddleFrequencyGapComparison.kt']
    print('Compile current generator',time.strftime('%H:%M:%S'),flush=True)
    subprocess.run([compiler/'bin/kotlinc','-jvm-target','17','-module-name','balanced_replay',f'-Xfriend-paths={classes}',
                    '-classpath',os.pathsep.join(map(str,[classes,jsonjar,android])),*src,'-d',jar],
                   env={**os.environ,'JAVA_HOME':str(jdk)},check=True)
    files=src+[jar,support,work/'draws.tsv',stdlib,jsonjar,data/'MiddleFrequencyGapComparison.kt',data/'LotteryPatternEvolution.kt']
    (here/'inputs.json').write_text(json.dumps({p.name:sha(p) for p in files},indent=2)+'\n')
    with zipfile.ZipFile(here/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in src+[jar,support,work/'draws.tsv',here/'inputs.json']:
            z.write(p,p.name)

def generate(job):
    panel,first,last = job
    start=time.monotonic()
    cp=os.pathsep.join(map(str,[jar,support,jsonjar,stdlib,android]))
    subprocess.run([jdk/'bin/java','-Xmx800m','-XX:ActiveProcessorCount=2','-cp',cp,
        'com.habittracker.data.lotto.BalancedReplayKt',work,str(panel),str(first),str(last)],check=True)
    print(panel,first,last,round(time.monotonic()-start,1),time.strftime('%H:%M:%S'),flush=True)

def run(panels,a,b):
    jobs=[(p,r,min(r+49,b)) for r in range(a,b+1,50) for p in panels]
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(generate,jobs))

if __name__=='__main__':
    if sys.argv[2]=='base':
        prepare()
        generate((0,601,625))
        with ThreadPoolExecutor(max_workers=4) as ex:
            list(ex.map(generate,[(0,626,650),(1,601,650)] + [(p,r,r+49) for r in range(651,1001,50) for p in (0,1)]))
        run([0,1],1001,1253)
        run([2,3,4,5],1001,1253)
    else:
        run([int(p) for p in sys.argv[2].split(',')],int(sys.argv[3]),int(sys.argv[4]))
