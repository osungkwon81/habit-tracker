from ws import *
def launch(stage):
    assert 2<=stage<=6
    p=path(stage)
    assert not p.exists()
    assert (path(stage-1)/'점검.json').is_file()
    start_time=start+(stage-1)*1800
    while time.time()<start_time:time.sleep(min(12,start_time-time.time()))
    print('launch',stage,stamp(),flush=True)
    tasks=[('fresh','fresh.py',[]),('train','engine.py',['open'])]
    with contextlib.ExitStack() as stack:
        running=[]
        for title,ex,argv in tasks:
            fp=stack.enter_context(open(f'logs/{title}{stage}.log','x'))
            running.append(subprocess.Popen([sys.executable,'-B',ex,str(stage),*argv],stdout=fp,stderr=subprocess.STDOUT))
        for sub in running:
            result=sub.wait()
            if result:raise RuntimeError((sub.args,result))
    with open(f'logs/verify{stage}.log','x') as fp,open(f'logs/rest{stage}.log','x') as hold:
        remaining=subprocess.Popen([sys.executable,'-B','remainder.py',str(stage)],stdout=hold,stderr=subprocess.STDOUT)
        subprocess.run([sys.executable,'-B','advance.py',str(stage)],stdout=fp,stderr=subprocess.STDOUT,check=True)
        subprocess.run([sys.executable,'-B','breakdown.py',str(stage)],stdout=fp,stderr=subprocess.STDOUT,check=True)
        if remaining.wait():raise RuntimeError(remaining.args)
    print('complete',stage,stamp(),flush=True)
if __name__=='__main__':launch(int(sys.argv[1]))
