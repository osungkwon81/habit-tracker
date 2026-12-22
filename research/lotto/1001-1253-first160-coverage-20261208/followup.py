from concurrent.futures import ThreadPoolExecutor
import gzip, hashlib, json, math, os, subprocess
import numpy as np
from run import here, work, names, dtype

out=work/'followup'
out.mkdir(exist_ok=False)
source=(work/'Freeze.java').read_text()
old='0x46313630434F5631L,0x46313630434F5632L'
assert source.count(old)==1
(out/'Freeze.java').write_text(source.replace(old,'0x46313630434F5633L,0x46313630434F5634L'))
os.link(work/'draws.tsv',out/'draws.tsv')
jdk=subprocess.check_output(['/usr/libexec/java_home','-v','21'],text=True).strip()
cp=os.pathsep.join(map(str,[out,work,work/'run.jar',work/'support.jar',
    '/Applications/Android Studio 3.app/Contents/plugins/Kotlin/kotlinc/lib/kotlin-stdlib.jar']))
subprocess.run([jdk+'/bin/javac','-cp',cp,'-d',out,out/'Freeze.java'],check=True)
def generate(job):
    p,r=job
    subprocess.run([jdk+'/bin/java','-Xmx620m','-XX:ActiveProcessorCount=2','-cp',cp,
                    'Freeze',out,str(p),str(r),str(min(1253,r+31))],check=True)
with ThreadPoolExecutor(max_workers=4) as e:
    list(e.map(generate,[(p,r) for p in (8,9) for r in range(1001,1254,32)]))
    list(e.map(lambda p:subprocess.run([work/'first160',out,str(p)],check=True),[8,9]))
indices=[4,1,6,7,8]
draws=np.loadtxt(work/'draws.tsv',dtype=int)
fair_lines=[];raw=np.zeros((2,253,5),int)
full=np.stack([np.fromfile(out/f'coverage-{p}.out',dtype=dtype).reshape(253,len(names)) for p in (8,9)])
data=full[:,:,indices];g=data['grades']
assert np.all(g[:,:,:,:-1]>=g[:,:,:,1:])
for p,salt in enumerate([0x46313630434F5633,0x46313630434F5634]):
    for i,r in enumerate(range(1001,1254)):
        buf=(out/f'{8+p}-{r}.bin').read_bytes()
        assert int.from_bytes(buf[:8],'big')==(0x145b2+r*1000003)^salt
        masks=np.frombuffer(buf,'>u8',12000,8).astype(np.uint64)
        main=np.uint64(sum(1<<(int(n)-1) for n in draws[r-1,1:7]))
        bonus=np.uint64(1<<(int(draws[r-1,7])-1))
        h=np.bitwise_count(masks&main)
        score=np.select([h==6,(h==5)&((masks&bonus)>0),h==5,h==4,h==3],[1,2,3,4,5],default=0)
        raw[p,i]=np.bincount(score,minlength=6)[1:]
        for j,ix in enumerate(data[p,i]['positions']):
            assert len(set(ix))==10 and g[p,i,j,2].tolist()==np.bincount(score[ix],minlength=6)[1:].tolist()
            fair_lines.append('0 '+' '.join(map(str,masks[ix].tolist())))
result=subprocess.run([work/'exact'],input='\n'.join(fair_lines)+'\n',capture_output=True,text=True,check=True)
fair=np.array(list(map(int,result.stdout.split()))).reshape(2,253,len(indices))
weights=np.random.default_rng(16020261209).multinomial(253,np.full(253,1/253),size=30000)
hit=(g.sum(axis=-1)>0).astype(int)
models={}
for j,idx in enumerate(indices):
    diff=(hit[:,:,0]-hit[:,:,j]).mean(axis=0)
    grade=g[:,:,j].sum(axis=(0,1))
    counts=hit[:,:,j].sum(axis=(0,1))
    models[names[idx]]=dict(stageHits=counts.tolist(),grades=grade.tolist(),
      means=(grade.sum(axis=-1)/506).tolist(),conditional10=100*counts[2]/counts[0],
      fairPct=fair[:,:,j].mean()*100/math.comb(45,6),c5DiffPp=(100*diff.mean(axis=0)).tolist(),
      c5CI95=np.quantile(100*(weights@diff)/253,[.025,.975],axis=0).T.tolist(),bySeed=hit[:,:,j].sum(axis=1).tolist())
with gzip.GzipFile(filename=str(here/'followup-rounds.bin.gz'),mode='wb',mtime=0) as f:
    f.write(data.tobytes())
archive='followup-rounds.bin.gz'
source_files=['followup-plan.md','followup.py','summary.json',archive]
summary=dict(methods=[names[i] for i in indices],models=models,raw1to5=raw.sum(axis=(0,1)).tolist(),
    sources={k:hashlib.sha256((here/k).read_bytes()).hexdigest() for k in source_files})
(here/'followup.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(models),flush=True)
