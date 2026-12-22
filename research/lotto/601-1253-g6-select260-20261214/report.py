from score import *
def read_summary(tags):
    z=read_items(tags,['rounds','grades','counts','win','kept','size','match','fair'])
    app=[];auto=[];fair=[];raw=[];ref=[]
    for tag in tags:
        src=reference(tag)
        app.append(src['grades'][:,0,:])
        auto.append(src['grades'][:,3,:])
        fair.append(src['fair'][:,[0,3]])
        raw.append(src['raw'])
        ref.append(src['rounds'])
    z['app']=np.concatenate(app);z['random']=np.concatenate(auto)
    z['oldFair']=np.concatenate(fair)
    z['appRaw']=np.concatenate(raw)
    assert np.array_equal(z['rounds'],np.concatenate(ref))
    z['p']=np.array([p for t,p in pairs(tags) for _ in range(EXT[t][2]-EXT[t][1]+1)])
    z['hit']=(z['grades']>0).any(-1)
    return z
def report_data(z):
    hits=z['hit'].sum(0)
    trials=len(z['rounds'])
    stages=z['counts'].sum(0).astype('i8')
    final=num(z['grades']).sum(0).astype('i8')
    return hits,trials,stages,final
def choose(z):
    chosen=lock()
    hits,n,u,v=report_data(z)
    def ranked(keys):return sorted(keys,key=lambda j:(-int(hits[j]),-int(u[j,4]),-int(v[j,2:].sum()),j))
    eligible=ranked(range(2,410))
    got=[j for j in eligible if u[j,4]>0]
    over=[j for j in got if hits[j]>max(hits[0],(z['app']>0).any(-1).sum())]
    picks=list(dict.fromkeys([0,1,*chosen,*got[:1],eligible[0],*over]))
    plan=dict(locked=chosen,post=eligible[0],survivors=got,dual=over,check=picks,when=now(),labels=[names[j] for j in picks],
              files={k:digest(HERE/k) for k in ['report.py','freeze.json','새시드.md',*[f'score-{t}-{p}.npz' for t,p in pairs(PRIMARY)]]})
    put('primary-lock.json',plan)
    print('primary pre',plan['labels'],'jackpots',len(got),'both',len(over),'best',names[eligible[0]],now(),flush=True)
    return plan
def anchor():
    a=json.loads((HERE/'primary-lock.json').read_text())
    for k,h in a['files'].items():assert digest(HERE/k)==h
    return a
def detail(z,section,plan,include_all=True):
    hits,n,u,v=report_data(z)
    lines=[];rare=[]
    head=['구간','ID','유형','점수','260개 선정','묶음수','당첨묶음','당첨률%','5등','4등','3등','2등','1등','게임당 적중%','260개 5등','260개 4등','260개 3등','260개 2등','260개 1등','260개 적중 평균','260개 적중묶음','원본 적중평균','원본 1등','이론상 최종적중%','T3와 공통 개수','번호 수','한 게임당 일치 수','사전 선발','선정 단계']
    for t,control in enumerate(['app','random']):
        g=z[control]
        row=[section,'현행 균형형' if t==0 else '앱 균등 자동','비교','','',n,int((g>0).any(-1).sum()),(g>0).any(-1).mean()*100,*num(g).sum(0).tolist(),(g>0).mean()*100,
            *['']*7,z['appRaw'].mean() if t==0 else '','',z['oldFair'][:,t].mean()*100/D,*['']*5]
        assert len(row)==len(head)
        lines.append(row)
    for j in (range(M) if include_all else plan['check']):
        row=[section,*CAT[j],n,int(hits[j]),hits[j]*100/n,*v[j].tolist(),v[j].sum()*10/n,*u[j].tolist(),u[j].sum()/n,
            int((z['counts'][:,j].sum(1)>0).sum()),z['win'].sum()/n,z['win'][:,4].sum(),z['fair'][:,j].mean()*100/D,z['kept'][:,j].mean(),
            z['size'][:,j].mean(),z['match'][:,j].mean()/10,int(j in plan['locked']),'진단' if j>=410 else '사후 적중 1위' if j==plan['post'] else '후보 1등 생존' if j in plan['survivors'] else '']
        assert len(row)==len(head);lines.append(row)
    for i in np.flatnonzero(z['win'][:,4]>0):
        left=np.flatnonzero(z['counts'][i,:,4])
        assert (left>=410).sum()>=2
        actual=[names[j] for j in left if j<410]
        rare.append([section,z['p'][i],z['rounds'][i],len(actual),' '.join(actual),' '.join(names[j] for j in left if j>=410),
                     ' '.join(names[j] for j in left if (z['grades'][i,j]==1).any())])
    print(section,'app,auto,T3',[(r[1],r[6]) for r in lines[:3]],'firsts',int(z['win'][:,4].sum()),'passed',int((u[2:410,4]>0).sum()),'final1',int(v[2:410,4].sum()),flush=True)
    for j in plan['check']:print(names[j],hits[j],round(hits[j]*100/n,3),v[j].tolist(),'pool',u[j,4],flush=True)
    return head,lines,rare
def key_ids(plan):return list(dict.fromkeys([0,1,*plan['locked'],plan['post'],*plan['survivors'][:1],*plan['dual']]))
def wait_files(tags):
    start=time.monotonic()
    for t,p in pairs(tags):
        path=HERE/f'score-{t}-{p}.npz'
        while not path.exists() or not zipfile.is_zipfile(path):
            if time.monotonic()-start>1550:raise TimeoutError(str(path))
            time.sleep(3)
if __name__=='__main__':
    for flag,tags,label in [('main',PRIMARY,'기본 24시드'),('second',EXTRA,'추가 8시드'),('early',['early'],'이전 321~600')]:
        wait_files(tags);z=read_summary(tags)
        plan=choose(z) if flag=='main' else anchor()
        h,lines,events=detail(z,label,plan)
        rows(flag+'-전체',[h,*lines])
        rows(flag+'-원본1등',[['구간','시드','회차','진단 외 건수','남긴 설정','진단','최종까지 남은 설정'],*events])
        del z
