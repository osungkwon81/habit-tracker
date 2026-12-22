from kernel import *
def design():
    sides=[[(8,13),(8,9),(8,10),(8,11),(8,14),(8,22)],[(13,20),(13,15),(13,2),(13,9),(13,21),(13,24)]]
    hands=[]
    for side in (0,1):
        for u,v in sides[side]:
            for depth in (0,1,3,6,10):
                for keep,early in [(1,1),(1,2),(2,1),(5,2)]:
                    hands.append([u,v,8,side,keep,early,depth,2])
    return dict(title='8장 교체에서 순위와 첫 선택 고정 수 변경',hypothesis='세 번째 구간을 통과한 6개가 첫 새 원본에서 모두 탈락했다. C의 H 근접·공유 쌍·중간 번호 겹침 선호는 유지하고 맨 위 한 장에 치우치지 않도록 시작 순위와 첫 선발 수를 다르게 한다.',hands=hands,rules=pair_rules('D',120,120,[1,2,5,6,7,8,10]))
build=direct
