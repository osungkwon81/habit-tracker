from zpick import *
import zgen,focus as more
changes={'V':(3,1,840),'Y':(3,1,420),'h':(3,1,1680)}
main=list(arms)[:16]
def recover():
 save('이름정정.json',dict(when=time.time(),problem='대소문자를 구분하지 않는 저장소에서 f가 F로 먼저 선발됨. 이 시점에 순수 F 생성과 중복 선발은 모두 덮어쓰기 전에 차단됨.',sources=changes,primary=main,reason='보완 f와 g를 V와 Y로 구별한다. V·Y는 기존 대기 중인 선정기의 보완 그룹 자리이며 실제 생성 설정은 이 파일과 각 원본에 기록한다.'))
 Path('collision').mkdir()
 assert read('runs/f/plan.json')['kind']==310840
 Path('runs/f').rename('runs/V')
 for file in Path('sel').glob('F[01].*'):file.rename(Path('collision')/file.name)
 assert not Path('runs/F').exists()
 for t in main:
    if not Path(f'runs/{t}/part1.json').exists():
        zgen.run(t)
        if t=='F':
            for i in range(2):runone(t,i)
 save('원본완료.json',dict(when=time.time(),tags=main))
def supplement():
 more.focus.update(changes)
 for t in changes:
    if t!='V':more.run(t)
    for i in range(2):
        runone(t,i)
        if t=='V':assert sha(path(t,i))==sha(f'collision/F{i}.bin')
 save('보완완료.json',dict(when=time.time(),tags=list(changes)))
if __name__=='__main__':
 if sys.argv[1]=='main':recover()
 else:supplement()
