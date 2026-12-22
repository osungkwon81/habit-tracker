from kernel import *
def design():
    hands=[]
    for side,view in enumerate([[8,10,11,12,13,14],[9,10,11,12,13,14]]):
        hands.extend((v,v,n,side,m,f,0,0) for v in view for n in [2,4,6,8] for m,f in [(1,1),(2,1),(5,2),(7,2)])
    return dict(title='H와 J에 가까운 원본 게임을 먼저 선발',hypothesis='첫 구간은 공백을 메워도 연속 당첨이 약했다. 두 방식에서 3~5개 번호를 이어받거나 공통 번호쌍이 많은 미선택 게임부터 1~2개를 확보한 후 두 부모를 합친다. 새 게임은 목표 2·4·6·8개다.',hands=hands,rules=pair_rules('B',96,96,[1,2,3,5,6,7,8,10]))
build=direct
