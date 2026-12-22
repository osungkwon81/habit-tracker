from assess import *
spec=fromfile(item(6))['arms']['B']['winner']['spec']
def case(t,p,n):
    subprocess.run(['./preserve',str(t),str(p),str(n),string(spec)],check=True)
    return np.stack([np.fromfile(out/'extras'/f'I{k}.raw',dtype=dtype).reshape(150,1) for k in range(p,p+n)])
if __name__=='__main__':
    (out/'extras').mkdir(exist_ok=True)
    if sys.argv[1]=='setup':
        a=[]
        for t,p in [(805,3341),(955,2001)]:
            z=case(t,p,16);g=z['g'];v=payout(g,t)
            a.append([t,t+149,z['n'][:,:,:,0].mean()/N,(v.sum(3)>0).mean(),*v.sum((0,1,2))])
            print('check',a[-1],flush=True)
        export('원안보존설계.csv',['시작','끝','확률','과거 당첨률','5등','4등','3등','2등','1등'],a)
    else:
        assert item(12).is_file()
        z=np.concatenate([case(1106,2101,100),case(1106,3001,10)],axis=0)
        a=z['g'];assert a.shape==(110,150,1,30)
        save('records/blindI.json',dict(time=stamp(time.time()),files={str(out/'extras'/f'I{k}.raw'):sha(out/'extras'/f'I{k}.raw') for k in ids}))
