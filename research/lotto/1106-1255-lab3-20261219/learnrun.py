from grade import *
import signals
def run(tag,codes,first,seeds):
    (out/tag).mkdir()
    writecodes(tag,codes)
    with open(tag+'.log','x') as f:subprocess.run(['./learn',tag,str(first),str(seeds[0]),str(seeds[-1])],check=True,stdout=f)
    return np.stack([deck(tag,p,first) for p in seeds])
if __name__=='__main__':
    codes=list(range(2000,2288))
    x=run('fit',codes,955,train)
    z=np.concatenate([load_scores('train',train)[:,:,:2],x],2)
    codes=[0,1]+codes
    order,v,avg,worst,upper=evaluate_design(codes,z)
    keep=[]
    for family in range(6):
        for group in range(2):
            k=next(codes[i] for i in order if i>=2 and (i-2)//48==family and int((i-2)%6>=2)==group)
            keep.append(k)
    assert len(set(keep))==12
    names={i:signals.desc(i) if i>=2000 else code_name(i) for i in codes}
    write_design('학습탐색.csv',codes,z,names,keep)
    for i in keep:print(i,names[i],round(avg[codes.index(i)]*100,2),flush=True)
    save(out/'학습선정.json',dict(created=now(),n=len(codes)-2,selected=keep,policy='학습 계열별로 교차 구조 한 개와 나머지 한 개, 첫 탐색과 같은 우선순위',inputs={str(p):digest(p) for p in [Path('grade.py'),Path('signals.py'),Path('learn.cpp'),Path('learnrun.py'),Path('signals.bin'),out/'학습탐색.csv',*sorted((out/'fit').glob('*.scores'))]},names={i:names[i] for i in keep}))
    run('prediction',keep,1106,test)
    run('extra',keep,1106,more)
    for i in range(3):run('past'+str(i),keep,505+i*150,list(range(3301+20*i,3317+20*i)))
    print(now(),'finished',flush=True)
