from observed import *
def collect():
 meta,m,_=loadmenu();s,_=allrefs();u=actual()
 rows=np.loadtxt(cov/'draws.tsv',dtype='i4')[-150:]
 primary=meta['keys'].index(meta['goals']['main'])
 results=[];change=[];count=0;chains=[]
 demos=[];dates={}
 def fmt(t):return ' '.join(f'{i:02}' for i in sorted(t))
 for t,r in enumerate(rows):
    key=int(r[0]);assert key==1105+t
    actualset=set(map(int,r[1:7]));bonus=int(r[7]);assert len(actualset)==6 and bonus not in actualset
    cache={}
    def grade_one(mask):
        if mask in cache:return cache[mask]
        card={i for i in range(1,46) if mask&(1<<(i-1))};assert len(card)==6
        hit=card&actualset;c=len(hit)
        g=1 if c==6 else (2 if bonus in card else 3) if c==5 else 4 if c==4 else 5 if c==3 else 0
        cache[mask]=(g,card,hit)
        return cache[mask]
    for j,seed in enumerate(seeds):
        assert bool(u['f'][j,t])==any(grade_one(a)[0] for a in s['anchor'][j,t].tolist())
        for k,name in enumerate(meta['keys']):
            old=int(u['h'][j,t-1,k]) if t else 0
            now=int(u['h'][j,t,k]);chosen=m['g'][j,t,k,u['action'][j,t,k]]
            correct=[0,0,0,0,0]
            for game in chosen.tolist():
                g,card,hit=grade_one(game)
                if g:
                    correct[5-g]+=1
                    if k==primary:
                        ex=[seed,key,fmt(actualset),bonus,fmt(card),fmt(hit),g]
                        if g<=3 or (seed==2168 and 1189<=key<=1195) or (seed==2123 and 1218<=key<=1219):demos.append(ex)
            assert list(u['c'][j,t,k])==correct
            assert now==max([a+1 for a,b in enumerate(correct) if b] or [0])
            if now>old>0:change.append([name,seed,key-1,6-old,key,6-now])
            count+=1
 for k,name in enumerate(meta['keys']):
    for j,seed in enumerate(seeds):
        run=[];h=u['h'][j,:,k]
        for t,v in enumerate(list(h)+[0]):
            if v:run.append(6-int(v))
            elif run:
                if len(run)>=2:chains.append([name,seed,1105+t-len(run),1104+t,len(run),' '.join(map(str,run))])
                run=[]
 assert sum(r[4]-1 for r in chains if r[0]==meta['goals']['main'] and r[1]<=2171)==542
 table('연속구간','방식 시드 첫회 마지막회 연속길이 최고등수순서',chains)
 table('연속등수상승','방식 시드 직전회 등수 다음회 다음등수',change)
 table('주후보확인사례','시드 회차 본번호 보너스 적중게임 일치번호 등수',demos)
 save(out/'등수검산.json',dict(when=time.time(),sets=count,keys=meta['keys'],games=count*10,method='1~45 독립 집합으로 모든 선택 결과의 일치수 및 보너스 재확인',examples=demos))
 print('confirmed',count,int(time.time()),flush=True)
if __name__=='__main__':collect()
