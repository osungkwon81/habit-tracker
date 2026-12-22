from screen import HERE
import csv,json,gzip
rows=json.loads(gzip.decompress((HERE/'field-results.json.gz').read_bytes()))
board=json.loads((HERE/'field-summary.json').read_text())
assert len(rows)==389 and len({x['id'] for x in rows})==389 and rows[0]['id']==board['empirical']
base=board['baseline']['hits']
scoring=['기존 점수','데이터 강조','패턴 강조','분산 강조','중간 빈도 가점 제외','중간 빈도 가점 절반','패턴과 분산 강조','순위 백분위 합']
ranges=['상위 260','상위 520','상위 1300','상위 3000','160+60+40','세 번호 조합 분산 96+64']
selector=['기본 겹침 최소','최대 겹침 최소','앞 5게임 중복 비용 두 배','구간마다 1게임','번호 고르게 사용','첫 게임 후보 4개','단일 교체 반복','핵심 번호 두 개 우선']
other={384:('기존 점수','앞 5게임 고정','뒤 5게임만 전체 재선발과 교체'),385:('균등 추출','같은 원본 12000','무작위'),386:('기존 점수','상위 260','무작위'),387:('기존 점수','같은 원본 12000','기본 겹침 최소'),388:('앱 자동','전체 조합','무작위')}
with (HERE/'균형형_384개_성적.csv').open('x',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['분류','실험 순위','번호','점수','후보 범위','선택 방법','적중 묶음','전체 묶음','적중률','현행 대비 묶음 차이','당첨 게임 수','5등','4등','3등','2등','1등','시드 승','시드 무','시드 패','1001~1100회','1101~1200회','1201~1253회']+[f'시드 {p}' for p in range(2,14)])
    for i,row in enumerate(rows,1):
        k=row['id']
        design=other[k] if k in other else (scoring[k//48],ranges[k//8%6],selector[k%8])
        grade=row['grade1to5']
        assert sum(row['byWindow'])==sum(row['seedHits'])==row['hits'] and sum(grade)>=row['hits']
        a,b=row['seedWins'],row['seedLosses']
        w.writerow(['후보' if i<=384 else '기준' if k==0 else '대조',i if i<=384 else '',f'B{k:03}',*design,row['hits'],3036,f"{row['pct']:.3f}%",row['hits']-base,sum(grade),*reversed(grade),a,12-a-b,b,*row['byWindow'],*row['seedHits']])
print('384 candidate rows and 5 controls exported')
