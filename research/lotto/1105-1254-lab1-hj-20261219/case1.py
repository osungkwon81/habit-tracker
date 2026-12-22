from kernel import *
def design():
    hands=[]
    for side,families in enumerate([[0,1,2,3,5,7],[0,1,4,5,6,7]]):
        hands.extend((f,f,n,side,mode,0,0,0) for f in families for n in [1,2,4] for mode in [0,1,2,5])
    return dict(title='H·J가 적게 덮은 번호와 번호쌍',hypothesis='H와 J의 게임을 남기고 1·2·4장 이상을 겹침이 적은 게임으로 채운다. 원본에서 균등하게 뽑는 조건도 포함한다.',hands=hands,rules=pair_rules('A',72,72,[1,2,5,6,7,8,10,13]))
build=direct
