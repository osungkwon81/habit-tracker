from baseutil import *
from grade import truth
def extra_only():
    cfg=read('comparison-plan.json')
    assert set(cfg['other'])==set(getcodes('secondary')+getcodes('remaining'))
    for path,sha in cfg['sources'].items(): assert digest(path)==sha
    # Extra cases retain scores without saving tickets to disk.
    s=Path('runner.cpp').read_text().replace('if(!train)games.open','if(!train && mode!="secondary")games.open').replace('if(!train)emit(games,group)','if(!train && mode!="secondary")emit(games,group)').replace('if(!train){games.close()', 'if(!train && mode!="secondary"){games.close()')
    q=Path('learn.cpp').read_text().replace('ofstream out(file,ios::binary);','ostream& out=cout;').replace('out.close();assert(out);cout<<p','out.flush();assert(out);cerr<<p')
    for exe,src in [('screen','s'),('stream','q')]:
        subprocess.run(['c++','-std=c++20','-O3','-x','c++','-','-o',exe],input=(s if src=='s' else q).encode(),check=True)
    while not Path("base.done").exists():
        assert time.time()<start+1250
        time.sleep(10)
    with open('secondary.log','x') as f:
        subprocess.run(['./screen','secondary','1106','1255','2101','2200'],stdout=f,check=True)
    n=len(getcodes('remaining'))
    win,bonus=truth(1106)
    with open('remaining.log','x') as f:
        job=subprocess.Popen(['./stream','remaining','1106','2101','2200'],stdout=subprocess.PIPE,stderr=f)
        for p in test:
            g=np.frombuffer(job.stdout.read(n*150*80),'<u8').reshape(150,n,10)
            assert (np.bitwise_count(g)==6).all() and g.max()<(1<<45) and np.all(np.diff(np.sort(g,2),axis=2)>0)
            hits=np.bitwise_count(g&win[:,None,None]);plus=(g&bonus[:,None,None])>0
            counts=np.stack([np.sum(a,2) for a in [hits==3,hits==4,(hits==5)&~plus,(hits==5)&plus,hits==6]],2).astype('u1')
            with (out/'remaining'/f'{p}.counts').open('xb') as dst:counts.tofile(dst)
        assert not job.stdout.read() and job.wait()==0
    save('secondary.done',dict(completed=now(),plan=digest('comparison-plan.json'),extra=len(cfg['other'])))
if __name__=='__main__':extra_only()
