from ws import *
from functools import lru_cache
@lru_cache(maxsize=1)
def originals():
    return prior_data()
def best(scores,second):
    return np.argmax(np.where(scores==scores.max(-1,keepdims=True),second,-1),axis=-1)
def take(values,index):
    return values[np.arange(len(index))[:,None],np.arange(index.shape[1])[None,:],index]
def levels(g,t):
    mat=np.bitwise_count(g&t[None,:,0,None])
    bonus=(g&t[None,:,1,None])>0
    return np.where(mat<3,0,np.where(mat==6,5,np.where(mat==5,3+bonus,mat-2))).astype('u1')
def finger(g):
    h=np.zeros(g.shape[:-1],dtype='u8')
    for z in np.moveaxis(g,-1,0):
        q=z+np.uint64(0x9e3779b97f4a7c15)
        q=(q^(q>>30))*np.uint64(0xbf58476d1ce4e5b9)
        q=(q^(q>>27))*np.uint64(0x94d049bb133111eb)
        h^=q^(q>>31)
    return h
def fingerprint(buf):
    return hashlib.sha256(np.ascontiguousarray(buf).tobytes()).hexdigest()
class Bank:
    def __init__(self,regime=0,final=False,selected=None):
        self.regime=regime
        self.length=150 if final else 100
        self.indices=list(selected) if selected is not None else (probe if regime else list(range(81))) if final else (probe[:50] if regime else list(range(71)))
        if not final:assert max(self.indices)<71
        s,truth,u,m,ix=originals()
        self.anchor=s['anchor'][self.indices,:self.length]
        self.fixed=s['fixed'][self.indices,:self.length]
        self.salt=s['seed'][self.indices,:self.length]
        self.win=truth[:self.length]
        self.n=len(self.indices)
        self.shape=(self.n,self.length)
        self.seed=[seeds[j] for j in self.indices]
        if regime:
            check=read(path(regime)/'원본완료.json')['files']
            folder=Path('work')/f'w{regime}united'
        else:
            check=read(old/'work/united/done.json')['files']
            folder=old/'work/united'
        data=np.empty((*self.shape,244),dtype=o.typ)
        for i,k in enumerate(self.seed):
            f=folder/f'{k}.bin'
            rec=check[str(k)]
            assert sha(f)==(rec['united']['hash'] if regime else rec['exact'])
            raw=np.fromfile(f,o.dataTypeFor(244),count=self.length)
            assert (raw['basis']['qty']==12000).all()
            data[i]=raw['options']
        self.g=data['g'];self.v=data['v']
        self.a=self.v[...,0];self.j=self.v[...,1]
        self.fw=self.select(100,148,30,-9999999)
        self.sa=self.select(0,244,0,4800)
        self.fcard=take(self.g,self.fw)
        self.scard=take(self.g,self.sa)
        self.fgrade=levels(self.fcard,self.win).max(-1)
        self.sgrade=levels(self.scard,self.win).max(-1)
        toggle=np.zeros_like(self.fgrade,dtype=bool)
        for j in range(1,self.length):
            toggle[:,j]=np.where(toggle[:,j-1],self.sgrade[:,j-1],self.fgrade[:,j-1])>0
        self.wid=np.where(toggle,self.sa,self.fw)
        self.wcard=take(self.g,self.wid)
        self.refcards=[m['g'][self.indices,:self.length,0,0],self.wcard,self.scard,m['g'][self.indices,:self.length,3,0]]
        if not regime:self.refcards.append(m['g'][self.indices,:self.length,4,0])
        self.ref=np.stack([levels(t,self.win).max(-1) for t in self.refcards],axis=-1)
        assert np.array_equal(self.ref[:,:,0],u['h'][self.indices,:self.length,0])
        if not regime:
            assert np.array_equal(self.fw,ix[self.indices,:self.length,1,0])
            assert np.array_equal(self.sa,ix[self.indices,:self.length,2,0])
            assert np.array_equal(self.ref,u['h'][self.indices,:self.length])
            assert np.array_equal(self.wid,u['src'][self.indices,:self.length,1])
        self.anchorwin=(np.bitwise_count(self.anchor&self.win[None,:,0,None])>=3).any(2)
        self.taxis=np.broadcast_to(np.arange(self.length)[None,:],self.shape)
    def select(self,lo,hi,weight,limit):
        a=self.a[...,lo:hi];j=self.j[...,lo:hi]
        value=10*a+weight*j
        if limit>=0:
            ok=j>=self.j[:,:,:1]-limit
            value=np.where(ok,value,-(self.j[:,:,:1]-j))
        return lo+best(value,j)
    def cards(self,index):return take(self.g,index)
    def area(self,index):return take(self.v,index)
def cache_test():
    b=Bank(0,False)
    conf=read(old/'고정메뉴.json')
    assert b.shape==(71,100)
    assert np.all(np.diff(np.sort(b.wcard),axis=-1)>0)
    print('refs',b.shape,[(keys[k],int((b.ref[:,:,k]>0).sum())) for k in range(5)],stamp())
    save('기준확인.json',dict(when=time.time(),source=sha('bank.py'),ref=fingerprint(b.ref),fw=fingerprint(b.fcard),sa=fingerprint(b.scard),prior=sha(old/'고정메뉴.json'),train=100))
if __name__=='__main__':cache_test()
