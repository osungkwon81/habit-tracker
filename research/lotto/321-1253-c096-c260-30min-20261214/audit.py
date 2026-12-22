from supplement import *
def verify(tag):
    start=time.time()
    while not (HERE/f'{tag}-deep.npz').exists():
        if time.time()-start>670:raise TimeoutError(tag)
        time.sleep(5)
    d,x,p,c,cards=fetch(tag)
    y,z=[np.load(HERE/f'{tag}-{suffix}.npz') for suffix in ('rare','deep')]
    ix=np.concatenate([y['picks'],z['picks']],axis=1)
    extra=p['group'][np.arange(len(ix))[:,None,None],ix]
    allgames=np.concatenate([cards,extra],axis=1)
    grades=np.concatenate([d['grades'],x['grades'],c['grades'][:,[96,0,261,262,263]],y['grades'],z['grades']],axis=1)
    cover=np.concatenate([np.load(HERE/f'{tag}-fair.npy'),y['cover'],z['cover']],axis=1)
    assert allgames.shape==(1012,143,10)
    assert (cover[:,[0]]<=cover[:,113:134]).all() and (cover[:,[0]]<=cover[:,139:]).all()
    assert np.all(np.diff(cover[:,[0,128,129,130,131,139,141]],axis=1)>=0)
    assert np.all(np.diff(np.sort(allgames,axis=-1),axis=-1)>0)
    assert np.all(np.bitwise_count(allgames)==6)
    nums=DRAWS[p['rounds']-1,1:].astype('u8')
    matching=np.zeros_like(allgames,dtype='u1')
    for j in range(6):
        matching+=((allgames>>(nums[:,j,None,None]-1))&1).astype('u1')
    bonus=((allgames>>(nums[:,6,None,None]-1))&1)>0
    grade=np.select([(matching==3),(matching==4),(matching==5)&~bonus,(matching==5)&bonus,matching==6],[5,4,3,2,1],0)
    assert np.array_equal(grade,grades)
    groups=[0,21,89,128,131,134,141,142]
    hand=[(int(19+17*(i%10)+i*253),j) for i in range(4) for j in groups]
    cases=''.join('1001 '+' '.join(map(str,allgames[i,j]))+'\n' for i,j in hand)
    test=subprocess.run([WORK/'cover'],input=cases,capture_output=True,text=True,check=True)
    assert [int(s) for s in test.stdout.split()]==[int(cover[i,j]) for i,j in hand]
    hashes=json.loads(gzip.decompress((refdir(tag)/f'{tag}-hashes.json.gz').read_bytes()))
    histories=[f'{t}:{",".join(map(str,a[1:7]))}:{a[7]}' for t,a in enumerate(DRAWS,1)]
    wanted={t:hashlib.sha256('|'.join(reversed(histories[:t-1])).encode()).hexdigest() for t in range(1001,1254)}
    assert len(hashes)==1012
    for i,(panel,t,sd,h,source,subset) in enumerate(hashes):
        assert wanted[t]==h and seed_for(panel,t)==sd and sd==p['seed'][i]
        assert t==p['rounds'][i] and panel==p['panels'][i]
    assert freeze.sha(WORK/f'{tag}.dat')==str(d['inputs'])
    return dict(tag=tag,rows=1012,games=allgames.size,brute=len(hand))
if __name__=='__main__':
    for arg in sys.argv[2:]:
        if arg=='main':tags=OLD+NEW
        else:tags=GROUPS[arg]
        summaries=[]
        for tag in tags:
            summaries.append(verify(tag))
            if len(summaries)%4==0:print('verified',arg,len(summaries),flush=True)
        jsonwrite(arg+'-audit.json',dict(items=summaries,gradeCount=sum(t['games'] for t in summaries),brute=sum(t['brute'] for t in summaries)))
