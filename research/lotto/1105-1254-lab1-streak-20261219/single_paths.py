from observed import *
def main():
    meta,m,_=loadmenu()
    s,_=allrefs()
    paths=16384
    keys=['기존',z,meta['goals']['main'],'S_A4800','S_MA','독립균등']
    p=[meta['keys'].index(k) for k in keys]
    gate=np.asarray(meta['gates'],'i4')[p]
    save('경로비교계획.json',dict(when=time.time(),paths=paths,seeds=seeds[:71],keys=keys,salt='0x43F82D4A9901FE23^((seed*65536+h)*0x6A89CC85418DE713)',proof={j:sha(j) for j in ['single.cpp','single','single_paths.py','고정메뉴.json']},scope='각 경로마다 한 시드, 한 추첨열을 여섯 방식에 함께 적용. 고정된 게임 선택지로 직전 적중 전환을 갱신하며 최근 50회와 150회를 비교한다.'))
    def task(j):
        src=gate.tobytes()+s[j]['anchor'].tobytes()+np.ascontiguousarray(m[j]['g'][:,p]).tobytes()
        buf=subprocess.check_output(['./single',str(paths),str(seeds[j]),str(len(p))],input=src)
        q=np.frombuffer(buf,'u1').reshape(paths,2,len(p),7)
        assert (q[:,0]>=q[:,1]).all()
        assert np.array_equal(q[...,0]>0,q[...,4]>=2)
        assert np.array_equal(q[...,1]>0,q[...,3]>=2)
        assert (q[...,0]>=q[...,2]).all()
        if j%10==0:print(j,time.time(),flush=True)
        return q
    with ThreadPoolExecutor(max_workers=2) as pool:a=np.concatenate(list(pool.map(task,range(71))))
    ref=wait(out/'기간확률.json',-90)
    lookup={(r[0],r[1]):np.array(r[2:]) for r in ref['data']}
    rows=[];rates=[];maxerr=0
    for t,L in enumerate([150,50]):
        for j,key in enumerate(keys):
            y=a[:,t,j]
            z0=a[:,t,2]
            a0,b,c,q,h,_,_=y.T
            freq=100*np.array([np.mean(x) for x in [h>=2,h>=3,h>=4,h>=5,h>=7,c>0,q>=2,q>=3,q>=4,q>=5]])
            target=lookup[key,L][3:]
            err=np.abs(freq-target)
            maxerr=max(maxerr,err.max())
            assert np.all(err<=6*np.sqrt((100-target)*target/len(y))+1000/len(y))
            rates.append([key,L,*freq,err.max()])
            for g,title in enumerate(['연속쌍','4등이상','등수상승','최고등수','최장연속','당첨회차','합산당첨회차']):
                delta=z0[:,g].astype(int)-y[:,g]
                rows.append([key,L,title,delta.mean(),(delta>0).mean()*100,(delta==0).mean()*100,(delta<0).mean()*100,*np.quantile(delta,[.025,.975])])
            positive=(z0[:,:3]>y[:,:3]);negative=(z0[:,:3]<y[:,:3])
            rows.append([key,L,'세항목모두',None,positive.all(1).mean()*100,None,negative.all(1).mean()*100,None,None])
    table('경로직접비교','비교기준 기간 항목 주후보평균차 앞섬 같은값 뒤처짐 2.5% 97.5%',rows)
    table('기간검산','방식 기간 2연속 3연속 4연속 5연속 7연속 등수상승 4등이상 3등이상 2등이상 1등 최대오차pp',rates)
    save(out/'경로직접비교.json',dict(when=time.time(),n=len(a),maxerror=maxerr,rows=rows,proof=hashlib.sha256(a.tobytes()).hexdigest()))
    print(len(a),maxerr,int(time.time()),flush=True)
if __name__=='__main__':main()
