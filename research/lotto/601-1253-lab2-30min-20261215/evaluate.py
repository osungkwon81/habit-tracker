from protocol import *
import sys
work=Path(sys.argv[1])
Path('results').mkdir(exist_ok=True)
def wait(p):
    while True:
        z=ready(p)
        if z:return z
        if time.time()-int(Path('start.utc').read_text())>1720:raise TimeoutError(p)
        time.sleep(2)
def run(p):
    info=wait(p)
    data=score(work,p,info)
    print(utc(),p,len(data['round']),digest(f'results/p{p:02d}.npz'),flush=True)
def sources(names):
    return {k:digest(k) for k in names}
if not Path('short.json').exists():
    save('scoring-lock.json',dict(utc=utc(),sources=sources(['draw-lock.json','protocol.py','evaluate.py','설계.md'])))
    for p in range(1,5):run(p)
    learn=rates(range(1,5))
    save('short.json',dict(utc=utc(),ids=short(learn),sources=sources(['scoring-lock.json',*[f'results/p{p:02d}.npz' for p in range(1,5)]])))
if not Path('fixed.json').exists():
    for p in range(5,9):run(p)
    learn=rates(range(1,5));valid=rates(range(5,9))
    ids=select(learn,valid,obj('short.json')['ids'])
    save('fixed.json',dict(utc=utc(),ids=ids,labels=[case(i) for i in ids],
        learn=learn[:,[0,K]+ids],valid=valid[:,[0,K]+ids],
        sources=sources(['draw-lock.json','short.json','protocol.py','evaluate.py','설계.md',*[f'results/p{p:02d}.npz' for p in range(1,9)]])))
ids=fixed()
for p in range(9,49):
    if not Path(f'results/p{p:02d}.npz').exists():run(p)
