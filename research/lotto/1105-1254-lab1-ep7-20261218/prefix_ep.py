from join_ep import *
import tempfile
def audit_selection():
    rows=[]
    times=[1,25,50,75,100,125,149]
    seqs0=[0,10,20,35,50,60,70]
    for part in ('main','extra'):
        m=71 if part=='main' else 10
        seq=seqs0 if part=='main' else [0,1,3,4,6,7,9]
        for tag in 'OXWMD':
            pgm=dict(M='balance',D='fuse').get(tag,'policy')
            pp=files(tag,part)
            grid=(files('W',part) if tag=='M' else pp)+'.grid'
            with open(grid,'rb') as f:
                n,k=map(int,np.fromfile(f,'i4',2))
                assert n==m
                src=np.fromfile(f,'i4').reshape(n,-1)
            shift=src[seq].copy()
            by=shift[:,:-150].reshape(len(seq),150,k,5)
            for i,t in enumerate(times):
                by[i,t:]=by[i,t-1]
                shift[i,-150+t:]=shift[i,-150+t-1]
            pick=np.fromfile(pp+'.pick','u2').reshape(n,150,-1)
            with tempfile.TemporaryDirectory(dir='runs') as fp:
                f0=Path(fp)/'alternate'
                with f0.open('xb') as f:
                    np.array([len(seq),k],'i4').tofile(f)
                    shift.tofile(f)
                f1=Path(fp)/'after'
                subprocess.run(['./'+pgm,pp+'.params',str(f0),str(f1)],check=True)
                got=np.fromfile(f1,'u2').reshape(len(seq),150,-1)
                for i,(t,p) in enumerate(zip(times,seq)):
                    assert np.array_equal(pick[p,:t],got[i,:t])
                    assert not np.array_equal(pick[p,t:],got[i,t:])
                    rows.append([part,tag,groups[int(part=='extra')][p],1104+t,t,pick.shape[2],t*pick.shape[2],int((pick[p,t:]!=got[i,t:]).sum())])
            print(part,tag,pick.shape[2],time.time(),flush=True)
    write('시점검사',[['범위','후보군','시드','마지막유지원회차','유지한회차수','설정수','동일선발건수','이후변경건수']]+rows)
    print(len(rows),sum(r[-2] for r in rows),time.time(),flush=True)
if __name__=='__main__':audit_selection()
