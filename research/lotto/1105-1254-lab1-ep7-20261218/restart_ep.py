from join_ep import *
import tempfile
def check():
    a,b,c=choices()
    values=[]
    for ip,part in enumerate(['main','extra']):
        n=len(groups[ip]);descr=['기본','추가'][ip]
        s,v,g=arrays('W',part)
        tr=gettruth()
        own=np.bitwise_count(g&tr[None,:,0,None,None]).max(-1)>=3
        other=np.bitwise_count(s['x']&tr[None,:,0,None]).max(-1)>=3
        del g
        for tag,method,cfg,keys in [('W','policy',defs('W')[0],[a['main'],a['held']]),('M','balance',more()[0],[b['main']]),('D','fuse',fuse_ep.more()[0],[c['main']])]:
            pp=files(tag,part)
            grid=files('D' if tag=='D' else 'W',part)+'.grid'
            with open(grid,'rb') as f:
                c0,width=map(int,np.fromfile(f,'i4',2))
                assert c0==n
                src=np.fromfile(f,'i4').reshape(n,-1)
            m=width*5
            sub=[cfg.index(k) for k in keys]
            prm=Path(pp+'.params').read_text().splitlines()
            baseline=np.fromfile(pp+'.pick','u2').reshape(n,150,-1)[:,:,sub]
            for w in [100,50]:
                cut=150-w
                with tempfile.TemporaryDirectory(dir='runs') as temp:
                    prefix=Path(temp)
                    inputs=prefix/'truncated';r=prefix/'policy';results=prefix/'pick'
                    r.write_text(''.join(prm[j]+'\n' for j in sub))
                    take=np.minimum(np.arange(150)+cut,149)
                    with inputs.open('xb') as f:
                        np.array([n,width],'i4').tofile(f)
                        for z in src:
                            z[:-150].reshape(150,m)[take].tofile(f)
                            z[-150:][take].tofile(f)
                    subprocess.run(['./'+method,str(r),str(inputs),str(results)],check=True)
                    reset=np.fromfile(results,'u2').reshape(n,150,-1)[:,:w]
                assert reset.shape==baseline[:,cut:].shape
                for j,k in enumerate(keys):
                    out=[descr,k,w,1105+cut]
                    for idx,t in enumerate([baseline[:,cut:,j],reset[:,:,j]]):
                        ix=(np.arange(n)[:,None],np.arange(cut,150)[None,:],t)
                        z=v[ix]
                        if idx==1:assert ((z-v[:,cut:,4]).cumsum(1)>=0).all()
                        h=own[ix];solo=h&~other[:,cut:];un=h|other[:,cut:]
                        out.extend([*z.mean((0,1))*100/N,int((np.diff(z,axis=1)>0).all(-1).sum()),h.mean()*100,solo.sum()/n,un.mean()*100])
                    values.append(out)
        print(part,time.time(),flush=True)
    head=['그룹','설정','회차수','시작점']
    for tag in ['연속','재시작']:head.extend([tag+t for t in ['자체%','합산%','동반상승','자체적중%','단독평균','합산적중%']])
    write('시작회차점검',[head]+values)
if __name__=='__main__':check()
