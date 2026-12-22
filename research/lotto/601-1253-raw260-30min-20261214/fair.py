from rank import *
for p in P:
    tag=f'panel{p}'
    t=time.monotonic()
    while not (HERE/(tag+'-deep.npz')).exists():
        if time.monotonic()-t>540:raise TimeoutError(p)
        time.sleep(3)
    t=time.monotonic()
    with np.load(HERE/(tag+'.npz')) as f,np.load(HERE/(tag+'-deep.npz')) as deep:
        games=f['games']
        val=count(games,tag+'-fair')
        for j,c in enumerate(deep['cases']):
            assert np.array_equal(val[:,ALL.index(c),1],deep['fair'][:,j,0])
        area=np.bitwise_count(np.bitwise_or.reduce(games,axis=-1))
        save(tag+'-fair',cases=ALL,area=area,fair=val)
        print('coverage checks',p,len(games)*128*2,'elapsed',round(time.monotonic()-t,1),time.strftime('%H:%M:%S'),flush=True)
