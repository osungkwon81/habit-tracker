from explore_pool import *
tags='UFAKGCHLPVER'
def wait_for_tags():
    while True:
        pending=[t for t in tags if not Path(f'runs/{t}/extra.json').exists()]
        if not pending:break
        if time.time()>1797595690:
            raise TimeoutError(pending)
        time.sleep(6)
    proof={}
    with open('runs/recipe.tsv','x') as f:
        for t in tags:
            path=Path('runs')/t
            plan=read(path/'plan.json')
            for p,h in plan['source'].items():assert sha(p)==h,p
            for z in ['main','extra']:
                v=grids(t,z);assert (v['count']==12000).all()
            print(t,plan['width'],file=f)
            proof[t]=sha(path/'plan.json')
    save('runs/recipe.json',dict(sources=proof,time=time.time(),formula=sha('runs/recipe.tsv'),dep=sha('near_pool.cpp')))
    run('X','mix',13,46,3)
if __name__=='__main__':wait_for_tags()
