from nextxy import *
def tdgrid(tag):
    a0=read(t/f'runs/{tag}/plan.json')
    build_grid(t,tag,a0['exe'],a0['num'],96,False,x)
def makeseven():
    td=np.fromfile(tmp(t)/'state/2101.td',typ).reshape(151,4)
    ext=np.fromfile(tmp(x)/'state/2101.ext',typ).reshape(151,8)[:,4:5]
    base=np.concatenate([td,ext],1)
    labels=[q[0] for q in defs(t,'rules.py','from produce import *','def register():').rulebook()]
    picks=[onechoice(t,'pair','selection/book.txt',labels,[code[2:]],np.concatenate([base,normal(t,code[0],96)],1),'t'+code[0]) for code in ['G-001-90-4','H-001-60-4']]
    items=np.concatenate([base,*picks],1)
    items.tofile(loc(hz,'state/2101.bin'));confirm(hz,'state/2101.bin')
    return items
if __name__=='__main__':
    apps=list(dict.fromkeys([read(t/f'runs/{tag}/plan.json')['exe'] for tag in 'VWZABCDEGH']+['pair','ledger']))
    batch([(t,m) for m in apps])
    for group in ('VWZ','A','BCD','EG','H'):
        with ThreadPoolExecutor(3) as pool:list(pool.map(tdgrid,group))
    makeseven()
