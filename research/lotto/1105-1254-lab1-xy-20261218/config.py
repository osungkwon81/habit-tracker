from jobs import *
from itertools import product
store=Path('policies')
names='YBCDEFGHIJKLMN'
def configurations():
    v=[]
    weights=[(1,0),(0,1),(1,1),(5,6),(5,7),(2,3),(3,5),(4,7),(1,2),(1,3),(1,5),(1,8),(2,1),(4,1),(7,13),(6,11)]
    w=[(x,y,0) for x,y in weights]+[(x,y,1) for x,y in [(1,1),(2,1),(1,2),(3,2),(2,3)]]
    for (m,mask),u,(k,(a,b,j)) in product(enumerate('PSKT'),range(10),enumerate(w,1)):
        v.append((f'{mask}{u}{k:02d}',m,u,a,b,j))
    return v
def register():
    store.mkdir();rows=configurations()
    with (store/'cfg.txt').open('x') as f:
        for row in rows:print(*row[1:],file=f)
    table('선발규칙',[['코드','하한','시간조건','자체가중치','합산가중치','최솟값기준']]+rows)
    track=['choose','choose.cpp','config.py','시간조건.md','등록.json',store/'cfg.txt',out/'선발규칙.csv']
    save(store/'plan.json',dict(time=time.time(),labels=names,count=len(rows),proof={str(f):sha(f) for f in track}))
if __name__=='__main__':register()
