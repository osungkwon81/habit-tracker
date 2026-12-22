from rank import *
def freeze():
    frozen=json.loads((HERE/'locked.json').read_text())
    for k,v in frozen['source'].items():assert checked((HERE/k).read_bytes())==v
    return sorted(set(frozen['leaders']))
def complex_cases(p,tag,targets,threads):
    t=time.monotonic()
    with np.load(HERE/f'{tag}.npz') as file:
        allGames=file['games'];rounds=file['rounds'];cases=file['cases'].tolist()
    jobs=[(f'{tag}C{c}',i,1001,1253) for c in targets for i in range(p,p+4)]
    with ThreadPoolExecutor(max_workers=threads) as ex:
        output=np.array(list(ex.map(deep,jobs))).reshape(len(targets),1012,2)
    games=[]
    for c,record in zip(targets,output):
        inp=np.concatenate([np.fromfile(WORK/f'{tag}C{c}-{i}.in',RECS) for i in range(p,p+4)])
        assert (record['ix']<260).all() and (np.diff(np.sort(record['ix']),axis=-1)>0).all()
        g=inp['balls'][np.arange(len(rounds))[:,None,None],record['ix']]
        assert np.array_equal(g[:,0],allGames[:,cases.index(c),1])
        games.append(g)
    g=np.stack(games,1)
    fair=count(g,tag+'-deep')
    assert np.array_equal(fair,output['area'].transpose(1,0,2))
    assert np.all(np.bitwise_count(g)==6)
    save(tag+'-deep',games=g,grades=results(g,rounds),fair=fair,rounds=rounds,cases=targets)
    print('deep complete',p,'elapsed',round(time.monotonic()-t,1),time.strftime('%H:%M:%S'),flush=True)
def assess(p,targets):
    tag=f'panel{p}'
    t=time.monotonic()
    wait(p)
    run(tag,p,1001,1253,ALL,targets,4)
    while not (HERE/f'ref{p}.npz').exists():
        if time.monotonic()-t>530:raise TimeoutError(p)
        time.sleep(2)
    stream(tag,p,1001,1253,ALL,targets)
    complex_cases(p,tag,targets,4)
    print('DONE',p,round(time.monotonic()-t,1),time.strftime('%H:%M:%S'),flush=True)
if __name__=='__main__':
    targets=freeze()
    for p in sys.argv[2:]:assess(int(p),targets)
