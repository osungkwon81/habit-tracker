from statistics_report import *
def tips(k):
    values={
        '기존':'10번 원본 12,000장에서 95998번 압축으로 선정합니다.',
        'G-fit':'10장의 당첨 범위가 가장 넓었던 배치를 보존하고, 고정 20장과 덜 겹치게 번호를 바꿉니다.',
        'D-V':'고정 20장 중 한 장과 세 번호 이상이 같은 조합을 제외하고 한 장씩 교환합니다.',
        'MS':'D-V로 출발해 실험실 1 자체 확률을 지키면서 혼합 원본에서 한 장씩 최대 6회 교환합니다.',
        'MG':'G-fit에서 출발해 일정 수준까지 자체 확률을 양보하며 한 장씩 최대 6회 교환합니다.',
        'E-Max':'혼합 원본의 완성된 10장 묶음들에서 합산 확률이 가장 큰 묶음을 고릅니다.',
        'E-Sum':'혼합 원본에서 자체 확률과 합산 확률의 합이 가장 큰 묶음을 고릅니다.',
        'R-Free':'번호쌍을 재배치한 7개 묶음과 G-fit, D-V 중 합산 확률이 가장 큰 묶음을 고릅니다.',
        'R-D':'R-Free와 같은 후보에서 당회 D-V의 자체 확률 이상인 묶음으로 제한해 합산 확률을 최대화합니다.',
        'R-Step':'번호쌍을 재배치한 7개 묶음 중 직전 자체 확률 이상인 후보에서 합산 확률을 최대화합니다.',
        'A-Max':'번호 교환 후보 11개와 G-fit, D-V 중 합산 확률이 가장 큰 묶음을 고릅니다.'
    }
    if k in values:return values[k]
    if '-' in k:
        floor={'Up':'직전 자체 확률','D':'직전 자체 확률과 당회 D-V 자체 확률','G':'직전 자체 확률과 당회 G-fit 자체 확률'}[k.split('-')[1]]
        return ('혼합 원본' if k[0]=='E' else '번호 교환 원본')+'에서 '+floor+' 이상을 요구하고 합산 확률을 최대화합니다.'
    c=k[0];n=int(k[1:])
    if c=='M':return f'혼합 원본에서 자체 중복 비용을 외부 중복 비용의 {n}배로 두고 한 장씩 교환합니다.'
    core={'C':'이전 배치를 다시 사용하고 새로운 배치와 비교합니다.','V':'이전 배치와 새 배치를 비교하고 원본 안에서 한 장씩 더 교환합니다.','A':'번호 전체를 치환하고 두 게임에서 한 번호씩 맞교환합니다.','R':f'A{n}의 자체 확률을 유지하면서 고정 20장과 겹치는 번호쌍을 줄입니다. A{n}보다 합산 확률이 낮아지면 원래 묶음을 유지합니다.'}
    return f'10게임 안에서 한 번호를 공유하는 게임 쌍을 {n}개로 맞춥니다. '+core[c]
def html_panel(prefix):
    a=json.loads((root/f'{prefix}요약.json').read_text())
    d=a['data']
    for v in d.values():v.pop('evidence');v.pop('compare')
    s={k:{} for k in allnames}
    with (root/f'{prefix}단독당첨회차.csv').open(encoding='utf-8-sig') as f:
        for row in list(csv.reader(f))[1:]:
            s[row[1]][row[0]]=list(map(int,row[-1].split()))
    series={k:[[],[]] for k in allnames}
    with (root/f'{prefix}회차별.csv').open(encoding='utf-8-sig') as f:
        for row in list(csv.reader(f))[1:]:
            series[row[0]][0].append(float(row[3]))
            series[row[0]][1].append(float(row[4]))
    for k in d:
        assert len(series[k][1])==150
        for t,lab in enumerate(['자체','합산']):
            trace=d[k]['trace'][lab]
            assert abs(trace['start']-series[k][t][0])<1e-6 and abs(trace['end']-series[k][t][-1])<1e-6
        for tag,l,r in windows:
            a1=d[k]['periods'][tag]
            assert sum(l+1105<=i<r+1105 for li in s[k].values() for i in li)==a1['b']
            assert abs(np.mean(series[k][0][l:r])-a1['own'])<1e-6
    return dict(seq=a['seq'],data=d,solo=s,series=series)
if __name__=='__main__':
    data=dict(names=allnames,tips={k:tips(k) for k in allnames},pick='R32',panels=[html_panel(''),html_panel('추가')],memory=json.loads((root/'누적효과.json').read_text()))
    text=Path('comparison.html').read_text().replace('__DATA__',json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False))
    with (root/'실험실1-확률비교.html').open('x') as f:f.write(text)
