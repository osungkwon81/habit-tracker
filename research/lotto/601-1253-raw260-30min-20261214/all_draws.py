from extcalc import *
from report import saveCsv
import math
def compute():
    subprocess.run(['clang++','-O3','-std=c++17','-mcpu=native',HERE/'all_draws.cpp','-o',WORK/'all-draws'],check=True)
    ref=np.load(HERE/'ref2.npz')
    rate=np.load(HERE/'hx2-out.npz')
    new=np.load(HERE/'x2-results.npz')
    names=['현행','기존 M021','기존 Z1','앱 균등 자동','P3T2 + Q','P6T3 + M021','P6T3 + Q','H50 + Z1']
    a,b=[new['cases'].tolist().index(k) for k in [14,27]]
    def data(key):
        return np.stack([*(ref[key][:253,i] for i in range(4)),new[key][:253,a,2],new[key][:253,b,0],
                     new[key][:253,b,2],rate[key][:253,3,1]],axis=1)
    mask=data('games');fair=data('fair')
    assert mask.shape==(253,8,10)
    tic=time.monotonic()
    d=[]
    for j in range(len(names)):
        path=WORK/f'all-{j}'
        out=WORK/f'all-{j}.out'
        mask[:,j].tofile(path)
        subprocess.run([WORK/'all-draws',path,out],check=True)
        hist=np.fromfile(out,'<i4').reshape(253,4,11)
        assert np.array_equal(D-hist[:,0,0],fair[:,j])
        assert np.all(hist.sum(-1)==D)
        assert np.all((hist@np.arange(11))==np.array([194130,11350,235,1])*10)
        d.append(hist)
        print('all draws',names[j],round(time.monotonic()-tic,2),time.strftime('%H:%M:%S'),flush=True)
    distribution=np.stack(d,1)
    assert np.all(distribution[:,6,1:,2:]==0)
    assert np.all(distribution[:,6]==distribution[0,6])
    save('시드2전수검산',hist=distribution,rows=names)
    agg=distribution.mean(0)
    lines=[['방식','시드','회차','5등이상 한 장 이상%','5등이상 두 장 이상%','4등이상 한 장 이상%','3등이상 한 장 이상%','1등 한 장 이상%']]
    for title,v in zip(names,agg):
        p=100*(1-v[:,0]/D)
        lines.append([title,2,253,p[0],100*v[0,2:].sum()/D,*p[1:]])
    saveCsv('시드2전수검산',lines)
    print('P6T3 Q',distribution[0,6].tolist())
if __name__=='__main__':compute()
