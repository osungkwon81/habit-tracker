from extra_pick import *
def sample(p,i):
    pre=['','추가'][i]
    keys=finalists(p)
    s,x=getnew(keys,i)
    begin=np.arange(150,dtype=float)-74.5
    w=begin*100/np.dot(begin,begin)
    rows=[]
    for j,key in enumerate(keys):
        v=x['v'][:,:,j,:].astype('i8')
        z=v.reshape(len(s),3,50,2).sum(axis=2)
        d1=z[:,1]-z[:,0];d2=z[:,2]-z[:,1]
        asc=(d1>0)&(d2>0)
        slope=(w@v)*(100/N)
        assert np.allclose(slope.mean(0),(w@v.mean(0))*(100/N),atol=1e-10)
        rows.append([key,len(s),*asc.sum(0),asc.all(1).sum(),*(d2>0).sum(0),(d2>0).all(1).sum(),*slope.mean(0),(slope>0).all(1).sum()])
        if key==p['goals']['main']:print(rows[-1])
    extended(pre+'시드별추세',['방식 시드수 세구간자체상승 세구간합산상승 세구간동반상승 중기대비최근자체상승 중기대비최근합산상승 중기대비최근동반상승 자체100회당선형변화%p 합산100회당선형변화%p 두기울기양수시드'.split()]+rows)
if __name__=='__main__':
    p=waitExt()
    for i in (0,1):sample(p,i)
