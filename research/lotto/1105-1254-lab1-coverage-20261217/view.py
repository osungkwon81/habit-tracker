from panels import *
def page(root,initial):
    src=read(root/'summary.json')
    labels=src['profiles'];detail=src['details']
    metrics=['pct','combined','solo','inc','hit','eq','ownarea','area','grade','conditional','total','pp']
    data={}
    with (root/'전체비교.csv').open(encoding='utf-8-sig') as f:
        csvrows={(z[0],z[1]):z for z in list(csv.reader(f))[1:]}
    for k in labels:
        d={}
        for lab in detail:
            line=detail[lab]['rows'][k];row=csvrows[k,lab]
            d[lab]={key:line[key] for key in metrics}
            d[lab]['l'],d[lab]['h']=row[31:33]
        data[k]=[d,{name:labels[k][name] for name in ['qualified','grows','relgrows','area','combined','realSolo','improveBoth','fairNeverLower','top8','wins','ties','loss']}]
    sizes={k:[v['n'],v['miss']] for k,v in detail.items()}
    html=(Path('비교화면.html').read_text().replace('SEEDS_HERE',str(src['p'])).replace('DEFAULT_HERE',json.dumps(initial,ensure_ascii=False))
        .replace('DATA_HERE',json.dumps(data,ensure_ascii=False,separators=(',',':'))).replace('SIZES_HERE',json.dumps(sizes,ensure_ascii=False)))
    with (root/'실험실1-비교.html').open('x') as f:f.write(html)
