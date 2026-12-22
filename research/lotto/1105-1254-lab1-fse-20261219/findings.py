from performance import *
def matched():
    lock=locked()
    ua=read(out/'추가확인.json')
    winner=lock['winner']
    columns=refs+[lock['labels'][1],winner]
    with (out/'시드별최고등수.csv').open(encoding='utf-8-sig') as fp:by=list(csv.DictReader(fp))
    d=read('cache/eval0.json')['details']['기본']
    pairs=[]
    for tag,l,t in periods[:3]:
        seq={}
        for name in columns:
            a=np.array([[int(z[str(n)]) for n in range(1105+l,1105+t)] for z in by if z['방식']==name and int(z['시드'])<3000])
            win=a>0
            links=win[:,:-1]&win[:,1:]
            seq[name]=np.stack([links.sum(1),((a>0)&(a<5)).sum(1),(links&(a[:,:-1]>a[:,1:])).sum(1),win.sum(1)],1)
            assert seq[name].sum(0).tolist()==d[name][tag]['totals']
        for name in columns[4:]:
            for ref in refs:
                q=seq[name]-seq[ref]
                pairs.append([name,tag,ref,((q[:,:2]>0).all(1)).sum(),*(q>0).sum(0),*(q==0).sum(0),*(q<0).sum(0),*np.median(q,0)])
    write(out/'시드대조.csv',['방식','기간','기준','동시우세',*[a+s for a in ('증가','동일','감소','중앙차이') for s in metric]],pairs)
    summary=[]
    for tag,l,t in periods[:3]:
        for row in pairs:
            if row[:3]==[winner,tag,refs[0]]:
                summary.append(f'| {tag} | {row[4]} | {row[5]} | {row[6]} | {row[7]} | {row[3]} |')
    r=d[winner]['최근150']['against'][refs[0]]
    assert r['both']==125 and r['low'][:2]==[1,-3] and r['ex1186'][:2]==[18,0]
    non=[v for v in ua['perfect'] if v[0]==0 and v[1]==winner and not v[-1]]
    assert len(non)==1 and non[0][3:5]==[1240,3]
    assert winner=='J-032-107-02'
    text="""## 결론과 한계

기존 실험실1을 유지하는 편이 좋다. J-032-107-02는 150회 기본 원본에서 기존보다 연속 당첨 14쌍, 4등 이상 2건, 등수 상승 10건이 많았다. 하지만 당첨 회차 비율은 0.62%p 낮았다. 4등 이상이 근소하게 앞선 결과는 제외 회차에 따라 바뀌었다.

- 기본 원본에서 한 회씩 뺀 150가지 경우 중 기존보다 연속과 4등 이상이 함께 앞선 경우는 125가지였다. 연속은 최저 차이가 +1쌍이었다. 1186회를 빼면 4등 이상이 같아지고 1242회를 빼면 3건 뒤졌다.
- 같은 150회에서 J가 F보다 4등 이상은 24건 많았고 연속은 13쌍 적었다. 반면 S와 E에 대해서는 한 회씩 제외한 150가지 경우 모두에서 두 지표가 함께 앞섰다.
- 원본을 바꾸자 150회에서 기존보다 두 지표가 동시에 많았던 경우는 새 원본 4개와 이전 원본 6개 중 하나도 없었다. 최근 50회의 새 원본 4개 평균은 22.84%, 연속 183.75쌍, 4등 이상 58.50건이었다. 한 회를 어떻게 제외해도 두 지표가 기존보다 높은 원본은 4개 중 하나였다.
- 등수 상승도 앞 50회 23건, 중간 50회 16건, 최근 50회 10건으로 줄었다. 새 원본에서 최근 50회 당첨률이 기존보다 평균 0.36%p 높았지만 회차 기준 95% 근사 구간은 −3.70~+4.42%p로 0을 포함했다.

### J와 H의 선택 방식

J는 평소 F·S·E의 변형에서 각 10게임을 가져와 균형형과 실험실2의 20게임에 등장한 번호와 번호쌍이 많이 포함된 게임에 점수를 더 준다. 직전 최고 등수가 5등이면 E의 두 선택지와 S를 사용하며 E에 가중치를 준다. 같은 10게임 안에서 두 게임이 공유하는 번호는 한 개까지다. 기본 원본의 24.56%에서는 완성한 10게임이 입력 묶음 중 하나와 같았다.

H-033-096-05는 F의 당첨 후 선택지와 E에서 일부 게임을 유지하며 미당첨 후에는 E와 S를 조합한다. 기본 원본 150회에서 연속 630쌍과 3등 9게임을 기록했다. 같은 기간 새 원본 평균은 연속 572쌍, 3등 3게임이다. 결과를 확인한 후 관찰한 후보로 사전에 정한 J를 대체하지 않았다.

### 상위 당첨의 출처

기본 원본 150회에서 J의 3등 이상 7게임 중 6게임은 같은 회차와 같은 시드의 네 기준 중 한 곳 이상에 이미 있었다. 1186회 2등은 E와 같은 게임이다. 1240회 3등 한 게임만 네 기준에 없었다. H의 3등 9게임도 모두 네 기준 중 적어도 하나에 있었고 8개는 F와 같았다. 새 원본 4번의 1132회에서 J와 S의 2등도 같은 게임이었다. 같은 당첨을 여러 방식에서 따로 얻은 독립적인 증거로 해석할 수 없다.

### 71개 시드를 하나씩 비교

다음은 같은 시드의 J와 기존 실험실1을 비교해 J가 더 높은 시드 수다. 동률은 제외했다. 마지막 열은 연속과 4등 이상을 모두 늘린 시드 수다.

| 기간 | 연속 | 4등 이상 | 등수 상승 | 당첨 회차 | 연속과 상위 동시 우세 |
| --- | ---: | ---: | ---: | ---: | ---: |
""" + '\n'.join(summary) + """

[상위 당첨 중복](결과/상위등수중복.csv) · [선택 게임 중복률](결과/선택중복.csv) · [시드별 대조](결과/시드대조.csv) · [원본 변경 후 차이 구간](결과/재생성구간.csv)

결과표에서 원본 0은 기본, 1~4는 이번 재생성, 11~16은 이전 재생성 1~6이다. 보조 집계에서 신뢰구간 계산에 필요한 수학 모듈 참조를 보완했다. 후보 고정과 선택 게임을 유지한 채 통계를 산출하고 등수와 회차 제외 계산을 따로 검산했다."""
    report=Path('종합결과.md')
    raw=report.read_text()
    key='## 한 회씩 제외해도'
    assert raw.count(key)==1 and '## 결론과 한계' not in raw
    report.write_text(raw.replace(key,text+'\n\n'+key))
    print(len(pairs),stamp())
if __name__=='__main__':matched()
