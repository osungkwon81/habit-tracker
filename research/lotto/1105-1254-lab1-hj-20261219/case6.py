from refinement import *
def design():
    hands=[]
    for side,bank in enumerate([[(8,13),(8,22),(1,8),(10,15)],[(13,20),(13,9),(4,9),(13,15)]]):
        for group,(a,v) in enumerate(bank):
            for priority in range(8):
                for step,mode in [(1,0),(3,1),(3,2)]:
                    hands.append([a,v,8,side,1 if side else 5,1,0,2,priority,step,mode,group])
    return dict(title='H와 J의 보존 게임을 고정하고 신규 자리만 교체',hypothesis='새 게임에 비슷한 번호가 몰리는 현상을 줄이기 위해 최초 10장을 구성한 뒤 번호 범위·번호쌍 중복을 계산하고 개선되는 신규 자리 한 개를 1회 또는 3회 바꾼다. H·J에서 유지한 게임은 교체할 수 없다.',hands=hands,rules=pair_rules('F',96,96,[1,2,3,5,6,7,8,10,12]),sources=['refine','refine.cpp','refinement.py'])
