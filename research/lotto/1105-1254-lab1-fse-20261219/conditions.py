from review import *
def detail(h):
    out=[]
    v=h[:,1:];u=h[:,:-1]
    for pre in [u==0,u==1,u>1,u>0]:
        n=int(pre.sum())
        hit=int((pre&(v>0)).sum())
        high=int((pre&(v>1)).sum())
        up=int((pre&(v>u)&(u>0)).sum())
        out.append([n,hit,high,up,100*hit/n if n else None,100*high/n if n else None])
    return out
def analyze(j):
    d,r=chosen(j)
    vals=[]
    for pos,k in enumerate((0,j)):
        panel0=panel(k)
        g,h=repeat(j,panel0)
        assert eng.fingerprint(g)==r['digest'][pos]
        tests=[panel0.r[:,:,t] for t in range(4)]+[h]
        for v,name in zip(tests,refs+[r['id']]):
            stats=detail(v)
            assert stats[3][1]==eng.cells(v)[:,:,0].sum()
            vals.extend([[k,name,tag,*s] for tag,s in zip(['미당첨','5등','4등 이상','당첨 전체'],stats)])
            print(k,name,[round(x[4],2) for x in [stats[0],stats[-1]]],stats[0][2],stats[-1][2])
    write(ws.path(j)/'상태별.csv','원본 방식 직전상태 해당건수 당첨 4등이상 상승 당첨률 상위비율',vals)
if __name__=='__main__':analyze(int(sys.argv[1]))
