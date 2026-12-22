from metrics import *
# Descriptive only. Recent data, including the leaders, have already been seen.
def other(first,panels):
    assert getcodes('secondary')+getcodes('remaining')==plan['other']
    n=len(getcodes('remaining'))
    win,bonus=truth(first)
    arr=[]
    with open('posthoc'+str(first)+'.log','x') as f:
        subprocess.run(['./screen','secondary',str(first),str(first+149),str(panels[0]),str(panels[-1])],stdout=f,check=True)
        job=subprocess.Popen(['./stream','remaining',str(first),str(panels[0]),str(panels[-1])],stdout=subprocess.PIPE,stderr=f)
        for p in panels:
            g=np.frombuffer(job.stdout.read(n*150*80),'<u8').reshape(150,n,10)
            arr.append(score(g,first)[:,:,:5])
        assert not job.stdout.read() and job.wait()==0
    return np.concatenate([load_scores('secondary',panels)[:,:,:,:5],np.stack(arr)],axis=2)
def run():
    assert Path('old.done').is_file()
    assert digest('comparison-plan.json')==read(out/'verification.json')['plan']
    old=[]
    for k in range(3):
        p=list(range(3301+k*20,3317+k*20))
        a=pair('older'+str(k),'past'+str(k),p)[:,:,:,:5]
        old.append(np.concatenate([a,other(505+k*150,p)],axis=2))
    old=np.concatenate(old,axis=1)
    extra=np.concatenate([pair('reserve','extra',more)[:,:,:,:5],other(1106,more)],axis=2)
    assert old.shape==(16,450,728,5) and extra.shape==(10,150,728,5)
    _,hist=totals()
    fields=['번호','구분','방식']
    rows=[[k,classes(k),names[k]] for k in keys]
    for label,data in [('505~654',old[:,:150]),('655~804',old[:,150:300]),('805~954',old[:,300:]),('505~954',old),('1106~1255 기본',hist),('1106~1255 추가',extra)]:
        grades=data.sum((0,1));hit=data.any(3).mean((0,1))
        fields.extend([label+' '+x for x in ['당첨률','5등','4등','3등','2등','1등']])
        for i in range(len(rows)):rows[i].extend([hit[i],*grades[i]])
    table(out/'사후비교.csv',fields,rows)
    for no in [0,1,101,2162,1311,2282]:
        row=rows[keys.index(no)]
        print(no,*[round(100*x,3) for x in row[3::6]])
    for row in list(csv.reader(open(out/'이전450회.csv',encoding='utf-8-sig')))[1:]:
        if row[4]=='7200':
            at=rows[keys.index(int(row[0]))]
            assert abs(float(row[5])-at[21])<1e-11 and list(map(int,row[6:]))==at[22:27]
    files={}
    for tag,g in [('older',old),('extra',extra)]:
        dest=out/(tag+'-others.counts')
        with dest.open('xb') as f:g[:,:,38:].tofile(f)
        files[str(dest)]=digest(dest)
    save(out/'사후비교.json',dict(finished=now(),file=digest(out/'사후비교.csv'),other=files,anchors=digest('oldbase.sha256'),reference=digest('comparison-plan.json')))
if __name__=='__main__':run()
