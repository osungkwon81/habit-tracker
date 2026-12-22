from review import *
import subprocess
work=Path(sys.argv[1]);audit=work/'historyOnly'
audit.mkdir()
full=Path('eval.in').read_text().splitlines()
def omit_reference(line):
    cells=line.split()
    return ' '.join(cells[:2]+['000000']*max(0,len(cells)-2))
(audit/'eval.in').write_text(''.join(omit_reference(row)+'\n' for row in full))
(audit/'eval-overlay.in').write_text(''.join(str(r)+' 000000 000000 000000 000000\n' for r in range(2,346)))
out={}
for phase in range(1,11):
    name='R'+str(phase)
    selected=Path('selected-'+name+'.dat')
    (audit/selected.name).write_bytes(selected.read_bytes())
    subprocess.run([work/('phase'+str(phase)),str(phase),'0','test'],cwd=audit,check=True)
    fn='issued-'+name+'.dat'
    assert sha(fn)==sha(audit/fn)
    out[name]=sha(fn)
Path('without-existing-numbers.json').write_text(json.dumps(out,indent=2))
print('Independent path check passed: 10 x 344 x 4 with every external issue removed')
