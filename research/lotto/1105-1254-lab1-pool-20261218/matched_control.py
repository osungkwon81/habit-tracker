from output_pool import *
def contrast():
    plan=frozen()
    rows=[];pairs=[]
    for i,part in enumerate(['main','extra']):
        label=['기본','추가'][i]
        pre='' if not i else '추가'
        d=summary(part)
        base=original(part);tr=truth()
        fixed=(np.bitwise_count(base['anchor']&tr[None,:,0,None])>=3).any(-1)
        n=len(base)
        with (result/(pre+'회차별.csv')).open(encoding='utf-8-sig') as f:
            all_t=list(csv.reader(f))[1:]
        for t in order:
            z=np.stack([np.fromfile(f'runs/{t}/{u}.raw','<i4').reshape(150,12) for u in groups[i]])
            hits=z[:,:,:5].sum(-1)
            assert abs(hits.mean()-d['raw'][t]['mean'])<1e-9
            # Ten uniformly sampled without replacement, conditional on the observed result.
            miss=np.prod(1-hits[:,:,None]/(12000.-np.arange(10)),axis=-1)
            a=1-miss;b=a*~fixed;c=fixed+b
            assert np.allclose(c,1-miss*~fixed) and not (c>1).any()
            names=list(dict.fromkeys([plan['byBank'][t]['main'],plan['byBank'][t]['common_equal']]+[k for k in reportkeys(plan) if k.startswith(t+'-')]))
            for span in [50,100,150]:
                for k in names:
                    q=d['details'][k]['bins']['최근'+str(span)]
                    xx=a[:,-span:].mean()*100;zz=c[:,-span:].mean()*100;yy=b[:,-span:].sum()/n
                    assert abs((q['jp']-zz)-100*(q['solo']-yy)/span)<1e-9
                    rows.append([label,t,k,span,xx,q['p'],q['p']-xx,yy,q['solo'],q['solo']-yy,zz,q['jp'],q['jp']-zz])
            for k in names:
                v=np.array([[int(row[6]),int(row[8])] for row in all_t if row[0]==k])
                assert v.shape==(150,2)
                for j,r in enumerate([a,c]):
                    diff=(v[:,j]/n-r.mean(0))*100
                    pairs.append([label,t,k,['자체','합산'][j],*ci(diff,plan['counts']['total']*10)])
    write('같은원본무작위대조',['구분 원본 설정 최근회차수 무작위자체기대% 선발자체% 자체차이%p 무작위단독기대 선발단독 단독차이 무작위합산기대% 선발합산% 합산차이%p'.split()]+rows)
    write('같은원본적중차이',['구분 원본 설정 지표 차%p 95하한 95상한 보정하한 보정상한'.split()]+pairs)
    print(len(rows),len(pairs),time.time())
if __name__=='__main__':
    while not (result/'추가요약.json').exists():
        if time.time()>1797596100:raise TimeoutError()
        time.sleep(4)
    contrast()
