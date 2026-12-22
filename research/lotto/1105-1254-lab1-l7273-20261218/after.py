from wave import *
first,tag,program,m,workers=sys.argv[1:]
while not (work/f'runs/{first}/3010.json').exists():
    if time.time()>1797591000:raise TimeoutError(first)
    time.sleep(4)
for p in sum(groups,[]):
    z=file(first,p)
    assert sha(z)==read(z.with_suffix('.json'))['sha']
run(tag,program,int(m),int(workers))
