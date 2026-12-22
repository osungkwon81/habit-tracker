from unlisted import *
def design():
    hands=[]
    for side,pairs in enumerate([[(8,13),(8,22),(8,15),(10,14),(1,7),(21,24),(25,28),(0,4)],[(9,13),(13,20),(9,16),(11,12),(4,15),(22,26),(27,29),(0,31)]]):
        for a,v in pairs:
            for n in (4,6,8):
                for merit,pick in [(1,0),(2,1),(5,2),(3,3),(4,4)]:
                    hands.append([a,v,n,side,merit,1,0,pick])
    return dict(title='기존 244개 후보 묶음까지 제외',hypothesis='H·J 두 방식의 최종 10개 밖에서도 같은 후보군이 반복된다. 유지할 게임을 H와 J에서 고르고, 새 게임은 원본 12,000개 안에서 기존 244개 묶음에 한 번도 없었던 게임으로 제한한다.',hands=hands,rules=pair_rules('L',120,120,[1,2,3,5,6,7,8,10,12,13]),sources=['unlisted.py'])
def build(b,d,which):return direct(revised(b),d,which)
