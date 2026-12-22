"""Produce a compact matrix and full Korean per-case results for the 10-by-10 replay."""


def write_report(out, result, sources, methods):
    controls = {"tournament": "기존 4단계 토너먼트", "random": "같은 원본 무작위 10게임"}
    cells = result["cells"]
    rows = [(s, m, cells[s][m]) for s in sources for m in methods]
    codes = {m: f"M{i:02d}" for i, m in enumerate(methods, 1)}

    def triplet(values):
        return "/".join(str(v) for v in values)

    with (out / "결과.txt").open("x", encoding="utf-8") as f:
        def line(text=""):
            print(text, file=f)

        line("로또 원본 10종 × 최종 10게임 압축법 10종")
        line("1001~1250회의 과거 재현. 매번 해당 추첨 전에 알 수 있던 이력으로 12,000개에서 10게임을 골랐습니다.")
        line("수치 세 개의 순서는 기준 시드 / 추가 시드 A / 추가 시드 B입니다. 같은 250회에서 세 번 생성했습니다.")
        line("표 안의 당첨은 추천 결과를 사후 채점한 기록입니다. 이미 여러 번 분석한 구간이므로 탐색용입니다.")
        line()
        line("1등 결과")
        best = max(sum(c["jackpot"]) for _, _, c in rows)
        total_jackpots = sum(sum(c["jackpot"]) for _, _, c in rows)
        line(f"새 100케이스에서 1등을 한 번이라도 남긴 방식은 {sum(bool(sum(c['jackpot'])) for _, _, c in rows)}개입니다.")
        line(f"케이스와 시드별로 센 1등 기록 합계는 {total_jackpots}건입니다. 한 추첨이 여러 번 포함될 수 있습니다.")
        if best:
            line("세 시드의 1등 회차 수 합계가 가장 큰 케이스")
            for s, m, c in rows:
                if sum(c["jackpot"]) == best:
                    line(f"  {sources[s]} × {methods[m]}  {triplet(c['jackpot'])}회")
        else:
            line("최종 10게임에서 1등이 나온 새 케이스는 없습니다.")
        seconds = sum(sum(v[1] for v in c["counts"]) for _, _, c in rows)
        second_cases = sum(any(v[1] for v in c["counts"]) for _, _, c in rows)
        line(f"2등은 {second_cases}개 케이스에서 총 {seconds}게임입니다. 같은 조합을 여러 번 추천했다면 각각 센 수치입니다.")
        second_draws = sorted({h["draw"] for _, _, c in rows for h in c["top"] if h["grade"] == 2})
        if second_draws:
            line("2등이 나온 서로 다른 회차  " + ", ".join(map(str, second_draws)))
        line()
        line("원본 12,000개의 성적 · 회차 수")
        line("원본 | 1등 포함 | 3등 이상 포함 | 5등 400~500게임 | 5등 400게임 이상 | 5등 200게임 미만 | 평균 5등 게임 수")
        for s, label in sources.items():
            raw = result["raw"][s]
            metrics = [triplet(raw[k]) for k in ("jackpotRounds", "rawHighRounds", "fifth400to500", "fifth400plus", "below200")]
            metrics.append(triplet(f"{v:.1f}" for v in raw["meanFifth"]))
            line(" | ".join([label, *metrics]))
            if any(raw["jackpotRounds"]):
                ids = [",".join(map(str, v)) or "없음" for v in raw["jackpotDraws"]]
                line("    원본에 1등 조합이 있던 회차  " + " / ".join(ids))
        line()
        line("압축법 번호")
        for m, label in methods.items():
            line(f"  {codes[m]}  {label}")
        for title, metric in (("1등", "jackpot"), ("3등 이상", "high")):
            line()
            line(f"100케이스 · 최종 10게임에 {title}이 한 게임 이상 나온 회차 수 (기준/A/B)")
            line("원본 | " + " | ".join(codes.values()))
            for s, label in sources.items():
                line(" | ".join([label, *(triplet(cells[s][m][metric]) for m in methods)]))
        line()
        line("시드별 등수와 상위 당첨 조합")
        line("각 시드의 1~5등 수치는 정확히 그 등수인 게임 수입니다. 3등 이상·4등 이상·전체 당첨은 회차 수입니다.")
        for group, title in ((methods, "실험 100케이스"), (controls, "대조군 20건")):
            line()
            line(title)
            for s, slabel in sources.items():
                for m, mlabel in group.items():
                    c = cells[s][m]
                    line(f"{slabel} × {mlabel}")
                    line(f"  최종 1등 {triplet(c['jackpot'])}회 / 원본 1등 기회 {triplet(result['raw'][s]['jackpotRounds'])}회 (시드별)")
                    for i, seed in enumerate(("기준", "A", "B")):
                        line(f"  {seed} · 1~5등 {triplet(c['counts'][i])}게임 · 3등 이상 {c['high'][i]}회"
                             f" · 4등 이상 {c['fourthRounds'][i]}회 · 전체 당첨 {c['anyRounds'][i]}회")
                    for h in c["top"]:
                        nums = "·".join(map(str, h["numbers"]))
                        line(f"    {h['draw']}회  시드 {h['seed']} (0=기준, 1=A, 2=B)  {h['slot']}번째  {nums}  {h['grade']}등")
