import csv,hashlib,json,datetime
from pathlib import Path
history=Path('../unified-500-345/history.txt')
reference=Path('../raise-a-345/baseline.csv')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(name,v):
    with open(name,'x') as f:json.dump(v,f,ensure_ascii=False,indent=2)
def read(p):return json.loads(Path(p).read_text())
def rows(p):
    with open(p,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def wins():
    with history.open() as f:return {int(v['round']):v['number'] for v in csv.DictReader(f,delimiter='\t')}
def original():
    return {int(v['round']):[v['set'+str(s)] for s in range(1,5)] for v in rows(reference)[1:]}
def diff(a,b):return sum(x!=y for x,y in zip(a,b))
if __name__=='__main__':
    assert sha(history)=='f90e90deada800422683b48f0ed8438b9e4edb76736454834a6cfaff66717c73'
    assert sha(reference)=='51b0cf4c25959612b480cf653397d3bdb42031062527e6b0a5146ca5a8d25f16'
    truth=wins();a=original();assert list(truth)==list(range(1,346)) and list(a)==list(range(2,346))
    assert [x['actual'] for x in rows(reference)]==list(truth.values())
    assert all(len(v)==6 and v.isdigit() for v in truth.values())
    with open('history.dat','x') as f:
        for r,v in truth.items():print(r,v,file=f)
    with open('frozen.dat','x') as f:
        for r,t in a.items():
            assert all(len(x)==6 and x.isdigit() for x in t)
            assert sorted({x[-1] for x in t})==[x[-1] for x in t]
            print(r,*t,file=f)
    save('inputs.json',{str(p):sha(p) for p in [history,reference,'history.dat','frozen.dat','plan.json']})
    for j in range(3):
        bad=[r for r,row in a.items() if diff(row[j],row[j+1])<3]
        print('near',j+1,len(bad),bad[:10])
    print('historical repeats',[(r,s+1) for r,row in a.items() for s,v in enumerate(row) if v in list(truth.values())[:r-1]])
