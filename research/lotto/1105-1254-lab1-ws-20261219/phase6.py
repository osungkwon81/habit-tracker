from engine import *
import runpy
team=runpy.run_path(str(home/'contest.py'),run_name='team_methods')
families=[
    [4,5,0,1],[6,8,4,3],[9,10,7,4],[4,3,2,0,6,7],
    [5,4,1,3],[11,12,5,1],[13,14,16,17,5],[3,5,1,11,12,15]]
def design():
    hands=[(j,0,0) for j in range(18)]
    hands.extend((i,span,method) for i in range(8) for span in [4,9,16,32,64] for method in range(4))
    left=[0,2,3,4,6,7,8,9,10]+list(range(18,98))
    right=[1,5,11,12,13,14,15,16,17]+list(range(98,178))
    rules=[(f'F-{i:03}-{j:03}-{k:02}',i,j,k) for i in left for j in right for k in [1,2,3,5,6,7,8,10,12,13]]
    return dict(name='직전 이력에 따른 후보 경쟁과 전환',goal='C, D, E 및 두 부모가 같은 과거 회차에서 각각 어떤 등수를 냈을지 쌓는다. D와 E가 가진 상대적 강점이 서로 다른 점을 활용한다. 직전까지 4, 9, 16, 32, 64회 가상 성적의 4가지 기준으로 그룹별 선택지를 만든 뒤 실제로 고른 10게임의 당첨·미당첨 상태에 따라 그룹을 바꾼다. 동률은 그룹 순서로 푼다.',hands=hands,rules=rules,sources=team['required']()+['사전선택지.json'],arms=team['rawnames'],members=families,methods=['적중과 연속에 가중','상위와 등수 상승에 가중','두 개 일치와 상위에 가중','최근 적중 부족 그룹 교체'])
def build(b,d,who):
    arms=team['setup'](b)
    match=np.bitwise_count(arms&b.win[None,:,0,None,None])
    grade=np.where(match<3,0,np.where(match==6,5,np.where(match==5,3+((arms&b.win[None,:,1,None,None])>0),match-2))).max(-1)
    hit=(grade>0).astype('i4');top=(grade>=2).astype('i4')
    rise=((grade>shift(grade))&(shift(grade)>0)).astype('i4')
    duo=hit*shift(hit)
    near=(match==2).sum(3)
    feature=[hit*3+duo*5+top*2,top*8+rise*4+hit,near+4*hit+6*top,-3*hit-2*duo+top]
    want=range(len(d['hands'])) if who is None else {v for j in who for v in d['rules'][j][1:3]}
    cached={}
    cards=[None]*len(d['hands'])
    for i in want:
        group,span,kind=d['hands'][i]
        if not span:
            cards[i]=arms[:,:,group];continue
        if (span,kind) not in cached:cached[span,kind]=roll(feature[kind],span)
        ids=np.array(families[group])
        win=ids[np.argmax(cached[span,kind][:,:,ids],axis=2)]
        cards[i]=take(arms,win)
    return cards,{}
