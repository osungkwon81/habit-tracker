from stats import *
work=Path(sys.argv[1])
rows=[]
for p in range(1,73):
    r=loadup(p)
    with Path(f'results/area-{p:02d}.npz').open('rb') as infile:
        main=np.load(infile)['picks']
    s=np.concatenate((r['ix'][:,[42,43]],main[:,[0]]),axis=1)
    for block in getblocks(p):
        k=block['block'];a,b=map(int,k.split('-')[1:])
        left=a-interval(p)[0];right=b-interval(p)[0]+1
        x=work/f'check-{k}.input';out=work/f'check-{k}.output'
        s[left:right].tofile(x)
        subprocess.run([work/'extra',work/f'raw-{k}.dat',x,out,'3'],check=True)
        u=np.fromfile(out,dtype='<i4').reshape(b-a+1,3,3)
        assert np.all(u[:,:2,1]==113500)
        with np.load(f'results/area-{p:02d}.npz') as f:assert np.array_equal(u[:,2],f['area'][left:right,0])
        rows.append(u)
data=np.concatenate(rows)
idx=[0,2328,4128,10200,19308]
ans={}
for name,start,end in zip(['탐색','선별','비교','추가','합산'],idx[:4]+[4128],idx[1:]+[19308]):
    ans[name]=data[start:end].mean(0)/81450.6
save('p21-areas.json',ans)
print('P21, V21, 현행',ans['합산'])
