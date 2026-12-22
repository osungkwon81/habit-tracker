from report import *
def finish():
 p=plan()
 assert p['base']==base and p['designs']==read('확정재개.json')['arms']
 assert len(read('확인.json')['advanced'])==5
 assert read('sel/O0.compare')['sig'][p['fixed']['pure']]==read('sel/Z0.compare')['sig'][p['fixed']['pure']]
 assert all(row[16]==row[19]==0 for row in read(out/'선발집계.json')['raw'][:len(main)])
 for file in ['전수검산0','전수검산1','잔여검산0']:
    check=read(out/(file+'.json'))
    assert check['source']==sha(orig/'audit.cpp') and check['program']==sha(orig/'audit')
    assert check['count']==len(check['proof'])*150*len(check['keys'])
    assert check['keys']==list(dict.fromkeys(p['goals'][k] for k in ('main','maxgain','pure')))
 assert [z['seed'] for z in read(out/'전수검산1.json')['proof']]==list(groups[1])
 summary()
 refs={}
 for folder in [Path('.'),out,Path('sel'),Path('state')]:
    for f0 in sorted(folder.iterdir()):
        if not f0.is_file():continue
        if f0.suffix in ['.py','.cpp','.md','.json','.csv','.txt','.diag','.max','.compare','.reach'] or not f0.suffix:
            refs[str(f0)]=sha(f0)
 for t in p['tags']+['0']:
    for f0 in ('plan.json','part0.json','part1.json'):
        name=Path('runs')/t/f0;refs[str(name)]=sha(name)
 for k in ['hz_pick.py','hz_score.py','hz_audit.py','종합결과.md','결과/요약.json','결과/추가요약.json']:
    refs[str(hzdir/k)]=sha(hzdir/k)
 assert read(hzdir/'종료기록.json')['archive']==sha(hzdir/'검증기록.json')
 save('검증기록.json',dict(time=time.time(),files=refs,baseline=base,case=p['goals'],prior=sha(hzdir/'검증기록.json'),planned=end))
 stamp=time.time()
 if stamp<end:time.sleep(end-stamp)
 now=time.time()
 save('종료기록.json',dict(start=start,stop=now,duration=now-start,plannedStop=end,archive=sha('검증기록.json'),report=sha('종합결과.md'),retained=base,goals=p['goals'],selected=p['when'],simulationOnly=True))
 print(now-start,len(refs),p['goals'],flush=True)
if __name__=='__main__':
 for name in ['전수검산0','전수검산1','잔여검산0']:waitfor(out/(name+'.json'),-150)
 finish()
