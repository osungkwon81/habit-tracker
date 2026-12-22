from analyse import *
def check_panel(p):
    # Confirm grades and dates without using the vectorized scoring routine.
    frozen=fixed(p)
    fit=inputs(p)
    z=np.concatenate((selections(p),fit['tickets']),axis=1)
    with np.load(f'fit/{p}.npz') as file:
        grade=np.concatenate([load(p)[0],file['grades']],axis=1)
    g=area(p)
    assert g.shape==(150,141)
    b=0
    for t in range(150):
        row=list(map(int,draws[1104+t]))
        assert row[0]==int(frozen[t,0])
        win=sum(1<<(i-1) for i in row[1:-1]);extra=1<<(row[-1]-1)
        for j,ten in enumerate(z[t].tolist()):
            grades=[0]*5
            for ticket in ten:
                n=(win&ticket).bit_count()
                if n==3:grades[0]+=1
                if n==4:grades[1]+=1
                if n==5:grades[2+bool(ticket&extra)]+=1
                if n==6:grades[4]+=1
            assert grade[t,j].tolist()==grades,(p,t,j)
            b+=10
    assert (g[:,1+2*69]==fit['a'][:,0]).all()
    return b
if __name__=='__main__':
    deadline=int(sys.argv[1])
    for p in range(2101,2197):
        while time.time()<deadline and not (Path(f'area/{p}.dat').exists() and Path(f'fit/{p}.npz').exists()):
            if Path('completed.json').exists() and p>read('completed.json')['last']:break
            time.sleep(6)
        if not (Path(f'area/{p}.dat').exists() and Path(f'fit/{p}.npz').exists()):break
        print(p,check_panel(p),int(time.time()),flush=True)
