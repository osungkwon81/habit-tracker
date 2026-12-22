from ws import *
def run(stage):
    dest=path(stage)
    timeout=start+1800*stage+180
    for f in ['기본.json','원본완료.json']:
        while not (dest/f).exists():
            if time.time()>timeout:raise TimeoutError(f)
            time.sleep(3)
    for file,args in [('engine.py',['fresh']),('decide.py',[]),('proof.py',[])]:
        subprocess.run([sys.executable,'-B',file,str(stage),*args],check=True)
    print('completed',stamp(),flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
