from refs import *
ALL=[10*i+j for i in range(16) for j in range(8)]
def run(tag,p,a,b,cases,targets=(),threads=2):
    t=time.monotonic()
    wait(p,a,b)
    def part(i):
        def csv(seq):return ','.join(map(str,seq))
        args=[str(x) for x in [i,a,b,tag,csv(cases),csv(targets)]]
        assert not (WORK/f'{tag}-{i}.raw').exists()
        subprocess.run([WORK/'screening',WORK,*args],check=True)
        print('screen',tag,i,'t',round(time.monotonic()-t,1),time.strftime('%H:%M:%S'),flush=True)
    with ThreadPoolExecutor(max_workers=threads) as ex:list(ex.map(part,range(p,p+4)))
if __name__=='__main__':
    if sys.argv[2]=='train':
        verify(2,'train',601,1000)
        run('train',2,601,1000,ALL,threads=3)
