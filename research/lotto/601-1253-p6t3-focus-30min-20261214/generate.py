from base import *
from concurrent.futures import ThreadPoolExecutor
def build(tag,threads):
    p,a,b,_=EXT[tag]
    def part(i):
        t=time.monotonic()
        path=WORK/f'{tag}-{i}.raw'
        with path.open('xb') as f:
            subprocess.run([WORK/'model',WORK/'draws.tsv',str(i),str(a),str(b)],stdout=f,check=True)
        assert path.stat().st_size==(b-a+1)*6*(96008+220*6)
        print('generated',tag,i,round(time.monotonic()-t,1),time.strftime('%H:%M:%S'),flush=True)
    with ThreadPoolExecutor(max_workers=threads) as ex:list(ex.map(part,range(p,p+4)))
if __name__=='__main__':
    assert digest(WORK/'model')==json.loads((HERE/'build.json').read_text())['compiled']
    for tag in sys.argv[3:]:build(tag,int(sys.argv[2]))
