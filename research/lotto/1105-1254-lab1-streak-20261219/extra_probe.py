import stress_report as report
import stress
from observed import *
def probe():
    tag='r3';seq=seeds[71:];salt='81F62A92E3C70B0B'
    info=read('고정메뉴.json')
    keys=['기존',z,info['goals']['main'],info['goals']['main_then']]
    save('추가시드점검계획.json',dict(time=time.time(),tag=tag,salt=salt,keys=keys,seeds=seq,periods=['최근50','최근150'],fixed=sha(out/'선정확정.json'),src={k:sha(k) for k in ['stress.py','stress_report.py','extra_probe.py','salts','atoms']},goal='추가 10시드에서 S_A4800의 상대 우위가 12,000개 원본을 다시 만든 뒤 유지되는지 살펴본다. 같은 회차에 대한 보조 진단이며 후보나 주 평가를 바꾸지 않는다.'))
    stress.alts[tag]=salt
    report.jobs[:]=seq
    for stage in stress.families:folder(tag+stage).mkdir()
    with ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(stress.task,[(tag,j) for j in seq]))
    details,c=report.loadgroup(tag,info)
    initial=read(out/'추가실측.json')['details']
    lines=[]
    for label in ['최근50','최근150']:
        for key in keys:
            if key in keys[:2]:assert details[key][label]['grade'].tolist()==initial[key][label]['grade']
            for kind,entry in [('기본',initial),('변경',details)]:
                x=entry[key][label]
                lines.append([label,key,kind,x['pairs'],x['high'],x['better'],x['own'],x['joint'],*x['grade']])
    table('추가시드점검','기간 방식 원본 연속쌍 4등이상 등수상승 자체적중률 합산적중률 5등 4등 3등 2등 1등',lines)
    save(out/'추가시드점검.json',dict(when=time.time(),source=sha('추가시드점검계획.json'),rows=lines,proof={str(j):sha(folder(tag+'united')/f'{j}.json') for j in seq}))
    print('done',time.time(),flush=True)
if __name__=='__main__':probe()
