"""Build the research runner from the app source and execute fixed, disjoint round chunks."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DATA=ROOT/'app/src/main/java/com/habittracker/data/lotto'
NAMES=('LottoNumberGenerator','LottoHedgePool','LottoLaboratoryPool','LottoRoundPortfolio','LotteryPrizeDiagnostics','LottoDesignRecordJson')
SOURCES=[DATA/(name+'.kt') for name in NAMES]+[HERE/'Replay.kt']
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    work=Path(sys.argv[1])
    studio=Path('/Applications/Android Studio 3.app/Contents')
    compiler=studio/'plugins/Kotlin/kotlinc'
    jsonjar=studio/'plugins/grazie/lib/org.json-json.jar'
    jdk=Path(subprocess.check_output(['/usr/libexec/java_home','-v','21'],text=True).strip())
    stdlib=compiler/'lib/kotlin-stdlib.jar'
    classes=ROOT/'app/build/tmp/kotlin-classes/debug'
    android=Path.home()/'Library/Android/sdk/platforms/android-35/android.jar'
    jar=work/'run.jar'
    history=HERE.parent/'1239-1250-design-20261130/draws.tsv'
    previous=json.loads((HERE.parent/'1251-1252-case10-score-20261207/results.json').read_text())
    assert sha(history)==previous['sourceSha256']['draws.tsv']
    extra=[(int(d),*source['numbers']) for d,source in previous['winning'].items()]+[(1253,6,12,16,20,32,41,18)]
    (work/'draws.tsv').write_text(history.read_text().rstrip()+'\n'+''.join('\t'.join(map(str,row))+'\n' for row in extra))
    subprocess.run([compiler/'bin/kotlinc','-jvm-target','17','-module-name','lottery_replay',f'-Xfriend-paths={classes}',
                    '-classpath',os.pathsep.join(map(str,(classes,jsonjar,android))),*SOURCES,'-d',jar],
                   env={**os.environ,'JAVA_HOME':str(jdk)},check=True)
    subprocess.run(['clang++','-std=c++17','-O3',HERE/'coverage.cpp','-o',work/'coverage'],check=True)
    support=work/'support.jar'
    with zipfile.ZipFile(support,'x',zipfile.ZIP_DEFLATED) as z:
        for name in ('lotto/LotteryPatternModel','lotto/MiddleFrequencyGapComparison','lotto/LotteryResearchInput',
                     'lotto/LotteryProduct','local/entity/LottoDrawEntity','local/entity/PensionLotteryDrawEntity'):
            base=classes/'com/habittracker/data'/name
            for f in [base.with_suffix('.class'),*base.parent.glob(base.name+'$*.class')]:
                z.write(f,f.relative_to(classes))
    metadata=dict(drawsSha256=sha(work/'draws.tsv'),sourceHashes={p.name:sha(p) for p in
             [*SOURCES,DATA/'LotteryPatternEvolution.kt',DATA/'MiddleFrequencyGapComparison.kt',HERE/'plan.md',
              HERE/'run.py',HERE/'coverage.cpp',HERE.parent/'1001-1250-case10-exact-swap-20261207/optimizer.cpp']},
             compiledSha256=sha(jar),supportSha256=sha(support),stdlibSha256=sha(stdlib),jsonRuntimeSha256=sha(jsonjar),
             addedDraws=extra,source1253='https://www.yna.co.kr/view/AKR20261205051300002',
             first=1001,last=1253,throughModelRound=0,balancedPrior=32)
    (work/'manifest.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2))
    with zipfile.ZipFile(work/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in [*SOURCES,DATA/'LotteryPatternEvolution.kt',DATA/'MiddleFrequencyGapComparison.kt',
                  HERE/'run.py',HERE/'plan.md',HERE/'coverage.cpp',HERE.parent/'1001-1250-case10-exact-swap-20261207/optimizer.cpp']:
            z.write(p,p.relative_to(ROOT))
        for p in [jar,support,work/'draws.tsv',work/'manifest.json']: z.write(p,p.name)
    cp=os.pathsep.join(map(str,(jar,support,jsonjar,stdlib,android)))
    def run(job):
        index,first,last=job
        dest=work/f'{index}-{first}.jsonl'
        with (work/f'{index}-{first}.err').open('w') as err:
            subprocess.run([jdk/'bin/java','-XX:ActiveProcessorCount=2','-Xmx850m','-cp',cp,
                            'com.habittracker.data.lotto.ReplayKt',work/'draws.tsv',str(first),str(last),str(index),dest],
                           check=True,stderr=err)
        print(index,first,last,flush=True)
    jobs=[(s,a,min(a+25,1253)) for a in range(1001,1254,26) for s in range(2)]
    # Confirm all runtime dependencies using the first required round group, without a duplicate replay.
    run(jobs[0])
    with ThreadPoolExecutor(max_workers=4) as ex: list(ex.map(run,jobs[1:]))

if __name__=='__main__': main()
