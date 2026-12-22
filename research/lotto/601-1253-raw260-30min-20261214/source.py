from pathlib import Path
import sys, hashlib, json, time, os, subprocess, shutil
HERE=Path(__file__).resolve().parent
WORK=Path(sys.argv[1])
PREV=HERE.parent/'321-1253-b032-final10-30min-20261214'
ORIG=HERE.parent/'601-1253-balanced-20min-20261214'
sys.path[:0]=[str(PREV),str(ORIG)]
import freeze
def prepare():
    old=json.loads((ORIG/'inputs.json').read_text())
    for name,h in old.items():
        if name.endswith('.kt'):
            p=ORIG/name if name=='BalancedReplay.kt' else freeze.data/name
            assert freeze.sha(p)==h
    text=(ORIG/'BalancedReplay.kt').read_text()
    assert text.count('(1L..32L)')==1
    with (HERE/'BalancedReplay.kt').open('x') as f:f.write(text.replace('(1L..32L)','(1L..128L)'))
    freeze.here=HERE
    freeze.prepare()
    now=json.loads((HERE/'inputs.json').read_text())
    for k in old:
        if k not in ['BalancedReplay.kt','balanced.jar']:assert old[k]==now[k]
    print('Generator and reference files matched',time.strftime('%H:%M:%S'),flush=True)
def roll(p):
    begin=time.monotonic()
    freeze.run(list(range(p,p+4)),1001,1253)
    print('DONE',p,time.strftime('%H:%M:%S'),round(time.monotonic()-begin,1),flush=True)
if __name__=='__main__':
    if sys.argv[2]=='start':
        prepare()
        freeze.run([2,3,4,5],601,1000)
        print("TRAIN RAW DONE",time.strftime("%H:%M:%S"),flush=True)
        for p in [2,74,78,82,86,90]:roll(p)
    else:
        for p in map(int,sys.argv[2:]):roll(p)
