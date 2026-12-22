import csv
from pathlib import Path
def read(name):
    with Path(name).open(encoding='utf-8-sig') as f:
        yield from csv.DictReader(f)
GRADES=['7','6','5','4','3','1']
FIELDS=[a+g for a in 'pf' for g in GRADES]
def metrics(row):return [int(row[x]) for x in FIELDS]
def rows(files=('audit.csv','portfolios.csv')):
    out={}
    for name in files:
        for r in read(name):
            out[(int(r['fit']),int(r['id']),int(r['from']))]=r
    return out
def ranked(d,fit,band=0,only_up=False):
    candidates=[]
    for (cut,i,start),r in d.items():
        if cut!=fit or start!=2 or band and i//10000000!=band:continue
        last=d[(fit,i,283)]
        if only_up and int(r['down'])-(0 if fit==345 else int(last['down'])):continue
        vals=metrics(r)
        if fit==282:vals=[a-b for a,b in zip(vals,metrics(last))]
        score=(-int(r['tier']),*[-n for n in reversed(vals[7:])],int(r['size']),i)
        candidates.append((score,i))
    return [x[1] for x in sorted(candidates)]
def run():
    d=rows()
    finalist={}
    for fit in (282,345):
        for group in [0,62,63,65]:
            lead=ranked(d,fit,group)[0]
            print(fit,group,lead,metrics(d[fit,lead,2 if fit==345 else 283]))
            finalist.setdefault((fit,lead),[]).append('leader'+str(group))
        for i in [650000063,650000062,650000061,650000091,650000081,650000079,620000329,620000310,620000555,630000366]:
            finalist.setdefault((fit,i),[]).append('compare')
        if fit==345:
            winner=ranked(d,fit,only_up=True)[0]
            finalist.setdefault((fit,winner),[]).append('no-loss')
            print('no-loss',winner)
    with open('shortlist.csv','x') as out:
        print('fit,id,reason',file=out)
        for (fit,i),tags in sorted(finalist.items()):
            print(fit,i,'|'.join(tags),sep=',',file=out)
    for fit in [282,345]:
        raw=[r for (cut,i,start),r in d.items() if cut==fit and start==2]
        print('Fit',fit,len(set(r['sha256'] for r in raw)),len(set(r['sha256'] for r in raw if int(r['tier'])>0)),len(set(r['sha256'] for r in raw if int(r['tier'])==3)))
if __name__=='__main__':run()
