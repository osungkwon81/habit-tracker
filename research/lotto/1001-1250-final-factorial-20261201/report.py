"""Korean plain-text report for the final rolling 6-by-5 comparison."""

from pathlib import Path


def write_report(out: Path, result: dict, sources: dict, methods: dict) -> None:
    runs = ("기준 시드", "추가 시드 A", "추가 시드 B")
    controls = {"tournament": "기존 4단계 토너먼트", "random": "같은 원본에서 무작위 10게임"}
    with (out / "결과.txt").open("x", encoding="utf-8") as report:
        def write(line=""):
            report.write(line + "\n")

        write("로또 최종 10게임 실험 · 원본 6종 × 압축법 5종")
        write("1001~1250회, 서로 다른 추첨 250회. 매 회차 추첨 전 정보로 원본 12,000개에서 10게임을 선정했습니다.")
        write("각 케이스는 시드별로 2,500게임을 추천했습니다. 세 시드는 같은 250회를 반복하므로 독립 추첨 수는 250회입니다.")
        write("주 지표는 회차별로 3등 이상을 남긴 시드 비율을 구한 뒤 250회를 동일 가중 평균합니다. 기준 시드와 추가 시드 A·B를 함께 사용합니다.")
        write("3등 이상은 본번호를 최소 5개 맞힌 경우입니다. 한 회차에 여러 게임이 맞아도 당첨 회차 수에는 한 번만 포함합니다.")
        write("이전에 여러 번 살펴본 과거 구간의 탐색 결과이므로 다음 추첨에서 성적 개선을 보장하지 않습니다.")
        write()
        write("시드별로 3등 이상을 최종 10게임에 남긴 회차 수 (기준 / A / B)")
        write("원본  |  " + "  |  ".join(methods.values()) + "  |  원본에 3등 이상이 있던 회차 (기준 / A / B)")
        for source, label in sources.items():
            cells = result["cells"][source]
            values = ["/".join(map(str,cells[method]["high"])) for method in methods]
            values.append("/".join(map(str,result["raw"][source]["rawHighRounds"])))
            write(f"{label}  |  " + "  |  ".join(values))

        write()
        write("원본 12,000개의 회차별 성적")
        write("‘5등 400~500게임’에는 400개와 500개인 회차를 모두 포함합니다.")
        for source, label in sources.items():
            raw = result["raw"][source]
            write(label)
            for s, run in enumerate(runs):
                write(f"  {run} | 5등 400~500게임 {raw['fifth400to500'][s]}회"
                      f" | 400게임 이상 {raw['fifth400plus'][s]}회"
                      f" | 200게임 미만 {raw['below200'][s]}회"
                      f" | 평균 5등 {raw['meanFifth'][s]:.1f}게임"
                      f" | 3등 이상이 있던 회차 {raw['rawHighRounds'][s]}회")

        for title, policies in (("30케이스별 상세", methods), ("각 원본의 대조군 12건", controls)):
            write()
            write(title)
            write("등수별 수치는 게임 수이고, 3등 이상·4등 이상·전체 당첨은 각각 한 게임 이상 맞힌 회차 수입니다.")
            for source, source_label in sources.items():
                for method, method_label in policies.items():
                    stats = result["cells"][source][method]
                    draws = ", ".join(str(d) for d in stats["uniqueHighDraws"]) or "없음"
                    write()
                    write(f"{source_label} × {method_label}")
                    write(f"  3등 이상이 나온 시드 {stats['seedsWithHigh']}개 / 3개"
                          f" | 중복을 제거한 당첨 회차 {draws}")
                    for s, run in enumerate(runs):
                        grade_counts = " · ".join(str(n) for n in stats["counts"][s])
                        write(f"  {run} | 1~5등 {grade_counts}게임"
                              f" | 3등 이상 {stats['high'][s]}회"
                              f" (앞 125회 {stats['firstHigh'][s]}, 뒤 125회 {stats['lastHigh'][s]})"
                              f" | 4등 이상 {stats['fourthRounds'][s]}회 | 전체 당첨 {stats['anyRounds'][s]}회")
                    for hit in stats["top"]:
                        numbers = "·".join(str(n) for n in hit["numbers"])
                        write(f"    {hit['draw']}회 · 시드 식별자 {hit['seed']} · {hit['slot']}번째 게임"
                              f" · {numbers} · {hit['grade']}등")

        write()
        write("균등 모의추첨 1,024회")
        write("실험에서 고른 10게임을 그대로 두고, 같은 회차의 모든 케이스에 동일한 가상 본번호 6개를 대입했습니다.")
        for key, label in (
                ("maxSum", "세 시드의 3등 이상 회차 수를 합했을 때 30케이스 중 최댓값"),
                ("repeatMethods", "2개 이상 시드에서 3등 이상이 한 번이라도 나온 케이스 수"),
                ("anyMethods", "3개 시드 중 한 번이라도 3등 이상이 나온 케이스 수")):
            stat = result["fair"][key]
            low, high = stat["central95"]
            write(f"  {label} | 실측 {stat['observed']} | 모의평균 {stat['mean']:.2f}"
                  f" | 모의 중앙 95% 범위 {low}~{high} | 실측 이상 {stat['replicationsAtLeastObserved']} / 1,024회")
