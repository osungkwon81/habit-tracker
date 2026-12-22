from observed import *
def main():
    meta=read('고정메뉴.json');ids=meta['keys'];focus=[meta['goals'][k] for k in ('main','main_then')]
    save('구간민감도계획.json',dict(time=time.time(),ref=sha(out/'선정확정.json'),src=sha('influence.py'),keys=focus,goals=['기존',z],description='뒤 50회 중 연달은 10회를 한 번씩 제외한다. 제외한 회차의 양옆을 잇지 않는다. 기간을 골라 성과를 높이지 않고 변경 시 부호 안정성만 확인한다.'))
    seq=actual()['h'][:71,100:]
    wins=seq>0
    double=wins[:,1:]&wins[:,:-1];up=(seq[:,1:]>seq[:,:-1])&wins[:,:-1]
    held=seq>=2
    rows=[];summary=[]
    for name in focus:
        p=ids.index(name)
        for ref in ['기존',z]:
            q=ids.index(ref)
            def score(mask):
                adj=mask[:-1]&mask[1:]
                def count(k):
                    return np.array([double[:,adj,k].sum(),held[:,mask,k].sum(),up[:,adj,k].sum()])
                return count(p)-count(q)
            diffs=[]
            base=score(np.ones(50,bool))
            for a in range(41):
                keep=np.ones(50,bool);keep[a:a+10]=False
                x=score(keep)
                rows.append([name,ref,1205+a,1214+a,*x])
                diffs.append(x)
            diffs=np.array(diffs)
            for label,col in zip(['연속쌍','4등이상','등수상승'],range(3)):
                t=diffs[:,col]
                summary.append([name,ref,label,base[col],(t>0).sum(),(t==0).sum(),(t<0).sum(),t.min(),t.max()])
            summary.append([name,ref,'모두앞섬',None,(diffs.min(1)>0).sum(),None,None,None,None])
    table('구간점검','방식 비교대상 제외시작 제외끝 연속쌍차 4등이상차 등수상승차',rows)
    table('구간점검요약','방식 비교대상 지표 50회전체차 앞섬 같음 뒤처짐 최소차 최대차',summary)
    save(out/'구간점검.json',dict(time=time.time(),summary=summary))
if __name__=='__main__':main()
