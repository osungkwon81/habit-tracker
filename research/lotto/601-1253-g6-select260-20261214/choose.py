from replay import *
def protocol():
    sig=json.loads((HERE/'replay-build.json').read_text())
    assert sig['pre']==digest(WORK/'frozen.hpp')
    proof=compile_cpp((HERE/'select.cpp').read_text(),'choose')
    put('selection-lock.json',dict(when=now(),compiled=proof,sources={k:digest(HERE/k) for k in ['설계.md','select.cpp','choose.py','replay.py','replay-build.json']}))
def select(t):
    tag,p=t;path=work(tag,p);_,a,b,_=EXT[tag]
    tic=time.monotonic()
    complete=HERE/f'pool-{tag}-{p}.npz'
    import zipfile
    while not complete.exists() or not zipfile.is_zipfile(complete):
        if time.monotonic()-tic>1000:raise TimeoutError(tag)
        time.sleep(1)
    bank=path.with_suffix('.bank')
    assert digest(bank)==str(np.load(complete)['deckhash'])
    file=path.with_suffix('.idx')
    with file.open('xb') as f:subprocess.run([WORK/'choose',WORK/'draws.tsv',bank,str(p),str(a),str(b)],stdout=f,check=True)
    assert file.stat().st_size==(b-a+1)*504*544
    put(f'selected-{tag}-{p}.json',dict(hash=digest(file),when=now(),rows=b-a+1))
    print('created',tag,p,b-a+1,'×504',round(time.monotonic()-tic,2),now(),flush=True)
if __name__=='__main__':
    if sys.argv[2]=='design':
        protocol()
        job=pairs(['learn'])
    else:
        config=json.loads((HERE/'selection-lock.json').read_text())
        assert config['compiled'][1]==digest(WORK/'choose')
        for k,val in config['sources'].items():assert digest(HERE/k)==val
        job=pairs(TAGS[1:]) if sys.argv[2]=='remaining' else pairs(sys.argv[2].split(','))
    with ThreadPoolExecutor(max_workers=int(sys.argv[3])) as e:list(e.map(select,job))
