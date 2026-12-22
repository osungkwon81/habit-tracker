from score import *
import math
def main():
    stamp=Path('multi.log').read_text().splitlines()[-1].split()
    assert stamp[1]=='complete'
    trials=np.loadtxt('null.csv',skiprows=1,delimiter=',')
    n=len(trials)
    assert n==int(stamp[2]) and np.array_equal(trials[:,0],np.arange(n)) and n%64==0
    observed=totals(range(13,37))
    diffs={}
    for key,data in zip(('hit','upper','comp'),(trials[:,3]-trials[:,1],trials[:,4]-trials[:,2],trials[:,5])):
        y=observed[key]
        i=int(y[:K].argmax());gap=(y[i]-y[APP])*(observed['n'] if key=='comp' else 1)
        exceed=int((data>=gap-1.e-8).sum())
        diffs[key]=dict(best=code(i),gap=gap,exceed=exceed,frequency=exceed/n,avg=float(data.mean()),interval=np.quantile(data,[.025,.975]))
    distinct=np.loadtxt('distinct.csv',skiprows=1,delimiter=',')
    assert np.array_equal(distinct[:,0],np.arange(1001,1254))
    first=read('audit.json')['first24Rounds']
    chances={}
    for i,label in enumerate(('2048','app'),1):
        x=distinct[:,i]/8145060
        a=np.ones(1)
        for p in x:a=np.convolve(a,np.array([1-p,p]))
        chances[label]=dict(mean_tickets=distinct[:,i].mean(),expected=x.sum(),prob_any=1-a[0],prob_ge_observed=a[first:].sum())
    save('selection-effect.json',dict(finished=int(stamp[0]),duration=int(stamp[0])-start(),simulations=n,tests=diffs,distinct=chances))
    print(n,'전략별 최대 차이 재현 비율',[(j,round(y['frequency']*100,3)) for j,y in diffs.items()])
    print('1등',first,chances)
if __name__=='__main__':main()
