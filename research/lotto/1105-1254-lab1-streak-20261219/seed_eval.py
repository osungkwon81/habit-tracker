from observed import *
def summary():
    m=read('고정메뉴.json');u=dict(actual())
    names=m['keys']
    choices=[m['goals'][t] for t in ['main','main_first','main_then','reach','guard','streak','ascend','top4']]
    base=['기존',z,'독립균등']
    rows=[];flat=[];raw=[]
    for tag,start,stop in [('기본',0,71),('추가',71,81)]:
        known=read(out/('실측.json' if not start else '추가실측.json'))['details']
        for window,l,r in windows:
            s=u['h'][start:stop,l:r]
            anchor=u['f'][start:stop,l:r,None]
            hits=s>0;pair=hits[:,1:]&hits[:,:-1];rise=(s[:,1:]>s[:,:-1])&hits[:,:-1]
            grades=(s>=2);triple=pair[:,1:]&pair[:,:-1]
            stats={
                '연속쌍':pair.sum(1),'4등이상':grades.sum(1),'등수상승':rise.sum(1),
                '3연속':triple.sum(1),'당첨회차':hits.sum(1),'단독당첨':(hits&~anchor).sum(1),'합산당첨':(hits|anchor).sum(1),'최고등수':s.max(1).astype(int)}
            for j,key in enumerate(names):
                fact=known[key][window]
                for label,field in zip(stats,['pairs','high','better','triple','own','solo','joint']):
                    x=stats[label][:,j].mean()
                    if field in ['own','joint']:x*=100/(r-l)
                    assert abs(x-fact[field])<1e-9
                for q,seed in enumerate(seeds[start:stop]):
                    raw.append([tag,seed,window,key,*[v[q,j] for v in list(stats.values())[:-1]],6-s[q,:,j].max() if s[q,:,j].max() else '미당첨'])
            for key in choices:
                j=names.index(key)
                for b in base:
                    f=names.index(b)
                    better=[]
                    for label,x in stats.items():
                        d=x[:,j]-x[:,f]
                        line=[tag,window,key,b,label,int((d>0).sum()),int((d==0).sum()),int((d<0).sum()),np.median(d),d.mean(),d.min(),d.max()]
                        rows.append(line)
                        if label in ['연속쌍','4등이상','등수상승']:better.append(d)
                    D=np.array(better)
                    flat.append([tag,window,key,b,len(d),(D.min(0)>0).sum(),(D.max(0)<0).sum(),((D.min(0)>=0)&(D.max(0)>0)).sum(),((D.max(0)<=0)&(D.min(0)<0)).sum(),(D==0).all(0).sum()])
    table('시드성적','시드군 시드 기간 방식 연속쌍 4등이상 등수상승 3연속 당첨회차 단독당첨 합산당첨 최고등수',raw)
    table('시드우열','시드군 기간 방식 비교대상 지표 앞섬 같음 뒤처짐 차이중앙값 차이평균 최소차이 최대차이',rows)
    table('세지표우열','시드군 기간 방식 비교대상 개수 모두개선 모두저조 하락없이개선 개선없이하락 세지표동일',flat)
    save(out/'시드비교.json',dict(when=time.time(),all=flat,each=rows,keys=choices))
if __name__=='__main__':summary()
