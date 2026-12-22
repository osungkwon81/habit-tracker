from outputs import *
if __name__=='__main__':
    proposals=[v for k,v in map(json.loads,open('runs/confirm3.jsonl')) if k==27 and v['spec'][0]==1]
    pick=max(proposals,key=priority)
    pin=dict(at=clock(time.time()),winner=pick,decisions=digest('runs/confirm3.jsonl'),note='3번째 점검 때 비슷한 성적을 보인 E 직접 치환 기법을 별도 고정하고 이후의 신규 후보 선정에는 사용하지 않는다.')
    save('runs/direct.json',pin)
    board=emit(27,pick['spec'])
    save('runs/direct-saved.json',dict(file=board,fixed=digest('runs/direct.json')))
    print(clock(time.time()),board['file'])
