from makepools import *
def run(label,cmd,*params):
    with open(f'logs/end-{label}.log','x') as output:
        subprocess.run([sys.executable,'-B',cmd+'.py',*map(str,params)],stdout=output,stderr=subprocess.STDOUT,check=True)
    print(label,stamp(),flush=True)
if __name__=='__main__':
    run('diagnose','conditions',4)
    run('lock','review','lock')
    run('main','performance',0)
    with ThreadPoolExecutor(max_workers=3) as t:
        a=t.submit(run,'proof','audit')
        b=t.submit(run,'area','structure')
        run('extra','performance',1,2,3,4,11,12,13,14,15,16)
        run('combined','performance','collect')
        a.result()
        b.result()
    run('report','report')
