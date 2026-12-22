import csv
from train import *
def best(numbers,actual,count):
    def score(x):
        for j in range(1,7):
            if (x-actual)%10**j:return j-1
        return 6
    return max(score(x) for x in numbers[:count])
def summarize(draws):
    vals=[]
    for p in ('pair','four'):
        vals.extend(sum(d[p]>=k for d in draws) for k in range(1,7))
    return vals
def entries(raw,truth):
    assert len(raw)==4*len(truth)
    result=[]
    for j,(r,g,y) in enumerate(truth):
        numbers=raw[4*j:4*j+4]
        assert len(set(x%10 for x in numbers))==4
        result.append(dict(round=r,group=g,actual=f'{y:06}',tickets=[f'{x:06}' for x in numbers],
                           pair=best(numbers,y,2),four=best(numbers,y,4)))
    return result
def split_counts(draws):
    return [summarize(draws[j:j+63]) for j in range(0,len(draws),63)]
def line(key,title,n,ident,family,counts,draws):
    return dict(key=key,title=title,n=n,id=ident,method=family,p=counts[:6],f=counts[6:],
                single_p=exact(counts[:6]),single_f=exact(counts[6:]),draws=draws)
def dump_tables(results):
    titles=[f'{k}세트 {g}등'+(' 이상' if g!='1' else '') for k in (2,4) for g in labels]
    exactnames=[f'{k}세트 최고 {g}등' for k in (2,4) for g in labels]
    with open('comparison.csv','x',encoding='utf-8-sig') as fp,open('rounds.csv','x',encoding='utf-8-sig') as fr:
        w=csv.writer(fp);d=csv.writer(fr);level=['미당첨','7등','6등','5등','4등','3등','1등']
        w.writerow(['분류','끝 고정','번호','방식','기간',*titles,*exactnames])
        d.writerow(['분류','끝 고정','번호','회차','당첨 조','당첨번호','첫 번째','두 번째','세 번째','네 번째','첫 2세트 최고','첫 4세트 최고'])
        for item in results['rows']:
            lead=[item['title'],item['n'] or '-',item['id']]
            for period,counts in zip(('31~282회','283~345회'),(item['train'],item['p']+item['f'])):
                w.writerow([*lead,item['method'],period,*counts,*exact(counts[:6]),*exact(counts[6:])])
            for r in item['draws']:
                d.writerow([*lead,r['round'],r['group'],r['actual'],*r['tickets'],level[r['pair']],level[r['four']]])
