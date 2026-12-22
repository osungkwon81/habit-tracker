from rank import *
# Additional diagnostic only. Swap native B032 for S5 on the identical current pool with native app scores.
dtype=np.dtype([('raw','<u8',12000),('picks',C,8)])
def bridge(p):
    start=time.monotonic()
    tag=f'panel{p}'
    while not (HERE/(tag+'-deep.npz')).exists():
        if time.monotonic()-start>560:raise TimeoutError(p)
        time.sleep(4)
    t=time.monotonic()
    name=f'control{p}'
    rows=np.empty((4,253),RECS)
    for j,i in enumerate(range(p,p+4)):
        output=np.memmap(WORK/f'{tag}-{i}.raw',dtype=dtype,mode='r',shape=(253,16))
        for k,r in enumerate(range(1001,1254)):
            src=np.fromfile(WORK/f'{i}-{r}.bin',POOL)[0]
            chosen=output[k,0]['picks'][5]['idx']
            assert np.array_equal(src['features']['mask'],output[k,0]['raw'])
            assert len(np.unique(chosen))==260
            subset=src['features'][chosen]
            assert src['seed']==seed_for(i,r)
            rows[j,k]=(src['seed'],subset['mask'],subset['scores'][:,:4])
        rows[j].tofile(WORK/f'{name}-{i}.in')
    out=np.concatenate([deep((name,i,1001,1253)) for i in range(p,p+4)])
    assert (out['ix']<260).all() and (np.diff(np.sort(out['ix']),axis=-1)>0).all()
    games=rows.reshape(-1)['balls'][np.arange(1012)[:,None,None],out['ix']]
    fair=count(games,name)
    assert np.array_equal(out['area'],fair)
    with np.load(HERE/(tag+'.npz')) as data:
        rounds=data['rounds']
        assert np.array_equal(data['games'][:,ALL.index(5),1],games[:,0])
        save(name,rounds=rounds,games=games,fair=fair,grades=results(games,rounds))
    print('S5 control',p,'elapsed',round(time.monotonic()-t,1),time.strftime('%H:%M:%S'),flush=True)
if __name__=='__main__':
    for p in P:bridge(p)
