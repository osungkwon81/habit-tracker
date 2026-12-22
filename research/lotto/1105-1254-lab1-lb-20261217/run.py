from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,time,hashlib,json
seq=list(range(2101,2172))+list(range(3001,3011))
def generate(p):
    t=time.time()
    subprocess.run(['./swap',str(p)],check=True)
    path=Path(f'runs/{p}.bin')
    assert path.stat().st_size==150*6*88
    path.with_suffix('.sha').write_text(hashlib.sha256(path.read_bytes()).hexdigest())
    print(p,round(time.time()-t,2),int(time.time()),flush=True)
with ThreadPoolExecutor(max_workers=2) as pool:
    for j in range(0,len(seq),2):list(pool.map(generate,seq[j:j+2]))
