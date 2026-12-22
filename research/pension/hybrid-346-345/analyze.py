"""Draw-weighted analysis of the preselected candidates and paired changes."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent / 'eight-directions-345'))
import summarize as stat
stat.HERE = HERE
BASE = 3019875
CONTROLS = [0,BASE,-1]
PLAN = stat.read('plan.json')
LOCK = {int(s.split()[0]):int(s.split()[1]) for s in (HERE/'locked.txt').read_text().splitlines()}
IDS = list(LOCK)
ALL = CONTROLS+IDS
assert stat.digest(HERE/'locked.txt') == (HERE/'lock.sha256').read_text().split()[0]
assert stat.digest(HERE/PLAN['history']) == PLAN['sha256']

def save(name, data):
    with (HERE/name).open('x',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,separators=(',',':'))

def load_panel(name, n):
    results, rows = {}, {}
    for label, keys in [('reference',CONTROLS),('mixed',IDS)]:
        label = name.format(label)
        summary, full = stat.collect(label,keys,n)
        results.update(summary)
        rows.update(full)
    changes = {k:[] for k in IDS}
    for line in (HERE/(name.format('mixed')+'-changes.txt')).read_text().splitlines():
        k,r,*t = map(int,line.split())
        assert len(t)==13 and sum(t[:4])==n and r==157+len(changes[k])
        for i,metric in [(5,'any'),(7,'sixth'),(9,'multi')]:
            assert t[i]-t[i+1]==rows[k][r][metric]-rows[BASE][r][metric]
        changes[k].append(t)
    for line in (HERE/(name.format('mixed')+'-seeds.txt')).read_text().splitlines():
        k,*seq = map(int,line.split())
        assert all(sum(seq[i:i+3])==n for i in (0,3,6)) and len(changes[k])==189
        results[k]['seedComparison']=seq
        results[k]['switches']=list(map(sum,zip(*changes[k])))
    def hits(k):
        return {(e['round'],e['offset']) for e in results[k]['firstEvents']}
    for k in ALL:
        if k!=0: assert results[k]['all']['pairs']==n*189
        results[k]['keptBase']=len(hits(k)&hits(BASE))
        results[k]['keptApp']=len(hits(k)&hits(0))
    return results,rows

def primary():
    old,_ = load_panel('{}-old',3)
    assert [old[0]['all'][f] for f in stat.FIELDS]==[227,36,1,76,187,564,263]
    assert old[0]['firstEvents'][0]['round']==309
    previous = HERE.parent/'eight-directions-345'/'original.txt'
    for k in CONTROLS:
        for_read=lambda f:[s for s in f.read_text().splitlines() if int(s.split()[0])==k]
        assert for_read(HERE/'reference-old.txt')==for_read(previous)
    new,rows = load_panel('{}',20480)
    factors,_ = stat.collect('factors',[-34,-36],20480)
    comparisons={}
    for k in [BASE]+IDS:
        for other in CONTROLS:
            if k==other: continue
            for f in ['any','total','sixth','seventh','multi']:
                comparisons[f'{k}/{other}/{f}']=[[(rows[k][r][f]-rows[other][r][f])*1000/20480 for r in range(157,346)]]
    for k in ALL:
        for f in ['any','total']:
            use=[row[f]*1000/20480 for row in rows[k].values()]
            comparisons[f'{k}/trend/{f}']=[use[:63],use[-63:]]
    interval = stat.intervals(comparisons)
    save('primary.json',dict(primary=new,old=old,factors=factors,interval=interval))
    for k in (BASE,*IDS):
        print(k,'any vs app',interval[f'{k}/0/any'],'change',interval[f'{k}/trend/any'], 'kept',new[k]['keptBase'])
    print('95% intervals',len(comparisons))

if __name__=='__main__':
    primary()
