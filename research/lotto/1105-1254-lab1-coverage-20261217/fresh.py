from panels import *
from fit import inputs
import fit
from preselect import marks
def main():
    os.chdir('extra')
    keys=names+['G-fit','K-fit']
    choices=['기존','Q-L','D-X','D-V','H-V','G-grow','G-fit','K-fit']
    selected=[keys.index(x) for x in choices]
    group=[];counts=[]
    for p in range(3001,3011):
        while not Path(f'fixed/{p}.tsv').exists() and not Path('done').exists() and time.time()<int(sys.argv[1]):time.sleep(2)
        if not Path(f'fixed/{p}.tsv').exists():break
        subprocess.run(['../propose',str(p)],check=True)
        run(p)
        subprocess.run(['../fit-banks',str(p)],check=True)
        ab=inputs(p)
        assert (np.diff(ab['a'][:,0])>=0).all()
        g=selections(p)
        z=np.concatenate([g,ab['tickets']],axis=1)
        y=rate(z,truth[1104:],bonus[1104:])
        assert np.array_equal(y[:,:70],load(p)[0])
        for i in (70,71):
            assert (np.diff(np.sort(np.concatenate([g[:,0],g[:,1],z[:,i]],axis=1),axis=1),axis=1)>0).all()
        group.append(y);counts.append(p)
        with Path(f'fit/{p}.npz').open('xb') as f:np.savez_compressed(f,grades=y[:,70:])
        Path(f'scratch/fit-{p}.tmp').unlink()
        print(p,int(time.time()),flush=True)
    y=np.stack(group)
    own,both,solo,joint=marks(y)
    rows=[['방식','시드','회차','묶음','자체','자체%','기존 대비 차이%p','두 방식 실패','단독','합산','합산%','합산차이%p','5등','4등','3등','2등','1등']]
    for l,r in [(0,50),(50,100),(100,150),(50,150),(0,150)]:
        v=slice(l,r);n=len(counts)*(r-l)
        for i in selected:
            a=own[:,v,i].sum();u=solo[:,v,i].sum();total=joint[:,v,i].sum()
            assert total==both[:,v].sum()+u
            rows.append([keys[i],len(counts),f'{1105+l}~{1104+r}',n,a,round(100*a/n,6),round(100*(a-own[:,v,2].sum())/n,6),n-both[:,v].sum(),u,total,round(100*total/n,6),round(100*(u-solo[:,v,2].sum())/n,6),*y[:,v,i].sum((0,1),dtype='i8')])
    csvout(Path('../결과/추가시드.csv'),rows)
    print('locked followup',counts)
if __name__=='__main__':main()
