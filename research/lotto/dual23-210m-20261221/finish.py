from study import *
def chosen(k,i):
    return read(slot(k,i))['best']['spec']
def capture(k,i):
    inputs=[];s=chosen(3 if k==23 else k,i)
    if k==23:inputs=[capture(v,i)['file'] for v in (2,3)]
    label=str(k)+'-'+hashlib.sha256((rule(s)+' '.join(inputs)).encode()).hexdigest()[:14]
    path='boards/'+label+'.bin';log='logs/'+label+'.txt'
    if not Path(path).exists():
        print('freeze',i,k,label,clock(time.time()),flush=True)
        with open(log,'x') as f:subprocess.run(['./dual','freeze',str(k),rule(s),path,*inputs],stdout=f,check=True)
    nums=list(map(int,Path(log).read_text().strip().split()))
    assert nums[:2]==[152,18900] and len(nums)==3 and Path(path).stat().st_size==18900*104
    return dict(k=k,spec=s,file=path,digest=digest(path),summary=nums,label=label)
def produce(i):
    with ThreadPoolExecutor(2) as pool:
        tasks=[pool.submit(capture,k,i) for k in (2,3)]
        pair=[task.result() for task in tasks]
    return pair+[capture(23,i)]
def main():
    plan=read('records/plan.json')
    wait(plan['end']-600)
    while not slot(2,6).exists() or not slot(3,6).exists():time.sleep(2)
    produce(6)
    print('provisional complete',clock(time.time()),flush=True)
    while not slot(2,7).exists() or not slot(3,7).exists():time.sleep(.5)
    config={str(k):chosen(k,7) for k in (2,3)}
    save('records/final.json',dict(config=config,at=clock(time.time()),history={str(slot(k,i)):digest(slot(k,i)) for k in (2,3) for i in range(1,8)}))
    final=produce(7)
    save('records/boards.json',dict(boards=final,at=clock(time.time()),config=digest('records/final.json')))
    print('ready',clock(time.time()),flush=True)
if __name__=='__main__':main()
