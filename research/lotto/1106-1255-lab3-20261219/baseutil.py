import os,time,json,csv,hashlib,subprocess,math
from pathlib import Path
import numpy as np
from statistics import NormalDist
from datetime import datetime,timezone,timedelta
out=Path('result')
start=int(Path('start.time').read_text())
end=start+3600
train=list(range(2001,2017))
test=list(range(2101,2201))
more=list(range(3001,3011))
def digest(file):
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()
def save(p,data):
    with open(p,'x') as f:json.dump(data,f,ensure_ascii=False,indent=1,default=lambda x:x.tolist())
def read(p):
    return json.loads(Path(p).read_text())
def table(p,header,rows):
    with open(p,'x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(header)
        for line in rows:
            assert len(line)==len(header)
            w.writerow(line)
def now():
    return datetime.now(timezone(timedelta(hours=9))).isoformat(timespec='seconds')
def getcodes(tag):return list(map(int,Path('result/'+tag+'.codes').read_text().split()))
def writecodes(tag,codes):
    assert len(codes)==len(set(codes))
    with (out/(tag+'.codes')).open('x') as f:
        for val in codes: print(val,file=f)
def evaluate_design(codes,z):
    # shape: seed, time, case, fields
    assert z.shape[:3]==(16,150,len(codes))
    hit=(z[:,:,:,9]>=3)
    assert np.array_equal(hit,z[:,:,:,:5].sum(-1)>0)
    avg=hit.mean(0)
    chunks=avg.reshape(3,50,-1).mean(1)
    ref=np.maximum(chunks[:,:2].max(1,keepdims=True),0)
    delta=chunks-ref
    mean=chunks.mean(0);worst=delta.min(0);upper=(z[:,:,:,9]>=4).mean((0,1))
    # Strongest worst period first, followed by whole interval and 4+.
    order=np.lexsort((np.array(codes),-upper,-mean,-np.round(worst,10)))
    return order,chunks,mean,worst,upper
def write_design(file,codes,z,names,candidates):
    order,chunks,mean,worst,upper=evaluate_design(codes,z)
    table(out/file,['번호','설계 계열','대표','955~1004','1005~1054','1055~1104','전체 적중 비율','최저 구간 대비 차이','4등 이상 회차 비율','5등','4등','3등','2등','1등'],[
       [codes[i],names[codes[i]],int(codes[i] in candidates),*chunks[:,i],mean[i],worst[i],upper[i],*z[:,:,i,:5].sum((0,1))] for i in order])
def code_name(i):
    if i==0:return '균형형 I09-03'
    if i==1:return '균등 무작위'
    if 100<=i<=105:return ['두 세트 분리','6게임 교차·4게임 독립','원형 교차','5게임 집중·5게임 순환','두 묶음 내부 교차','4게임씩 두 묶음과 연결'][i-100]
    k=i//100;v=i%100;a=v//4;b=v%4
    w=[24,52,104,312][b]
    if k in (2,3):return ['다빈도','저빈도','빈도 상승','빈도 하락','오래 쉰 번호','최근 번호'][a]+f' {w}회 {2 if k==2 else 5}개 경쟁'
    if k==4:return ('희소 번호쌍' if a%2 else '다빈도 번호쌍')+f' {w}회 {3+4*(a//2)}개 경쟁'
    if k==5:return f'지난 {w}회 중 {a+1 if a<5 else "가변"}개 재사용'
    if k==6:return f'유사 회차 직후 {1+2*(a%3)}개 {w}회 {7 if a<3 else 20}개 참고'
    if k==7:return ['무작위','다빈도','저빈도','최근 상승'][b]+f' {[10,16,22,28,34,40][a]}개 안에서 생성'
    if k==8:return ['무작위','다빈도','저빈도','최근 상승'][b]+f' {min(a+1,5)}개 고정'+(' 절반만' if a==5 else '')
    if k==9:return ['합계 극단','연속수 집중','끝수 집중','홀짝 극단','좁은 범위','넓은 범위'][a]+f' {4<<b}개 비교'
    if k==10:return ['직전','2회 전','최근 8회 중 하나','최근 52회 중 하나'][b]+' '+['0개','1개','2개','3개','0~3개','0·2·4개'][a]+' 재사용'
    if k==11:return ('희소' if a%2 else '다빈도')+f' 세 번호 {w}회 {3<<(a//2)}개 비교'
    if k in (12,13):return ('두 세트 분리' if k==12 else '6게임 교차')+' '+['다빈도','저빈도','빈도 상승','빈도 하락','7회 근방','7회 반대'][a]+f' {w}회 우선'
    if k==14:return f'과거 {[1,2,4,8,16,32][a]}회 간격 '+['조합 재사용','공통 이동','개별 이동','번호 치환'][b]
    if k==15:return ('과거 회피' if a%2 else '과거 재현')+f' {w}회 {5<<(a//2)}개 비교'
    if k==16:return ('번호' if a<3 else '게임')+f' 교체 {12<<(a%3)}번 '+['당첨 중복','3개 겹침','제곱 중복','2개 겹침'][b]+' 최소화'
    if k in (17,18,19):return ['강세 추종','약세 반전','7+3 재조립'][k-17]+f' {4<<b}회 '+['적중','상위 등수','2개 일치','총 일치','최근 가중','상위 반대'][a]
    raise ValueError(i)
