"""Desktop replay of the Android raw generator; no Android build or phone state required."""
import hashlib
import json
import os
import random
import re
import statistics
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
DOMAIN = RESEARCH.parents[1] / 'app/src/main/java/com/habittracker/data/lotto'
SOURCES = [DOMAIN / 'LottoHedgePool.kt', DOMAIN / 'LottoLaboratoryPool.kt', HERE / 'Rank.kt']
HISTORY = RESEARCH / '1239-1250-design-20261130/draws.tsv'
PRIOR = RESEARCH / '1001-1250-raw10-donors-95998-seven-three-20261206/run-20261206T134104Z-3857ba8f/plan.json'
EXTRA = {
    1251: ([14,18,19,29,40,45,1], 'https://www.newsis.com/view/NISX20261121_0003877831'),
    1252: ([9,19,23,28,33,44,43], 'https://www.yna.co.kr/view/AKR20261128051800002'),
}
K = 3600
N = 12000

def sha(data):
    return hashlib.sha256(data).hexdigest()

def digest_masks(values):
    return sha(b''.join(m.to_bytes(8,'little') for m in values))

def grade(mask, main, bonus):
    matched = (mask & main).bit_count()
    if matched == 6: return 1
    if matched == 5: return 2 if (mask & bonus) else 3
    if matched == 4: return 4
    if matched == 3: return 5
    return 0

def counts(grades):
    return [grades.count(i) for i in range(1,6)]

def generate(seeds, history, tmp):
    installations = [p.parent for p in Path('/Applications').glob('Android Studio*.app/Contents/plugins/Kotlin/kotlinc/build.txt')]
    compiler_root = max(installations,key=lambda p: tuple(map(int,re.match(r'[0-9.]+',(p/'build.txt').read_text())[0].split('.'))))
    java_home = Path(subprocess.check_output(['/usr/libexec/java_home','-v','21'],text=True).strip())
    jar = tmp / 'rank.jar'
    subprocess.run([compiler_root/'bin/kotlinc','-jvm-target','17',*SOURCES,'-d',jar],
                   env={**os.environ,'JAVA_HOME':str(java_home)},check=True)
    jobs = []
    payload = []
    for draw in sorted(EXTRA):
        past = [history[t][:6] for t in range(draw-1,draw-313,-1)]
        for salt in seeds:
            seed = (0x541936faa08b + draw*1000003)^salt
            jobs.append((draw,seed))
            payload.append(f'{draw} {seed}')
            payload.extend(' '.join(map(str,row)) for row in past)
    recorded = subprocess.run([java_home/'bin/java','-Xmx1g','-cp',os.pathsep.join(map(str,(jar,compiler_root/'lib/kotlin-stdlib.jar'))),
                              'com.habittracker.data.lotto.RankKt'],input='\n'.join(payload)+'\n',text=True,stdout=subprocess.PIPE,check=True)
    samples = []
    for (draw,seed),line in zip(jobs,recorded.stdout.splitlines(),strict=True):
        d,s,*order = map(int,line.split())
        assert (d,s)==(draw,seed) and len(order)==len(set(order))==N
        control_seed = int(sha(f'case10-score-uniform-v1/{draw}/{seed}'.encode()),16)
        uniform = random.Random(control_seed).sample(sorted(order),K)
        samples.append((draw,seed,order,uniform))
    return samples, sha(jar.read_bytes())

def evaluate(rows):
    n = len(rows)
    result = {}
    for kind in ('top','sample','expected'):
        if kind == 'expected':
            wins = sum(sum(r['all']) for r in rows)*K/N
        else:
            wins = sum(sum(r[kind]) for r in rows)
        result[kind] = dict(hits=wins,games=n*K,per3600=wins/n,percent=100*wins/(n*K))
    result['differenceFromExpectedPp'] = result['top']['percent'] - result['expected']['percent']
    result['differenceFromSamplePp'] = result['top']['percent'] - result['sample']['percent']
    result['decileHits'] = [sum(r['decileHits'][j] for r in rows) for j in range(10)]
    return result

def main():
    manifest = json.loads(PRIOR.read_text())
    assert sha(HISTORY.read_bytes()) == manifest['rawInputSha256']
    history = {}
    for row in HISTORY.read_text().splitlines():
        d,*balls = map(int,row.split())
        history[d] = balls
    assert list(history)==list(range(1,1251))
    history.update({d:balls for d,(balls,_) in EXTRA.items()})
    assert all(len(b)==len(set(b))==7 and all(1<=v<=45 for v in b) for b in history.values())
    seeds = manifest['referenceSeeds']+manifest['freshSeeds']
    with tempfile.TemporaryDirectory(prefix='case10-score-') as tmp:
        batches,binary = generate(seeds,history,Path(tmp))
    rows = []
    for draw,seed,order,uniform in batches:
        balls = history[draw]
        main_mask = sum(1<<(x-1) for x in balls[:6])
        bonus_mask = 1<<(balls[6]-1)
        all_grades = [grade(m,main_mask,bonus_mask) for m in order]
        rows.append(dict(draw=draw,seed=seed,through=draw-1,orderSHA256=digest_masks(order),
                         uniformSHA256=digest_masks(uniform),all=counts(all_grades),top=counts(all_grades[:K]),
                         sample=counts([grade(m,main_mask,bonus_mask) for m in uniform]),
                         decileHits=[sum(bool(v) for v in all_grades[i:i+1200]) for i in range(0,N,1200)]))
    by_draw = {d:evaluate([r for r in rows if r['draw']==d]) for d in EXTRA}
    result = dict(status='complete',targetDraws=list(EXTRA),distinctDrawCount=len(EXTRA),seeds=seeds,rawSize=N,size=K,
                  implementation='앱 Kotlin generate의 전체 원본 공통 순위, 압축 미호출',
                  results=by_draw,combined=evaluate(rows),rows=rows,gradeOrder=[1,2,3,4,5],
                  sourceSha256={p.name:sha(p.read_bytes()) for p in [*SOURCES,Path(__file__),HERE/'plan.md',HISTORY,PRIOR]},
                  jarSha256=binary,winning={d:dict(numbers=b,source=url) for d,(b,url) in EXTRA.items()})
    filename=HERE/'results.json'
    with filename.open('x') as out:
        json.dump(result,out,indent=2,ensure_ascii=False)
        out.write('\n')
    print(json.dumps([by_draw,result['combined']],ensure_ascii=False))

if __name__=='__main__': main()
