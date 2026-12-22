from cycles import *
import concurrent.futures
concept3=['두 그룹의 교차 구조','번호별 4회 사용 후 중복 해소','세 게임에 걸친 순환 교환','한 번호의 사용 빈도 변경','자유 교체와 확률적 탐색','여러 게임을 흔든 뒤 복원']
def capture(kind):
    destination=Path('results/boards')
    destination.mkdir(exist_ok=True)
    b=fromfile(item(6))['arms']['B']['winner']['spec']
    cd=fromfile(item(12))['arms']
    args=[string(b),string(cd['C']['winner']['spec']),string(cd['D']['winner']['spec'])]
    for p,n in [(2101,100),(3001,10)]:
        with open('logs/blind'+kind,'a') as f:
            subprocess.run(['./blind',kind,str(destination),'records/layout18.tsv','1106',str(p),str(n)]+args,check=True,stdout=f)
    for p in list(range(2101,2201))+list(range(3001,3011)):
        assert (destination/(kind+str(p)+'.raw')).stat().st_size==150*252*(1 if kind=='E' else 7)
    save('records/blind'+kind+'.json',dict(complete=stamp(time.time()),type=kind,settings=args,files={str(f):sha(f) for f in sorted(destination.glob(kind+'*.raw'))}))
def layouts():
    for i in range(13,19):
        if item(i).exists():continue
        end=start+i*1800
        prev=fromfile(item(i-1))['arms']['E'] if i>13 else None
        q=prev['next'] if prev else 0
        refine=prev['improved'] if prev else False
        print('start',i,stamp(time.time()),concept3[q],refine,flush=True)
        with open('logs/geometric','a') as f:
            subprocess.run(['./geometry30',str(i),str(q),str(int(refine)),str(end)],check=True,stdout=f)
        row=list(map(int,Path(f'records/layout{i}.tsv').read_text().split()))
        assert len(row)==38 and row[35]+row[36]==row[2]
        delta=row[3]-row[1]
        assert delta>=0
        change=delta*100/N
        action=delta>=100
        spec=row[4:34]
        block=dict(branch=q,topic=concept3[q],refining=refine,before=row[1],scanned=row[2],winner=dict(area=row[3],chance=100*row[3]/N,spec=spec),gain=change,added=delta,improved=action,next=q if action else (q+1)%6,run_best=row[34],linear=row[35],general=row[36],repairSkipped=row[37])
        log=dict(stage=3,slot=i,closed=stamp(time.time()),arms=dict(E=block))
        save(item(i),log)
        with open('records/decisions.tsv','a') as f:
            print(i,'E',log['closed'],concept3[q],row[2],'-','-',f"{block['winner']['chance']:.6f}",f"{change:.6f}",'심화' if action else '전환',string(spec),sep='\t',file=f)
        print('decision',i,log['closed'],row[2],delta,block['winner']['chance'],flush=True)
def run():
    while not item(12).exists():
        assert time.time()<start+21600+480
        time.sleep(5)
    assert Path('input.done').exists()
    subprocess.run(['shasum','-a','256','-c','input.sha256'],check=True,stdout=subprocess.DEVNULL)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as tasks:
        other=tasks.submit(capture,'X') if not Path('records/blindX.json').is_file() else None
        layouts()
        if other:other.result()
    if not Path('records/blindE.json').is_file():capture('E')
    print('done',stamp(time.time()),flush=True)
if __name__=='__main__':run()
