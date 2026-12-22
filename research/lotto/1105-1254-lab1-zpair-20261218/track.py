from resume import changes,main
import zdiag
from zpick import *
zdiag.arms.update(changes)
labels=main+list(changes)
while True:
 pending=[(t,i) for t in labels for i in [0,1] if path(t,i).with_suffix('.json').exists() and not Path(f'sel/{t}{i}.diag').exists()]
 if pending:
    for t,i in pending:zdiag.check(t,i)
 elif all(Path(f'sel/{t}1.diag').exists() for t in labels):break
 elif time.time()>end-95:raise TimeoutError('diagnostic')
 else:time.sleep(2)
