from adaptive import *
def design():
    options=nominated(6)
    groups=[[10,4,6,2],[4,0,8,10,7],[6,7,4,11,10],[2,4,6,9,0],[11,5,7,3],[5,3,1,9,10],[7,3,11,8],[3,1,6,5,10,11]]
    hands=[(group,w,m,floor) for group in range(8) for w in (8,24,64) for m in range(6) for floor in (0,4)]
    rules=pair_rules('G',144,144,[1,2,5,7,8,10,20,21,22])
    return dict(title='직전까지의 가상 회복과 연속 당첨으로 선택',hypothesis='앞 6개 구간에서 사용한 12개 묶음의 직전까지 8·24·64회 성적을 비교한다. 단독 당첨·보완·연속·상위·최근 집중 억제를 기준으로 서로 다른 두 묶음을 고르고 전환한다.',options=options,groups=groups,hands=hands,rules=rules,sources=provenance())
build=competition
