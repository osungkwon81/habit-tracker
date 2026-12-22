from metrics10 import *
import csv
def verify():
    tags=[f'p{i}' for i in range(2,31,4)]
    full=json.loads((HERE/'all32.json').read_text())
    best=full['retrospectiveBest']
    counts=[]
    masks=[]
    expected=[]
    audit={}
    runs=0
    for tag in ['build','choose']+tags:
        x=json.loads((HERE/f'{tag}-audit.json').read_text())
        assert x['n']==x['distinctInputs']
        runs+=x['n']*x['variants']
        audit[tag]=x
    for tag in tags:
        d=load_chunk(tag)
        p=np.load(HERE/f'{tag}-hybrid.npz')
        index=np.arange(4)*253+127
        masks.extend(d['group'][index[:,None,None],p['idx'][index]])
        expected.extend(p['fair'][index])
        if full['summary'][str(best)]['fair'] is None:
            x=selections(d,[best])
            counts.append(exact(x).mean(axis=0)[0])
    query=''.join('1253 '+' '.join(map(str,g))+'\n' for group in masks for g in group)
    run=subprocess.run([WORK/'cover'],input=query,text=True,capture_output=True,check=True)
    output=np.array(run.stdout.split(),dtype='i4').reshape(-1,3)
    assert np.array_equal(output,np.array(expected))
    totalExhaustive=sum(x['exhaustive'] for x in audit.values())+output.size
    with (HERE/'최종10게임_비교.csv').open(encoding='utf-8-sig') as f:
        entries=list(csv.reader(f))
    assert len(entries)==270 and len({r[0] for r in entries[1:]})==269 and all(len(r)==34 for r in entries)
    for row in entries[1:]:
        i=str(int(row[0][1:])) if row[0].startswith('C') else row[0]
        record=full['summary'][i]
        assert [int(row[pos]) for pos in (4,14,24)]==record['byGroup']
        assert all(sum(int(row[pos+j]) for pos in (8,18,28))==record['grade5to1'][j] for j in range(5))
    bestFair=float(np.mean(counts)*100/8145060) if counts else full['summary'][str(best)]['fair']
    writej('checks.json',dict(rows=len(entries)-1,primaryAudits=audit,allExhaustive=totalExhaustive,retrospectiveFair=bestFair,selectionBatches=runs+8096*3))
    print('Checked all CSV rows',len(entries)-1,'full enumerations',totalExhaustive,'leader fair',bestFair,flush=True)
if __name__=='__main__':verify()
