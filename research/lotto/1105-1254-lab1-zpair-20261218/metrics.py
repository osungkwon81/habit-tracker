from zpick import *
from resume import main,changes
def process(p,i):
 pref=['','추가'][i]
 n=len(groups[i]);fac=n*149
 r=waitfor(out/(pref+'요약.json'),55)
 v=source(i)[1]['v'];target=v[:,:,7:9].mean((0,1)).max(0)*100/N
 ref=anchor(i);catalog=read('sel/등록.json')['rules'];u=[];rows0=[];cohorts={};allcaps=[]
 seen=set();pure=set();flag=[];reps={};zlist=[]
 def bound(tag,z):
    maxima=z.reshape(n,3,50).mean((0,2))*100/N
    b=((maxima[0]+2*maxima[2])/3-target[0])/3
    return [tag,*maxima,*target,b,b-target[1]]
 for t in p['tags']:
    t0=read(f'sel/{t}{i}.diag');comp=read(f'sel/{t}{i}.compare')
    mix,kind,num=(arms|changes)[t]
    assert [mix,kind,num]==t0['type']
    assert sha(f'sel/{t}{i}.max')==t0['top']
    cap=np.fromfile(f'sel/{t}{i}.max','i4')
    allcaps.append(cap);caps=bound(t,cap)
    assert abs(caps[-2]-t0['cap'])<1e-9
    zlist.append(caps);ix,info=get(t,i)
    raw=r['raw'][t]
    def cases(label):
        c=p['fixed'][label];return [comp['used'][c],comp['rows'][c],comp['diff'][c]]
    rows0.append([t,mix,kind,num,num/120,*[raw[f] for f in ['mean','sd','sdDraw','theory']],t0['matched'],t0['eligible'],t0['survived'],t0['maxfinal'],n*150-comp['same'],*cases(base[1]),*cases(base[2]),*cases('main')])
    for col,rule in enumerate(catalog):
        key=t+'-'+rule[0]
        d=info['metrics'][info['aliases'][col]];sig=comp['sig'][col]
        representative=reps.setdefault(sig,key)
        seen.add(sig)
        if not mix:pure.add(sig)
        lift=min(d['delta'])>0
        move=d['rise']>ref[0] and d['fall']<ref[1]
        u.append([key,representative,*d['avg'],*d['delta'],*np.array(d['period']).T.ravel(),d['rise']/fac*100,d['fall']/fac*100,d['both'],lift,move,comp['used'][col],comp['rows'][col],comp['diff'][col]])
        flag.append([int(d['both']),int(lift),int(move and lift),int(d['both'] and lift)])
        if d['both'] or lift:cohorts[key]=[int(d['both']),int(lift),int(move)]
 assert len(u)==p['counts']['trials']
 zlist.extend([bound('순수 Z 전체',np.maximum.reduce(allcaps[:len(main)])),bound('모든 원본',np.maximum.reduce(allcaps))])
 for key,header,body in [('선발전체','설정 첫동일설정 자체 합산 자체차이 합산차이 초기자체 중기자체 최근자체 초기합산 중기합산 최근합산 동반상승률 동반하락률 세구간상승 평균동반개선 전환개선 집중출신게임 집중출신포함묶음 기본Z와다른묶음',u),('쌍추적','원본 보완 선택법 집중수 집중률 원본평균 표준편차 회차평균간표준편차 이론표준편차 실제포함수평균 평가진입 선택지잔존 최대최종 장별변화묶음 H규칙잔존 H규칙포함묶음 H규칙변경묶음 B규칙잔존 B규칙포함묶음 B규칙변경묶음 주규칙잔존 주규칙포함묶음 주규칙변경묶음',rows0),('상한','원본 초기최대 중기최대 최근최대 자체목표 합산목표 연속상승시합산상한 목표차이',zlist)]:
    assert all(len(q)==len(header.split()) for q in body)
    table(pref+key,[header.split()]+body)
 outstats=dict(when=time.time(),group=i,unique=len(seen),pure=len(pure),flags=np.sum(flag,axis=0),total=len(u),caps=zlist[-2:],cohorts=cohorts,raw=rows0)
 save(out/(pref+'선발집계.json'),outstats)
 print(i,len(seen),outstats['flags'],zlist[-1],flush=True)
if __name__=='__main__':
 p=plan()
 waitfor('선택지수.json',66)
 for i in range(2):process(p,i)
