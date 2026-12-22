from metrics import *
import sys
from datetime import datetime
N=8145060
def csvdata(f):
    with (out/f).open(encoding='utf-8-sig') as fp:return list(csv.reader(fp))[1:]
def historical_odds():
    assert Path('oldexact.done').is_file()
    vals=[]
    for i in range(3):
        r=['older'+str(i),'past'+str(i)]
        assert getcodes(r[0])+getcodes(r[1])==primary
        ps=list(range(3301+20*i,3317+20*i))
        vals.append(exacts(r,ps))
    v=np.concatenate(vals,axis=1)
    assert v.shape==(16,450,38) and np.all(v[:,:,[primary.index(2162),primary.index(101)]]==1875065)
    prob=np.concatenate([np.stack([q.mean((0,1)) for q in vals],axis=1),v.mean((0,1))[:,None]],axis=1)/N
    raw={int(k[0]):k for k in csvdata('정확한당첨범위.csv')}
    rows=[[c,names[c],*prob[j],float(raw[c][2])] for j,c in enumerate(primary)]
    table(out/'이전당첨범위.csv',['번호','방식','505~654','655~804','805~954','505~954','1106~1255'],rows)
    for row in rows:
        if row[0] in [0,1,101,2162]:print(row[0],row[5],row[6])
def timestamp(v):
    return datetime.fromtimestamp(int(v),timezone(timedelta(hours=9))).strftime('%Y-%m-%d %H:%M:%S')
def winners():
    data={(int(r[0]),int(r[3])):r for r in csvdata('전체비교.csv')}
    assert len(data)==3*728
    for w in [50,100,150]:
        assert max(primary[2:],key=lambda k:int(data[k,w][7]))==2162
        assert max(keys[2:],key=lambda k:int(data[k,w][7]))=={50:2282,100:2162,150:1311}[w]
    rows=csvdata('핵심비교.csv')
    for r in rows:
        if r[3]!='100가지 반복':continue
        v=data[int(r[0]),int(r[4])]
        assert r[7]==v[7] and r[8]==v[6] and r[10:15]==v[9:14] and r[9]==f'{float(v[8]):.2%}'
    return data
def inspection():
    for f in ['contrast.done','census.done','oldexact.done']:assert Path(f).exists(),f
    assert int(Path('contrast.done').read_text())>=end
    forms=np.loadtxt(out/'contrast.tsv',dtype=np.int64)
    assert forms.shape==(5,20) and np.array_equal(forms[:,0],np.arange(5))
    last=Path('geometry.log').read_text().splitlines()[-1].split()
    assert last[0]=='verified'
    best=int((out/'layout.best').read_text().split()[0])
    assert int(last[-2])==best
    count=int(last[1])
    labels=['두 게임이 2개 이상 공유','한 번호를 3게임 이상에 사용','하나 이상의 번호 제외','두 게임이 3개 이상 공유','조건 없이 서로 다른 묶음을 조합']
    rows=[]
    for tag,vals in zip(labels,forms):
        _,stamp,iter,n,v,h,t,f,seen,mx,*hand=map(int,vals)
        s=[set(j for j in range(45) if (1<<j)&m) for m in hand]
        assert len(set(hand))==10 and all(len(x)==6 for x in s)
        assert mx==max(len(a&b) for i,a in enumerate(s) for b in s[:i])
        assert seen==len(set.union(*s)) and f==10 and 10<=t<=2350 and t<=h<=113500 and h<=v<=1941300
        rows.append([tag,iter,n,v,v/N,h,h/N,t,f,seen,mx])
    assert not (out/'배치실험.csv').exists()
    table(out/'배치실험.csv',['검토 조건','탐색 단위 수','반복 포함 계산 수','최고 5등 이상 범위','확률','해당 배치의 4등 이상 범위','4등 이상 확률','3등 이상 범위','1등 범위','사용 번호 수','최대 겹침'],rows)
    r=np.loadtxt(out/'exhaustive.tsv',dtype='i8')
    assert r.shape[1]==5 and np.array_equal(r[:,3],np.arange(1,len(r)+1)*38)
    assert len(set(map(tuple,r[:,1:3])))==len(r)
    assert len(set(r[:,1]))==150 and len(set(r[:,2]))==100
    assert Path('census.log').read_text().splitlines()[-1].split()[0] in ['all','stopped']
    return best,count,rows,int(r[-1,3])
def final():
    data=winners()
    probs={int(r[0]):r for r in csvdata('정확한당첨범위.csv')}
    sens={int(r[0]):r for r in csvdata('시드별우세.csv')}
    past={int(r[0]):r for r in csvdata('사후비교.csv')}
    previous={int(r[0]):r for r in csvdata('이전당첨범위.csv')}
    single={(int(r[0]),int(r[4])):r for r in csvdata('핵심비교.csv') if r[3]=='첫 고정 시드 2101'}
    diffs=[r for r in csvdata('회차차이.csv') if r[0]=='2162' and r[2]=='150']
    assert len(diffs)==2
    for f,h in read(out/'comparison.json')['tables'].items():assert digest(f)==h
    for f,h in read(out/'핵심기록.json')['files'].items():assert digest(out/f)==h
    assert digest('draws.tsv')==read(out/'verification.json')['draws']
    assert digest('comparison-plan.json')==read(out/'verification.json')['plan']
    assert digest(out/'사후비교.csv')==read(out/'사후비교.json')['file']
    bound=read(out/'상한검산.json')
    for f,h in bound['inputs'].items():assert digest(f)==h
    best,count,other,checks=inspection()
    assert max(row[3] for row in other)<=best==bound['target']
    times=[int(Path(name).read_text()) for name in ['base.done','deck.done','exact.done','old.done','oldexact.done','contrast.done']]
    stop=max(times)
    elapsed=stop-start
    output=[]
    def note(s):output.append(s.strip()+'\n')
    def tab(h,r):
        t=['| '+' | '.join(h)+' |','|:---|'+'---:|'*(len(h)-1)]
        for line in r:
            assert len(line)==len(h)
            t.append('| '+' | '.join(map(str,line))+' |')
        note('\n'.join(t))
    use=[2162,101,0,1,1311,2282]
    title={2162:'2162 · 역순 선택',101:'101 · 무작위 배치',0:'균형형 I09-03',1:'균등 무작위',1311:'1311 · 사후 탐색',2282:'2282 · 사후 탐색'}
    def graded(q):return [f'{int(z):,}' for z in q]
    note(f"""# 실험실3 10게임 비교

{timestamp(start)}부터 {timestamp(stop)}까지 한국 시각 기준 {elapsed//60}분 {elapsed%60}초 동안 실험했다. 현재 앱의 균형형, 실험실1, 실험실2와 휴대폰 저장 기록은 그대로 두었다.

**실험실3에는 101번의 6+4 배치를 추천한다.** 공정한 추첨에서 10게임 중 하나 이상이 5등 이상일 확률은 최대 **23.0209%**다. 101번과 2162번 둘 다 이 값에 도달한다. 101번은 과거 빈도나 학습이 필요 없어 더 단순하다. [상한 계산과 검산](10게임상한.md)을 별도로 남겼다.

사전에 고른 36개 중 실제 과거 적중률은 2162번이 최근 50·100·150회에서 모두 앞섰다. 다만 중간 50회를 제외하면 2162번은 23.37%, 균형형은 23.57%였다. 앞선 450회에서는 101번이 2162번보다 자주 맞았다. 과거 이력이 다음 번호를 예측한다는 근거는 부족하다.

## 최근 구간별 결과

당첨률은 10게임 중 5등 이상이 하나라도 나온 묶음의 비율이다. 매회 각 방식으로 100묶음을 생성하고 회차별 비율을 같은 비중으로 평균했다. 등수별 수치는 모든 반복에서 나온 **게임 수**다. 한 묶음에서 둘 이상 당첨될 수 있다. 최근 50회는 최근 100회 및 150회에 포함된다. 기간별 수치를 합산하지 않는다.""")
    for w in [50,100,150]:
        note(f'### 최근 {w}회 · {1256-w}~1255회 · 방식별 {w*100:,}묶음')
        rows=[]
        for c in use:
            q=data[c,w]
            rows.append([title[c],f'{int(q[7]):,}',f'{float(q[8]):.2%}',*graded(q[9:14])])
        tab(['방식','당첨 묶음','당첨률','5등','4등','3등','2등','1등'],rows)
    note("""균형형 1등은 1144회에 2195번 시드로 재생성한 5번째 게임에서 나왔다. 실제 구매 기록과는 구분한다. 기본 비교에서 대표 36개 중 1217번과 2037번이 각각 2등 한 게임을 기록했다. 나머지 690개에서 1등을 기록한 설정은 16개였다. 같은 회차·같은 시드에서 같은 당첨번호가 여러 설정에 포함된 사례도 있다.

## 회차당 한 묶음만 생성하면

미리 정한 시드 순서에서 첫 번째인 2101번을 사용했다. 한 줄이 150회 × 10게임이다. 실제 구매 기록이나 모든 반복의 평균과 결과가 달라질 수 있다.""")
    tab(['방식','최근 50회','최근 100회','최근 150회','5등','4등','3등','2등','1등'],[[title[c],*[single[c,w][7]+'/'+str(w) for w in (50,100,150)],*single[c,150][10:15]] for c in use])
    note('## 같은 기간을 겹치지 않게 나누면')
    tab(['방식','1106~1155','1156~1205','1206~1255','앞선 450회','최근 150회 추가 반복'],[[title[c],*[f'{float(v):.2%}' for v in sens[c][-3:]],f'{float(past[c][21]):.2%}',f'{float(past[c][33]):.2%}'] for c in use])
    note("""앞선 450회는 505~954회에 회차당 16묶음으로 따로 계산했다. 마지막 열은 1106~1255회에 추가로 10묶음씩 생성한 결과다. 1311번과 2282번은 최근 결과를 보고 뽑았다. 1311번은 최근 150회, 2282번은 최근 50회에서 전체 726개 중 가장 높았다. 2282번의 구간별 상승은 눈에 띄지만 726개를 확인한 후 발견한 패턴이므로 다음 회차에도 이어진다고 해석할 수 없다.

## 번호를 고르는 원리와 당첨 확률

101번은 1~45를 무작위로 섞고, 앞 6게임의 각 쌍에 서로 다른 번호 하나씩을 공통으로 넣는다. 그렇게 쓰는 15개 번호는 두 번씩 등장한다. 6게임에 한 번호씩 더 넣고, 마지막 4게임에는 아직 쓰지 않은 24개를 한 번씩 넣는다. 45개를 모두 쓰며 어떤 두 게임도 2개 이상 겹치지 않는다. 12,000개 생성과 압축이 필요 없다.

2162번은 같은 구조에서 두 번 쓸 15개를 고르는 기준만 다르다. 직전까지의 출현 빈도·미출현 기간·번호 간 관계를 사용해 과거 52개 회차의 자료에 회귀 모형을 맞추고 점수가 낮은 쪽 15개를 반복한다. 1311번은 312회 동안의 빈도 상승, 2282번은 312회 안에서 출현 흐름이 유사한 시점의 다음 결과를 역순으로 사용한다.

아래 수치는 각 10게임에 대해 가능한 본번호 8,145,060개 중 당첨이 생기는 비율을 정확히 계산한 후 생성된 묶음 전체에 걸쳐 평균한 값이다. 균형형과 무작위는 실제 생성한 묶음에 따라 이 값이 달라진다.""")
    tab(['방식','5등 이상','4등 이상','3등 이상','앞선 450회 5등 이상'],[[title[c],f'{float(probs[c][2]):.4%}',f'{float(probs[c][4]):.4%}',f'{float(probs[c][5]):.5%}',f'{float(previous[c][5]):.4%}'] for c in use[:4]])
    uniform=1-math.comb(N-194130,10)/math.comb(N,10)
    note(f"""모든 조합에서 균등 무작위로 중복 없이 10개를 뽑기 전의 평균은 {uniform:.5%}다. 추첨 결과 하나에 대해 꽝인 조합이 8,145,060 − 194,130개이므로 여기서만 10개를 뽑을 확률을 1에서 빼면 된다. 위 표는 이번에 생성한 유한한 묶음의 평균이다.

101번과 2162번 모두 1,875,065개 결과에서 5등 이상, 113,500개에서 4등 이상, 2,350개에서 3등 이상이 나온다. 공정한 추첨에서 번호 이름만 바꾸면 이 값은 변하지 않는다. 10게임을 서로 다르게 사면 1등 확률은 전부 10/8,145,060으로 같다. 이 구조는 여러 게임이 한 회에 함께 당첨되는 경우를 줄여 최소 한 게임이 당첨될 확률을 높인다. 10게임에서 기대되는 당첨 게임 수는 그대로다.

## 차이의 불확실성

최근 150회에서 2162번과 대조군의 회차별 차이를 계산했다. 단위는 %p다. 회차별 차이의 표준오차를 사용한 근사 95% 구간, 36개 후보 × 3개 구간 × 2개 기준을 보정한 구간, 5회씩 묶어서 재표집한 구간을 함께 보인다.""")
    tab(['기준','평균 차이','95% 구간','216개 비교 보정','5회 단위 재표집'],[[r[3],f'{float(r[4]):+.2f}',*[f'{float(r[i]):+.2f} ~ {float(r[i+1]):+.2f}' for i in [5,7,9]]] for r in diffs])
    note(f"""각 회차의 100개 반복을 독립 추첨 100회로 세지 않았다. 2162번의 보정 구간은 둘 다 0을 포함한다. 이 보정은 사전 선정한 36개에만 적용했다. 같은 과거 구간을 이전 실험에도 사용했으므로 독립적인 미래 평가로 볼 수 없다.

## 배치 조건을 바꾼 추가 실험

당첨 이력을 입력하지 않고 번호 교환, 게임 교체, 여러 번호 동시 변형 등으로 {count:,}번 배치를 평가했다. 최고 기록은 {best:,}개였다. 아래는 별도로 조건을 바꿔 탐색한 결과다. 탐색 횟수에 중복 배치가 포함될 수 있다. 각 제한 조건의 기록은 이번 탐색에서 찾은 최댓값이다. 제한 없는 10게임의 상한은 조합 계산으로 따로 증명했다.""")
    tab(['조건','평가 횟수','최고 당첨 범위','5등 이상 확률'],[[r[0],f'{r[2]:,}',f'{r[3]:,}',f'{r[4]:.5%}'] for r in other])
    note(f"""## 실험 범위와 자료

- 새로운 방식 726개에 균형형과 균등 무작위를 더했다. 438개는 번호쌍·세 번호·집중·무제약·과거 조합 변형·적중 흐름·직접 배치 등을 사용했다. 288개는 과거 출현 신호와 선택 기준을 바꿨다. 설정 간에 같은 게임이 나오는 경우가 있어 726개를 서로 독립이라고 보지 않는다.
- 955~1104회에서 설정 24개와 12개를 골랐다. 1105회는 평가에서 제외했다. 매회 당시 직전 회차까지만 입력에 사용했다. 균형형은 현재 I09-03 코드를 사용한 모의 생성 결과다. 무작위도 같은 회차에 중복 없는 10게임을 사용했다.
- 기본 시드는 2101~2200번, 추가 시드는 3001~3010번이다. 앱 균형형과 계산에 사용한 소스의 일치 및 등수 집계를 대조했다. 38개 방식의 최근 150회에서 회차당 110묶음씩 총 627만 게임을 다시 채점했다. 이전 450회에서는 273만 6천 게임을 다시 채점했다. 전체 2,184행의 등수별 합계를 확인했다.
- 기본 비교의 38개 방식에서 회차와 시드를 바꿔 가며 {checks:,}묶음을 골라 모든 추첨 조합을 직접 열거했다. 5등 이상, 4등 이상, 3등 이상과 1등 범위가 계산식과 일치했다.
- [핵심비교.csv](핵심비교.csv)와 [전체비교.csv](전체비교.csv)에서 구간별 당첨 수를 확인할 수 있다. [회차차이.csv](회차차이.csv), [정확한당첨범위.csv](정확한당첨범위.csv), [사후비교.csv](사후비교.csv), [배치실험.csv](배치실험.csv)에는 보조 점검 결과가 있다.""")
    with (out/'결과.md').open('x') as f:f.write('\n'.join(output))
    manifest=[p for p in out.iterdir() if p.is_file() and p.suffix in ['.md','.json','.tsv','.csv','.best']]
    manifest+=[p for p in Path('.').iterdir() if p.suffix in ['.sh','.kt','.hpp','.cpp','.py','.md','.sha256','.done']]
    save(out/'종료기록.json',dict(start=timestamp(start),stop=timestamp(stop),elapsed=elapsed,recorded=now(),methods=726,primary=36,refs=2,geometry=count,additional=sum(q[2] for q in other),maxArea=max([best]+[r[3] for r in other]),recounted=checks,files={str(p):digest(p) for p in sorted(manifest)}))
    print(timestamp(stop),elapsed,count,sum(q[2] for q in other),checks,flush=True)
    for q in other:print(q[:7])
if __name__=='__main__':
    if sys.argv[1]=='prior':historical_odds()
    elif sys.argv[1]=='final':final()
