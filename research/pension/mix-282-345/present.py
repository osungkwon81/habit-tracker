from pathlib import Path
import json,csv,hashlib
from scoring import vals,individual,strict,BASE,GRADES,utc
from readable import explain
def build():
    d=json.loads(Path('results.json').read_text())
    chosen=d['roles'];allrows=d['details'];info=d['allThree']
    for record in allrows.values():record['method']=explain(record['formula'])
    base=allrows[str(BASE)]['test'];leader=allrows[str(chosen['primary'])]['test']
    v=vals(leader);a=vals(base);better=strict(a,v);wins=info['strict4']
    if better:headline='앞 구간에서 고른 대표가 다섯 항목을 모두 높였습니다.'
    elif wins:headline='후반에 조건을 충족한 조합이 있었지만 사전 대표는 통과하지 못했습니다.'
    else:headline='세 후보를 섞어도 후반 다섯 항목을 모두 높인 조합은 없었습니다.'
    mainRows=[]
    for key,caption in [('primary','사전 대표'),('auxiliary','시간순 보조'),('extension','추가 20분 대표'),('best','후반 탐색'),('alsoTrain','앞 구간 충족'),('more','1등 증가'),('closest','기존 1등 유지')]:
        i=chosen[key]
        if i and i not in [k for k,_ in mainRows]:mainRows.append((i,caption))
    picked=[(BASE,'기준'),*mainRows,(BASE+1,'단독'),(BASE+2,'단독'),(BASE+3,'단독')]
    d['leadRows']=picked
    d['summary']=headline
    size=d['training']
    def asrow(i,caption):
        record=allrows[str(i)]
        return '<tr><th>'+record['name']+'<small>'+caption+'</small></th>'+''.join('<td>'+str(n)+'</td>' for n in vals(record['test']))+'</tr>'
    noscript='<h2>후반 63회 · 첫 4세트</h2><div class="scroll"><table><thead><tr><th>방식</th>'+''.join('<th>'+str(g)+'등'+(' 이상' if g!=1 else '')+'</th>' for g in GRADES)+'</tr></thead><tbody>'+''.join(asrow(*row) for row in picked)+'</tbody></table></div>'
    html=Path('report.in').read_text()
    for token,item in dict(DATA=json.dumps(d,separators=(',',':'),ensure_ascii=False),SCRIPT=Path('view.js').read_text(),HEADING=headline,NOSCRIPT=noscript,
                PRIMARY=chosen['primary'],A6=a[1],M6=v[1],A1=a[5],M1=v[5],BOTH=v[0],PASSED=f'{wins:,}',TRIO=f'{info["unique"]:,}').items():
        tag='@@'+token+'@@';assert tag in html
        html=html.replace(tag,str(item))
    assert '@@' not in html
    with open('results.html','x') as f:f.write(html)
    with open('summary.csv','x',encoding='utf-8-sig',newline='') as o:
        w=csv.writer(o)
        w.writerow(['방식','역할','방법','기간','세트 수','집계 방식','7등','6등','5등','4등','3등','1등','상승','하락','기존 1등 유지','1등 추가','기존 1등 이탈'])
        for id in d['order']:
            c=allrows[str(id)]
            lab=next((s for i,s in picked if id==i),'계열 대표')
            for part,period in [('later','283~345회'),('earlier','2~282회')]:
                data=c['test' if part=='later' else 'train']
                for col,n in [('f',4),('p',2)]:
                    met=vals(data,col)
                    for grade,counts in [('누적 이상',met),('개별 최고 등수',individual(met))]:
                        w.writerow([c['name'],lab,d['sources'][str(data['family'])],period,n,grade,*counts,
                            *[data[k+str(n)] for k in ['up','down','keep','add','lose']]])
    files=sorted(p for p in Path('.').iterdir() if p.is_file() and not p.name.startswith('.'))
    with open('manifest.sha256','x') as f:
        for file in files:
            f.write(hashlib.sha256(file.read_bytes()).hexdigest()+'  '+str(file)+'\n')
    print('Report',len(html),'characters',len(files),'files',utc())
    for case in mainRows:
        item=allrows[str(case[0])]
        print(case,item['formula'],vals(item['train']),[n+283 for n,row in enumerate(item['trace']) if row[5]>allrows[str(BASE)]['trace'][n][5]])
if __name__=='__main__':build()
