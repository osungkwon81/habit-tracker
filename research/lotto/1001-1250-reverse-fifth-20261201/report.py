"""Human-readable Korean results for the reverse fifth-prize pool comparison."""


def write_report(out, result, parents, recipes):
    def values(seq):
        return "/".join(str(v) for v in seq)

    def average(values_):
        return values(f"{v:.1f}" for v in values_)

    def name(p,r):
        return f"{parents[p]} × {recipes[r]}"

    base,cells=result["baseline"],result["cells"]
    with (out/"결과.txt").open("x",encoding="utf-8") as report:
        def line(s=""):
            print(s,file=report)

        line("원본 12,000게임에서 1등을 보존하면서 5등을 늘리는 실험")
        line("1001~1250회에 매번 직전 추첨까지의 자료로 생성했습니다. 기준 시드 / 추가 시드 A / 추가 시드 B 순서로 표시합니다.")
        line("서로 다른 추첨은 250회입니다. 원본 10종에 변형 10종을 각각 적용했고, 각 시드에서 변형 전후의 게임 수는 12,000개입니다.")
        line("5등은 본번호 3개가 일치한 게임입니다. 400~500개는 양 끝을 포함합니다. ‘동시’는 같은 회차·시드의 같은 원본에 1등과 5등 400~500개가 모두 들어간 경우입니다.")
        line("원본의 일부를 추첨 전에 선정해 40% 또는 75%를 유지하고 나머지를 새 조합으로 채웠습니다. 실제 1등 보존 여부는 추첨 결과로 사후 채점했습니다.")
        line("과거에 1등이 나온 생성법을 골라 이미 살펴본 구간을 다시 분석했습니다. 같은 1등 기회가 여러 변형에 반영될 수 있습니다.")
        line()
        line("기준별 최고 성적 · 동점 포함")
        titles=(("absoluteBand","5등 400~500개 달성이 가장 많았던 방식"),
                ("gainBand","변형 전보다 5등 400~500개 달성이 가장 많이 늘어난 방식"),
                ("retainedAllBand","관측된 원본 1등을 모두 보존한 방식 중 목표 구간 최다, 동률이면 200개 미만이 적은 방식"),
                ("jointBand","같은 원본에 1등과 5등 400~500개가 함께 나온 횟수 최다"),
                ("atLeast400","5등 400개 이상 달성 최다"),
                ("meanFifth","회차당 5등 게임 수 평균 최고"))
        for key,title in titles:
            line(title)
            leaders=result["leaders"][key]
            if not leaders:
                line("  해당 방식 없음")
            elif key=="jointBand" and not any(sum(cells[k["parent"]][k["recipe"]]["jointBand"]) for k in leaders):
                line("  100개 변형 모두 0회")
            else:
                for leader in leaders:
                    p,r=leader["parent"],leader["recipe"]
                    c=cells[p][r]
                    line(f"  {name(p,r)} | 400~500개 {values(c['fifth400to500'])}회 (원본 대비 {values(c['gainBand'])})"
                         f" | 400개 이상 {values(c['fifth400plus'])}회 | 평균 {average(c['meanFifth'])}개"
                         f" | 원본 1등 보존 {values(c['retained'])}회 / 기회 {values(base[p]['jackpot'])}회"
                         f" | 동시 {values(c['jointBand'])}회")
        line()
        line("앞 125회로 선택한 뒤, 뒤 125회에 같은 변형을 적용한 성적")
        for decision in result["chronological"]:
            p,r=decision["parent"],decision["recipe"]
            first,last=decision["first125"],decision["last125"]
            line(f"  {name(p,r)} | 앞 125회 목표 달성 {values(first['fifth400to500'])}회, 원본 대비 {values(first['gainBand'])}"
                 f" | 뒤 125회 목표 달성 {values(last['fifth400to500'])}회, 원본 대비 {values(last['gainBand'])}")
        line()
        line("변형 전 원본 10종")
        for p,label in parents.items():
            b=base[p]
            line(f"{label} | 5등 400~500개 {values(b['fifth400to500'])}회 | 400개 이상 {values(b['fifth400plus'])}회"
                 f" | 200개 미만 {values(b['below200'])}회 | 평균 {average(b['meanFifth'])}개"
                 f" | 1등 {values(b['jackpot'])}회 | 1등과 목표 동시 {values(b['jointBand'])}회")
            line("  1등이 있었던 회차  "+" / ".join(", ".join(map(str,d)) or "없음" for d in b["jackpotDraws"]))
        line()
        line("100개 변형 상세")
        line("‘보존’은 원본과 변형 모두 1등, ‘상실’은 원본에만 1등, ‘신규’는 변형에만 1등입니다. ‘보존+목표’는 기존 1등이 있던 회차만 봅니다.")
        line("확률 차이는 시드별 결과를 같은 회차 안에서 먼저 평균합니다. 95% 구간은 비교 하나의 보수적 구간이며 보정 p값은 100개 비교를 반영합니다.")
        for p,parent_label in parents.items():
            line()
            line(parent_label)
            for r,recipe_label in recipes.items():
                c=cells[p][r]
                comparison=c["pairedBand"]
                limits=comparison["conservative95PP"]
                line(f"  {recipe_label} | 400~500개 {values(c['fifth400to500'])}회, 원본 대비 {values(c['gainBand'])}"
                     f" | 400개 이상 {values(c['fifth400plus'])}회 | 500개 이상 {values(c['fifth500plus'])}회"
                     f" | 200개 미만 {values(c['below200'])}회 | 평균 {average(c['meanFifth'])}개")
                line(f"    1등 보존 {values(c['retained'])}회 / 원본 기회 {values(base[p]['jackpot'])}회"
                     f" | 상실 {values(c['lost'])}회 | 신규 {values(c['newFirst'])}회"
                     f" | 1등과 목표 동시 {values(c['jointBand'])}회 | 보존+목표 {values(c['parentOpportunity']['retainedAndBand'])}회")
                line(f"    목표 달성률 차이 {comparison['deltaPP']:+.2f}%p (95% 구간 {limits[0]:+.2f}~{limits[1]:+.2f}%p)"
                     f" | 보정 p값 {comparison['bonferroni100']:.4g}")
                for event in c["jackpotEvents"]:
                    label={"retained":"보존","lost":"상실","newFirst":"신규"}[event["status"]]
                    seed=("기준","A","B")[event["seed"]]
                    line(f"    {event['draw']}회 · 시드 {seed} · 1등 {label} · 5등 {event['oldFifth']}→{event['newFifth']}개")
