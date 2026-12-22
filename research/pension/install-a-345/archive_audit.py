from metrics import *
from pathlib import Path
import subprocess,sys
def tables(file):return {int(row['round']):[row[f'set{k}'].zfill(6) for k in range(1,5)] for row in rows(file)}
def audit(tmp):
    wide=tables('wide.csv');truth=wins()
    assert tables('original-check.csv')==original()
    stats=group(truth,wide)
    for k in ['2','4']:
        print(k,stats[k]['all']['cum'],stats[k]['later']['cum'],flush=True)
    save('wide-stats.json',stats)
    path=tmp/'prefix'
    path.mkdir()
    full=Path('wide.csv').read_text().splitlines()
    assert len(full)==345
    log=[]
    for i,cut in enumerate([30,93,156,219,282,344]):
        with (path/'history.dat').open('w') as f:
            for r in range(1,cut+1):print(r,truth[r],file=f)
            print(cut+1,str((int(truth[cut+1])+555555)%1000000).zfill(6),file=f)
        target=path/f'prefix-{cut}.csv'
        with (path/'replay.log').open('a') as out:
            subprocess.run(['java','-Xmx1000m','-XX:ActiveProcessorCount=2','-cp',str(tmp/'archive'),
               'OriginalWalk','walk',str(cut+1),target.name],cwd=path,stdout=out,check=True)
        fragment=target.read_text().splitlines()
        assert fragment==full[:cut+1],cut
        log.append(dict(knownThrough=cut,fakeTarget=cut+1,issued=4*cut,identical=True,input=sha(path/'history.dat'),digest=sha(target)))
        print('OK through',cut+1,flush=True)
    save('archive-checks.json',log)
if __name__=='__main__':audit(Path(sys.argv[1]))
