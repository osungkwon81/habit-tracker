from panels import *
from fit import inputs
base=['기존','Q-L','D-X','D-V','H-V','G-grow']
os.chdir('extra')
Path('area').mkdir()
steps=[]
for p in range(3001,3011):
    ids=[str(names.index(k)) for k in base]
    src=f'area/{p}.dat'
    subprocess.run(['../measure',str(p),'150',src,*ids],check=True)
    x=np.fromfile(src,'<i4').reshape(150,13)
    y=inputs(p)
    assert np.array_equal(y['a'][:,0],x[:,11])
    z=np.concatenate([x,np.stack([y['a'],y['j']],axis=2).reshape(150,4)],axis=1)
    assert (z[:,2::2]>=z[:,0,None]).all()
    steps.append(z)
allarea=np.stack(steps)
rows=[['방식','구간','10게임 당첨 범위%','합산 당첨 범위%','기존 대비 합산 범위 차이%p','자체 범위가 줄어든 회차 전환 수','합산 범위가 줄어든 회차 전환 수']]
for j,k in enumerate(base+['G-fit','K-fit']):
    for l,r in [(0,50),(50,100),(100,150),(50,150),(0,150)]:
        v=allarea[:,l:r];x=v[:,:,2*j+1];y=v[:,:,2*j+2]
        rows.append([k,f'{l+1105}~{r+1104}',x.mean()/81450.6,y.mean()/81450.6,(y-v[:,:,2]).mean()/81450.6,(np.diff(x,axis=1)<0).sum(),(np.diff(y,axis=1)<0).sum()])
csvout('../결과/추가시드당첨범위.csv',rows)
