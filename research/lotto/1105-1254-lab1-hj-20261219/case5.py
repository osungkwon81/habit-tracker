from kernel import *
def design():
    hands=[]
    for side in (0,1):
        for method in [24,25,26,27,28,29,30,31]:
            for counter in ([8,13,20] if side==0 else [9,13,22]):
                for mode in (1,2):
                    for count in (6,8):
                        hands.append([method,counter,count,side,1 if side else 5,2,0,mode])
    return dict(title='최근 흐름과 누적 빈도를 이용한 새 게임 선발',hypothesis='이전 대표가 특정 원본에 따라 크게 달라졌다. H·J와의 공유 외에 추첨 직전 16회와 100회의 출현 빈도 차이, 번호쌍 빈도, 직전 중복과 각각의 반대 가설을 조합한다.',hands=hands,rules=pair_rules('E',96,96,[1,2,3,5,6,7,8,10,12,13]))
build=direct
