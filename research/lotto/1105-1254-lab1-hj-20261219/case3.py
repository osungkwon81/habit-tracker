from kernel import *
def design():
    # Two ranked streams compete for each remaining slot.
    pairs=[[(8,13),(8,9),(10,14),(8,4),(8,16),(8,22)],[(13,9),(13,10),(13,12),(13,2),(13,15),(13,20)]]
    hands=[]
    for side in (0,1):
        for a,c in pairs[side]:
            for n in (6,8):
                for keep in (1,2):
                    for mode in (1,2,3,4):
                        hands.append((a,c,n,side,keep,1,0,mode))
    return dict(title='두 순위표를 섞어 게임마다 공유 번호 재계산',hypothesis='두 번째 대표에서 새 게임 8장을 쓴 효과가 원본을 바꾸면 약해졌다. H 근접 및 공통 번호쌍 순위표에 두 번째 선발 관점을 추가하고 남은 자리마다 번호 재사용을 다시 평가한다.',hands=hands,rules=pair_rules('C',96,96,[1,2,3,5,6,7,10,13]))
build=direct
