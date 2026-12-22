from zpick import *
from resume import main,changes
def verify():
 p=plan();assert p['tags']==main+list(changes)
 evidence={}
 for fn in ['등록.json','state/기준.json','sel/등록.json','state/재현계획.json']:
    for k,v in read(fn)['files'].items():assert sha(k)==v
 q=read(out/'선발집계.json');e=read(out/'추가선발집계.json')
 assert q['total']==e['total']==p['counts']['trials']
 counts={};prior=[]
 for i,pref in enumerate(['','추가']):
    result=read(out/(pref+'요약.json'));assert result['plan']==sha(out/'후보확정.json')
    details=result['details']
    before=read(hzdir/'결과'/(pref+'요약.json'))
    for k in base:
        assert details[k]['grade']==before['details'][k]['grade']
        for m in ('steps','rise','fall','prob'):assert np.allclose(details[k][m],before['details'][k][m],rtol=0,atol=1e-10)
    for k in details:
        z=details[k];total=z['bins']['최근150'];n=len(groups[i])
        assert total['h']==sum(z['bins'][s]['h'] for s in ['최근50','초기50','중간50'])
        assert abs(total['solo']*n-total['b'])<1e-6
        assert total['j']-total['b']==details[base[0]]['bins']['최근150']['j']-details[base[0]]['bins']['최근150']['b']
        if k not in base:
            m=read(path(k[0],i).with_suffix('.json'))
            a=m['metrics'][m['aliases'][p['stats'][k]['col']]]
            assert np.allclose(z['steps'],a['period'],rtol=0,atol=1e-10)
            assert z['up']==a['rise'] and z['down']==a['fall']
    counts[pref+'주요방식수']=len(details)
    for tag in p['tags']+['0']:
        st=read(f'sel/{tag}{i}.diag')
        assert st['type']==list((arms|changes|{'0':(3,1,0)})[tag])
        a=read(f'runs/{tag}/plan.json')
        assert a['kind']==sum(x*y for x,y in zip(st['type'],[100000,10000,1]))
        for seed in groups[i]:
            fn=Path(f'runs/{tag}/{seed}.json');o=read(fn)
            assert sha(fn.with_suffix('.raw'))==o['grade']
            assert sha(fn.with_suffix('.bin'))==o['data']
            evidence[str(fn)]=sha(fn)
        if tag!='0':
            a=read(f'sel/{tag}{i}.compare')
            for k in base[1:]:
                c=p['fixed'][k]
                assert a['diff'][c]==st['ref'][k]['changed'] and a['used'][c]==st['ref'][k]['retained']
 save('확인.json',dict(when=time.time(),files=evidence,counts=counts,retained=base,total=q['total'],advanced=[k for k,a in q['cohorts'].items() if a[1] and e['cohorts'].get(k,[0,0])[1]]))
 print(counts,int(time.time()))
if __name__=='__main__':
 waitfor(out/'추가보완대조.json',30);verify()
