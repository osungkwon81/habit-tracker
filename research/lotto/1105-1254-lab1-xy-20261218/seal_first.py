from extra_plan import *
p=getplan()
for f,h in read('등록.json')['hashes'].items():assert sha(f)==h
for i in (0,1):
    src,v=cards(models,i)
    assert np.array_equal(initial(i),v)
    for label in ['YBCDEGH','FIJ','KLMN']:
        x=read(Path('proof')/label/(str(i)+'.json'))
        assert len(x['tasks'])==len(groups[i])
    q=summary(i);assert q['plan']==sha(out/'후보확정.json')
    for item in read(out/'직접검산.json')[['main','extra'][i]]['rows']:assert item['sha']==sha('proof/direct/'+str(item['seed'])+'.csv')
    fn=read(out/(['','추가'][i]+'교체기록.json'));assert sha(fn['path'])==fn['sha']
files={}
for tag in ['ref',*p['tags']]:
    for f in (Path('runs')/tag).iterdir():files[str(f)]=sha(f)
for directory in ['proof','state','policies','결과']:
    for f in Path(directory).rglob('*'):
        if f.is_file() and f.suffix!='.ext':files[str(f)]=sha(f)
for name in ['등록.json','실험계획.md','시간조건.md','record.py','before.cpp','jobs.py','study.hpp','tally.cpp','pattern.cpp','fill.hpp','control.cpp','moves.hpp','moves.cpp','evolve.hpp','anneal.cpp','families.hpp','combine.cpp','compact.cpp','config.py','test_rules.py','choose.cpp','freeze.py','results.py','review.py','verify_input.py','verify.cpp','recheck.cpp','limits.py','grid_score.py','stress.py','distribution.cpp','gain_loss.py','fullcheck.py','first_report.py','seal_first.py']:
    files[name]=sha(name)
save('1차검증기록.json',dict(time=time.time(),start=1797596616,windowEnd=1797598416,previous=sha(pool/'검증기록.json'),reference=base,methods=p['chosen'],proof=files))
print(len(files),time.time(),flush=True)
