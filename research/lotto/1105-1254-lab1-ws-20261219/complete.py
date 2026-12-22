from ws import *
def run(task,*params):
    with open(f'logs/last-{task}.log','x') as fp:subprocess.run([sys.executable,'-B',*params],stdout=fp,stderr=subprocess.STDOUT,check=True)
    print(task,'ok',stamp(),flush=True)
def waitfor(p):
    while not Path(p).is_file():
        if time.time()>end+200:raise TimeoutError(p)
        time.sleep(2)
def main():
    waitfor(path(6)/'재생성검산.json')
    run('matrix','matrix.py','6')
    run('lock','matrix.py','lock')
    with ThreadPoolExecutor(max_workers=2) as t:
        a=t.submit(run,'fresh','finalscore.py','fresh')
        run('old','finalscore.py','old')
        b=t.submit(run,'chance','chance.py')
        a.result();b.result()
    save('마지막검산.json',dict(when=time.time(),date=stamp(),files={str(p):sha(p) for p in Path('결과').iterdir() if p.is_file()}))
if __name__=='__main__':main()
