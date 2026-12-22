from panels import *
def loadpanels(seq):
    parts=[load(i) for i in seq]
    return np.stack([v[0] for v in parts]),np.stack([v[1] for v in parts])
def marks(grade):
    hits=grade.any(-1)
    active=hits[:,:,:2].any(-1)
    solo=hits&~active[...,None]
    joint=hits|active[...,None]
    assert np.array_equal(joint.sum(axis=0),solo.sum(axis=0)+active.sum(axis=0)[:,None])
    return hits,active,solo,joint
def lock():
    seq=list(range(2001,2017))
    while not all(Path(f'aggregate/{p}.json').exists() for p in seq):time.sleep(3)
    grades,_=loadpanels(seq)
    hits,active,solo,joint=marks(grades)
    a=hits.sum((0,1));s=solo.sum((0,1));u=joint.sum((0,1))
    bands=solo.reshape(len(seq),3,50,len(names)).sum((0,2))
    tight=(bands-bands[:,2,None]).min(0)
    key=lambda i:(s[i],a[i],-i)
    best=max(range(3,len(names)),key=key)
    robust=max(range(3,len(names)),key=lambda i:(tight[i],*key(i)))
    selected=list(dict.fromkeys([best,robust,names.index('G-grow'),names.index('K-best'),names.index('U-R')]))
    csvout('설계구간.csv',[['방식','전체 묶음','자체 적중','단독 적중','합산 적중','전반 단독','중반 단독','후반 단독','구간별 최소 단독 증가']]+[
        [name,150*len(seq),a[i],s[i],u[i],*bands[:,i],tight[i]] for i,name in enumerate(names)])
    save('locked.json',dict(at=time.time(),design=seq,top=names[best],stable=names[robust],picks=selected,labels=[names[i] for i in selected],designHash=sha('설계구간.csv'),preregistered=sha('methods.md'),script=sha('preselect.py')))
    print('design',names[best],names[robust],names[2],s[best],s[robust],s[2])
if __name__=='__main__':lock()
