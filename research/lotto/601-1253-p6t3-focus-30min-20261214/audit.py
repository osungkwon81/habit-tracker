from deliver import *
import zipfile
def verify(tag,guard,brute):
    prefix=tag+('-guard' if guard else '')
    wait=time.monotonic()
    name=HERE/(prefix+'.npz')
    while not name.exists() or not zipfile.is_zipfile(name):
        if time.monotonic()-wait>600:raise TimeoutError(prefix)
        time.sleep(2)
    time.sleep(.3)
    data=np.load(name)
    r=data['rounds']
    n=len(r)
    masks=data['games'].reshape(n,-1,10)
    coverage=data['fair'].reshape(n,-1)
    grades=data['grades'].reshape(n,-1,10)
    assert np.array_equal(results(masks,r),grades)
    # Validate every final layout and exhaust all possible main-number draws on one row per rule in each panel group.
    f=WORK/(prefix+'.check');out=WORK/(prefix+'.tested')
    cached=out.exists()
    if not cached:
        with f.open('xb') as h:masks.tofile(h)
        subprocess.run([WORK/'count',f,out,'1271','16'],check=True)
    values=np.fromfile(out,'i4').reshape(n,-1);assert np.array_equal(values,coverage)
    checked=0
    if brute:
        ii=np.arange(masks.shape[1]);jj=(ii*97+43+int(cached))%n
        inp=''.join('1001 '+' '.join(map(str,row))+'\n' for row in masks[jj,ii])
        test=subprocess.run([WORK/'check'],input=inp,text=True,capture_output=True,check=True)
        assert np.array_equal(np.array(test.stdout.split(),dtype='i4'),coverage[jj,ii]);checked=len(ii)
    if not guard:
        packed=masks.reshape(n,6,6,7,10)[:,:,:,3:6,:]
        assert np.all(np.bitwise_or.reduce(packed,axis=-1)==(1<<45)-1)
        for a in range(10):
            for b in range(a):assert np.all(np.bitwise_count(packed[...,a]&packed[...,b])<=1)
    print('verified',prefix,'layouts',values.size,'all draws',checked,time.strftime('%H:%M:%S'),flush=True)
    return [prefix,values.size,checked,digest(name)]
if __name__=='__main__':
    guard=sys.argv[2]=='guard'
    checked=[]
    for tag in ['learn',*PRIMARY,*EXTRA,'early']:
        checked.append(verify(tag,guard,tag in ('x2','early','x94')))
    with (HERE/('guard-audit.json' if guard else 'core-audit.json')).open('x') as h:json.dump(checked,h,indent=1)
