from deliver import *
def run():
    subprocess.run(['clang++','-O3','-mcpu=native','-std=c++17',HERE/'paircheck.cpp','-o',WORK/'paircheck'],check=True)
    guards=lock_data()[1]
    titles=['P6T3 + M021','P6T3 + Q',*records,'A2B2 + M021','A3B1 + QV','A3B0 + M021','A3B0 + Q','G3 + '+guards['label'],'G3 + 절충 25%','G3 + 절충 50%','G3 + 절충 75%']
    rows=[['시드','비교','한 장 이상%','두 장 이상%','기존 M021과 동시%','기존 M021만%','후보만%','실제 동시','실제 기존만','실제 후보만']]
    aggregate=[]
    for p in (2,94):
        tag='x'+str(p)
        base=reference(tag);study=np.load(HERE/(tag+'.npz'))
        deep=np.load(HERE/(tag+'-guard.npz'))
        def arrange(k):
            s=study[k][:253];d=deep[k][:253]
            return np.stack((s[:,0,0,0],s[:,0,0,3],*[base[k][:253,i] for i in range(4)],s[:,2,2,0],s[:,3,1,4],s[:,3,0,0],s[:,3,0,3],d[:,guards['winner']],d[:,24],d[:,25],d[:,26]),axis=1)
        g=arrange('games')
        assert g.shape==(253,len(titles),10)
        expected=arrange('fair');hits=(arrange('grades')!=0).any(-1)
        pieces=[];tick=time.monotonic()
        for j in range(0,253,50):
            path=WORK/f'direct{p}-{j}'
            g[j:j+50].tofile(path);out=path.with_suffix('.res')
            subprocess.run([WORK/'paircheck',path,out,str(len(titles))],check=True)
            hist=np.fromfile(out,'i4').reshape(-1,len(titles),15)
            assert np.array_equal(D-hist[:,:,0],expected[j:j+50])
            assert np.all(hist[:,:,:11].sum(-1)==D) and np.all(hist[:,:,11:].sum(-1)==D)
            assert np.all(hist[:,:,:11]@np.arange(11)==1941300)
            assert np.all(hist[:,:,13:].sum(-1)==expected[j:j+50,0,None])
            assert np.all(hist[:,:,12::2].sum(-1)==expected[j:j+50])
            pieces.append(hist)
            print('exhaustive',p,min(253,j+50),round(time.monotonic()-tick,1),time.strftime('%H:%M:%S'),flush=True)
        dist=np.concatenate(pieces);aggregate.append(dist)
        for j,t in enumerate(titles):
            mu=dist[:,j].mean(0)*100/D
            a,b=hits[:,0],hits[:,j]
            rows.append([p,t,100-mu[0],100-mu[0]-mu[1],mu[14],mu[13],mu[12],int((a&b).sum()),int((a&~b).sum()),int((~a&b).sum())])
    rows_csv('전수대조',rows)
    save('exhaustive',bins=np.stack(aggregate),labels=titles)
if __name__=='__main__':run()
