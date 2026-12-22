"""Search 64,000 new compression settings, then rerun frozen finalists with fresh seeds."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import gzip
import hashlib
import json
import runpy
import subprocess
import tempfile
import traceback
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parent
OLDER = ROOT.parent / "1001-1250-compression-32000-20261203"
REF = OLDER / "run-20261203T123709Z-8e94320e"
old = runpy.run_path(str(OLDER / "replay.py"))
base, engine, salts, sha, save, start, send, mask, grade_final = (
    old[k] for k in ("base", "engine", "salts", "sha", "save", "start", "send", "mask", "grade_final"))
sources, rankings, scopes, first_sizes, middle_sizes, starts = (
    old[k] for k in ("sources", "rankings", "scopes", "first_sizes", "middle_sizes", "starts"))
grade_codes = old["old"]["grades"]
mid_policies = ("중간 후보 양쪽 구간 교차", "드문 번호와 기존 순위 혼합", "자주 나온 번호와 난수 혼합",
                "첫 조합과 가까운 번호", "상위·하위 순위 교차 가중")
end_policies = ("번호쌍 겹침과 기존 순위", "세 번호 겹침과 번호 커버리지",
                "한두 번호 공유와 과도한 중복 억제", "열 구간별 무작위 한 게임")
cases = [(s, r, c, k, mid, end) for s in sources for r in rankings for c in scopes for k in range(8)
         for mid in mid_policies for end in end_policies]
per_source = 6400
controls = ("기존 34번", "기존 4893번", "기존 8049번", "기존 1329번", "기존 14865번",
            "기존 16829번", "759번 원본 무작위 10게임", "균등 무작위 10게임")
control_sources = (0, 4, 2, 0, 4, 5, 0, None)
prior_ids = (8049, 1329, 14865, 16829)
fresh_salts = tuple(int.from_bytes(hashlib.sha256(f"lotto-final-64000-validation-{i}".encode()).digest()[:8],
                                  "big") for i in range(3))
assert len(cases) == len(set(cases)) == 64000
assert len(set((*salts, *fresh_salts))) == 6


def run_seed(rep, binary, out, refs, ids):
    search = ids is None
    stage = "search" if search else "repeat"
    total = len(cases) if search else len(ids)
    requested = set() if search else set(ids)
    complete_audits = set()
    destination = out / f"{stage}-{rep}.jsonl.gz"
    with ExitStack() as stack:
        proc = start(stack, [binary])
        send(proc, "0\n" if search else " ".join(map(str, (total, *ids))) + "\n")
        past = stack.enter_context(gzip.open(REF / f"seed-{rep}.jsonl.gz", "rt")) if search else [None] * len(refs)
        result = stack.enter_context(gzip.open(destination, "xt", compresslevel=2))
        assert len(refs) == 250
        for ref, old_line in zip(refs, past, strict=True):
            draw = ref["draw"]
            seed = (0x541936faa08b + draw * 1000003) ^ (salts if search else fresh_salts)[rep]
            send(proc, " ".join(map(str, (draw, rep, seed, *ref["panels"], *ref["past"]))) + "\n")
            ready = proc.stdout.readline().split()
            assert ready == ["READY", str(draw), str(rep)], (draw, rep, ready, proc.poll())
            hashes = [proc.stdout.readline().strip() for _ in sources]
            commitment, unique = proc.stdout.readline().split()
            control_hash = proc.stdout.readline().strip()
            assert all(len(x) == 64 for x in (*hashes, commitment, control_hash)) and 0 < int(unique) <= total
            winning = ref["winning"]
            main, bonus = mask(winning[:6]), mask(winning[6:])
            send(proc, f"{draw} {main} {bonus}\n")
            raw = [base["line"](proc, 6) for _ in sources]
            assert all(sum(x) == 12000 for x in raw)
            benchmarks = base["line"](proc, len(controls))
            if search:
                prior = json.loads(old_line)
                assert (prior["draw"], prior["rep"], prior["historyThrough"]) == (draw, rep, draw - 1)
                assert hashes == prior["rawHashes"] and raw == prior["raw"]
                historic = [prior["controls"][0] // 2, prior["controls"][1] // 4,
                            *(prior["outcomes"][i-1] // 4 for i in prior_ids)]
                assert benchmarks[:6] == historic, (draw, rep, benchmarks, historic)
            packed = ([v for _ in sources for v in base["line"](proc, per_source)] if search
                      else base["line"](proc, total))
            assert len(packed) == total
            witness_count = base["line"](proc, 1)[0]
            witnesses = []
            observed = set()
            locations = {} if search else {i: j for j, i in enumerate(ids)}
            for _ in range(witness_count):
                i, first_n, middle_n, *games = map(int, proc.stdout.readline().split())
                assert 0 <= i < len(cases) and i not in observed
                observed.add(i)
                config = cases[i][3]
                assert first_n == first_sizes[config] and middle_n == middle_sizes[config]
                assert len(games) == first_n + middle_n + 10
                first, middle, final = games[:first_n], games[first_n:-10], games[-10:]
                assert len(set(first)) == first_n and len(set(middle)) == middle_n and len(set(final)) == 10
                assert set(final).issubset(middle) and set(middle).issubset(first)
                assert all(m.bit_count() == 6 and m.bit_length() <= 45 for m in first)
                value = packed[i if search else locations[i]]
                independent = grade_final(final, winning)[1:]
                assert independent == grade_codes(value)
                assert value % 4 == 2 * int(main in first) + int(main in middle)
                if search and i % 3 == rep and (37*i + 17 + rep*23) % 250 == draw - 1001:
                    complete_audits.add(i)
                if sum(independent[:3]):
                    top = []
                    for m in final:
                        rank = grade_final([m], winning).index(1)
                        if 1 <= rank <= 3:
                            top.append(dict(rank=rank, numbers=[n for n in range(1, 46) if m >> (n-1) & 1]))
                    witnesses.append(dict(id=i+1, top=top))
            if not search:
                assert observed == requested
            result.write(json.dumps(dict(draw=draw, rep=rep, historyThrough=draw-1, raw=raw, rawHashes=hashes,
                commitment=commitment, controlHash=control_hash, uniqueFinalTen=int(unique), controls=benchmarks,
                outcomes=packed, witnesses=witnesses), separators=(",", ":")) + "\n")
            if rep == 0 and draw % 25 == 0:
                result.flush()
                name = "64,000개 케이스" if search else "새 시드로 고정 후보"
                print(f"{draw}회차까지 {name} 채점", flush=True)
        proc.stdin.close()
        assert proc.wait() == 0
        if search:
            assert len(complete_audits) == sum(i % 3 == rep for i in range(len(cases)))
    return destination


def decode(values):
    powers = np.array([1, 11, 121, 1331, 14641], dtype=np.int32)
    return (values[..., None] // powers) % 11


def summarize(paths, ids):
    search = ids is None
    ids = list(range(len(cases))) if search else ids
    count = len(ids)
    sources_by_case = np.array([i // per_source for i in ids])
    rank_totals = np.zeros((count, 3, 5), dtype=np.int32)
    stage_totals = np.zeros((count, 2), dtype=np.int32)
    rank_halves = np.zeros((count, 2, 5), dtype=np.int32)
    winning_draws = np.zeros(count, dtype=np.int32)
    first_draws = np.zeros(count, dtype=np.int32)
    raw_totals = np.zeros((len(sources), 3, 5), dtype=np.int32)
    benchmark_grades = np.zeros((250, 3, len(controls), 5), dtype=np.int32)
    repeat_grades = None if search else np.zeros((250, 3, count, 5), dtype=np.int32)
    witness_events = {}
    commitments = set()
    unique_counts = []
    with ExitStack() as stack:
        streams = [stack.enter_context(gzip.open(p, "rt")) for p in paths]
        for step, lines in enumerate(zip(*streams, strict=True)):
            draw = 1001 + step
            rows = [json.loads(line) for line in lines]
            assert [r["rep"] for r in rows] == [0, 1, 2]
            assert all(r["draw"] == draw and r["historyThrough"] == draw-1 for r in rows)
            raw = np.array([r["raw"] for r in rows], dtype=np.int32)[:, :, 1:]
            raw_totals += raw.transpose(1, 0, 2)
            benchmark_grades[step] = decode(np.array([r["controls"] for r in rows], dtype=np.int32))
            for rep, row in enumerate(rows):
                unique_counts.append(row["uniqueFinalTen"])
                commitments.add(row["commitment"])
                for w in row["witnesses"]:
                    witness_events.setdefault(w["id"], []).append(dict(draw=draw, seed=rep, top=w["top"]))
            encoded = np.array([r["outcomes"] for r in rows], dtype=np.int32)
            assert encoded.shape == (3, count)
            grades = decode(encoded // 4)
            first, middle = encoded >> 1 & 1, encoded & 1
            assert (grades.sum(axis=2) <= 10).all() and (grades[:, :, 0] <= middle).all()
            assert (middle <= first).all() and (first <= raw[:, sources_by_case, 0]).all()
            rank_totals += grades.transpose(1, 0, 2)
            rank_halves[:, int(draw > 1125)] += grades.sum(axis=0)
            stage_totals[:, 0] += first.sum(axis=0)
            stage_totals[:, 1] += middle.sum(axis=0)
            winning_draws += (grades > 0).any(axis=(0, 2))
            first_draws += (grades[:, :, 0] > 0).any(axis=0)
            if repeat_grades is not None:
                repeat_grades[step] = grades
    assert len(unique_counts) == len(commitments) == 750
    refs = {s: dict(rawRankCounts=row.sum(axis=0).tolist(), rawMeanFifthOrBetter=float(row.sum()/750),
                   rawMeanBySeed=(row.sum(axis=1)/250).tolist()) for s, row in zip(sources, raw_totals, strict=True)}
    benchmark = {}
    for i, (name, s) in enumerate(zip(controls, control_sources, strict=True)):
        row = benchmark_grades[:, :, i]
        total = row.sum(axis=(0, 1)).tolist()
        benchmark[name] = dict(name=name, source=sources[s] if s is not None else None,
            rawMeanFifthOrBetter=refs[sources[s]]["rawMeanFifthOrBetter"] if s is not None else None,
            finalRankCounts=total, finalWinTotal=sum(total), finalCountsBySeed=row.sum(axis=0).tolist(),
            winningDistinctDraws=int((row > 0).any(axis=(1, 2)).sum()),
            finalFirstDistinctDraws=int((row[:, :, 0] > 0).any(axis=1).sum()),
            finalFirstEvents=[dict(draw=1001+int(d), seed=int(r)) for d, r in np.argwhere(row[:, :, 0] > 0)])
    totals = rank_totals.sum(axis=1)
    result = []
    for i, index in enumerate(ids):
        s, r, scope, k, mid, end = cases[index]
        finds = witness_events.get(index+1, [])
        counts = totals[i].tolist()
        assert [sum(t["rank"] == rank for w in finds for t in w["top"]) for rank in range(1, 4)] == counts[:3]
        result.append(dict(id=index+1, source=s, ranking=r, scope=scope, config=k+1, middlePolicy=mid, endPolicy=end,
            initialSize=first_sizes[k], middleSize=middle_sizes[k], start=starts[k]+1 if scope in scopes[:2] else None,
            rawFirst=refs[s]["rawRankCounts"][0], rawMeanFifthOrBetter=refs[s]["rawMeanFifthOrBetter"],
            initialFirst=int(stage_totals[i, 0]), middleFirst=int(stage_totals[i, 1]),
            finalRankCounts=counts, finalWinTotal=sum(counts), finalCountsBySeed=rank_totals[i].tolist(),
            finalCountsByHalf=rank_halves[i].tolist(), winningDistinctDraws=int(winning_draws[i]),
            finalFirstDistinctDraws=int(first_draws[i]), witnesses=finds))
    return dict(refs=refs, controls=benchmark, cases=result, unique=dict(min=min(unique_counts),
                avg=float(np.mean(unique_counts)), max=max(unique_counts))), benchmark_grades, repeat_grades


def rank(x):
    return x["finalFirstDistinctDraws"], x["finalRankCounts"][0], x["finalWinTotal"], x["rawMeanFifthOrBetter"], -x["id"]


def shortlist(data):
    ordered = sorted(data, key=rank, reverse=True)
    by_source = [next(x for x in ordered if x["source"] == s) for s in sources]
    high_total = max(data, key=lambda x: (x["finalWinTotal"], *rank(x)))
    most_repeatable = max((x for x in data if x["finalFirstDistinctDraws"] > 0),
        key=lambda x: (min(sum(v) for v in x["finalCountsBySeed"]), *rank(x)), default=ordered[0])
    picks = {x["id"]: x for x in (*ordered[:6], *by_source, high_total, most_repeatable)}
    return [picks[i] for i in sorted(picks)]


def check_repeat(data, comparison, repeat):
    labels = [*controls, *(f'새 {x["id"]}번' for x in data["cases"])]
    rows = [*data["controls"].values(), *data["cases"]]
    grades = np.concatenate((comparison, repeat), axis=2)
    per_draw = grades.sum(axis=3).mean(axis=1)
    comparisons = []
    rng = np.random.default_rng(0x3457310673)
    draws = 250
    # Repeated seeds share the same official draw. Resample one joint row per draw.
    weights = rng.multinomial(draws, np.full(draws, 1/draws), size=30000)
    for benchmark in (0, 3):
        for i in range(len(labels)):
            if i == benchmark:
                continue
            diff = per_draw[:, i] - per_draw[:, benchmark]
            same_seed = (grades[:, :, i].sum(axis=(0, 2)) -
                         grades[:, :, benchmark].sum(axis=(0, 2)))
            comparisons.append((benchmark, i, diff, same_seed))
    values = np.column_stack([x[2] for x in comparisons])
    sampled = weights @ values / draws
    summary = []
    for j, (benchmark, i, diff, same_seed) in enumerate(comparisons):
        low95, high95 = np.quantile(sampled[:, j], [0.025, 0.975])
        alpha = 0.05/(2*len(comparisons))
        lower, upper = np.quantile(sampled[:, j], [alpha, 1-alpha])
        left, right = rows[i], rows[benchmark]
        eligible = (left["rawMeanFifthOrBetter"] is not None and
            left["rawMeanFifthOrBetter"] >= right["rawMeanFifthOrBetter"] and
            left["finalFirstDistinctDraws"] >= right["finalFirstDistinctDraws"] and
            int((same_seed > 0).sum()) >= 2 and lower > 0)
        summary.append(dict(name=labels[i], benchmark=labels[benchmark], meanChange=float(diff.mean()),
            interval95=[float(low95), float(high95)], adjustedInterval95=[float(lower), float(upper)],
            finalTotalChangeBySeed=same_seed.tolist(), eligible=bool(eligible)))
    return summary


def row(x):
    return (f'{x["id"]:05d} | {x["source"]} | {x["ranking"]} | {x["scope"]} 설정 {x["config"]} | '
            f'{x["initialSize"]}→{x["middleSize"]}→10 | {x["middlePolicy"]} / {x["endPolicy"]} | '
            f'원본 평균 {x["rawMeanFifthOrBetter"]:.3f} | '
            f'1등 원본 {x["rawFirst"]}→첫 압축 {x["initialFirst"]}→중간 {x["middleFirst"]}→최종 {x["finalRankCounts"][0]} | '
            f'최종 1~5등 {x["finalRankCounts"]} | 최종 당첨 합계 {x["finalWinTotal"]}')


def write_report(out, search, repeated, comparison):
    order = sorted(search["cases"], key=rank, reverse=True)
    lines = ["64,000개 로또 압축 설정 결과", "",
        "1001~1250회, 회차 T의 추첨 직전 입력만 이용했다. 원본 10종 × 점수 5종 × 첫 압축 범위 8종 × 크기 8종 × 새 중간·최종 방법 20종.",
        "기준 시드 3개로 전체 탐색, 다른 시드 3개로 사전에 고정한 후보와 비교 기준을 다시 채점했다. 두 채점 모두 같은 과거 250회차를 사용했다.",
        "순위는 최종 1등이 나온 서로 다른 회차 수, 최종 1등 건수, 최종 5등 이상 합계, 원본 평균, 케이스 번호 순.", "",
        "64,000개 상위 10개", *map(row, order[:10]), "", "새 시드 비교"]
    for item in (*repeated["controls"].values(), *repeated["cases"]):
        name = item["name"] if "name" in item else f'새 {item["id"]}번 ({item["source"]})'
        raw_mean = item["rawMeanFifthOrBetter"]
        raw = "—" if raw_mean is None else f"{raw_mean:.3f}"
        lines.append(f'{name} | 원본 평균 {raw} | 최종 1~5등 {item["finalRankCounts"]} | '
                     f'당첨 합계 {item["finalWinTotal"]} | 시드별 합계 {[sum(x) for x in item["finalCountsBySeed"]]}')
    lines.extend(["", "새 시드 최종 당첨 합계의 회차당 차이와 다중 비교 보정 구간"])
    for x in comparison:
        low, high = x["adjustedInterval95"]
        lines.append(f'{x["name"]} / {x["benchmark"]} | 차이 {x["meanChange"]:+.5f} | '
                     f'95% 구간 [{low:+.5f}, {high:+.5f}] | 기준 통과 {x["eligible"]}')
    lines.extend(["", "전체 64,000개 케이스", *map(row, search["cases"])])
    (out / "결과.txt").write_text("\n".join(lines)+"\n", encoding="utf-8")


def run(out, tmp):
    reference = json.loads((REF / "summary.json").read_text())
    assert reference["status"] == "complete"
    assert [sha(REF / f"seed-{i}.jsonl.gz") for i in range(3)] == reference["seedLogHashes"]
    assert sha(REF / "source.zip") == json.loads((REF / "plan.json").read_text())["sourceSha256"]
    refs, manifest = old["old"]["old"]["old"]["prior"]["third"]["inputs"]()
    draws = [mask(row[:6]) for row in engine["load_draws"]()]
    for ref in refs:
        t = ref["draw"]
        ref["past"] = draws[t-313:t-1][::-1]
        assert len(ref["past"]) == 312 and ref["past"][:52][::-1] == ref["recent"]
    with zipfile.ZipFile(REF / "source.zip") as z:
        for name in z.namelist():
            if name == "driver.cpp":
                driver = z.read(name).decode()
                assert driver.count("int main() {") == 1
                (tmp / "driver_32000.cpp").write_text(driver.replace("int main() {", "int previous_main() {"))
            elif name.endswith((".cpp", ".hpp")):
                (tmp / name).write_bytes(z.read(name))
    binary = tmp / "driver"
    subprocess.run(["clang++", "-O3", "-std=c++17", "-I", str(tmp), str(ROOT / "driver.cpp"), "-o", str(binary)], check=True)
    with zipfile.ZipFile(out / "source.zip", "x", zipfile.ZIP_DEFLATED) as z:
        for src in (ROOT / "driver.cpp", ROOT / "replay.py", *sorted(tmp.glob("*.cpp")), *sorted(tmp.glob("*.hpp"))):
            z.write(src, src.name)
    save(out / "plan.json", dict(draws=[1001, 1250], cutoff="T-1", searchSeeds=salts, repeatSeeds=fresh_salts,
        inputSha256=manifest["inputSha256"], sourceSha256=sha(out / "source.zip"), binarySha256=sha(binary),
        priorSummarySha256=sha(REF / "summary.json"), cases=64000,
        dimensions=dict(sources=sources, rankings=rankings, scopes=scopes, firstSizes=first_sizes, middleSizes=middle_sizes,
            starts=starts, middlePolicies=mid_policies, finalPolicies=end_policies),
        controls=controls, rankOrder=["distinct final first draws", "final first count", "final rank 1–5 sum",
            "raw rank 1–5 mean", "lower case id"], shortlist="Overall top six, best per source, highest all-prize total, "
            "and best minimum seed all-prize total among final first winners; de-duplicate by case ID.",
        repeatDecision="Paired draw-bootstrap 30000 draws of the 250 rows, including all fixed contenders and controls vs "
            "34 and 1329, family-wise Bonferroni. Lower bound above zero, nonlower raw mean and distinct first draws, "
            "higher final total on at least two of three fresh seeds. Reused calendar draws are exploratory.",
        verification="Require per-draw/seed matches for exact legacy raw pools and six historical selectors in search. "
            "Independently grade at least one full three-stage sample from every new case in search, "
            "all its top-three finishes, and every draw-seed for every new finalist in repeat. "
            "Commit pools and final tickets before official outcomes are supplied to C++."))

    with ProcessPoolExecutor(max_workers=3) as workers:
        jobs = [workers.submit(run_seed, rep, binary, out, refs, None) for rep in range(3)]
        search_logs = [f.result() for f in jobs]
        search, _, _ = summarize(search_logs, None)
        finalists = shortlist(search["cases"])
        ids = [x["id"]-1 for x in finalists]
        selection = dict(finalists=finalists, seedLogHashes=[sha(p) for p in search_logs])
        save(out / "finalists.json", selection)
        frozen_sha = sha(out / "finalists.json")
        print(f"64,000개 전체 채점 완료. 후보 {len(ids)}개와 비교 기준을 고정해 새 시드로 재검증합니다.", flush=True)
        jobs = [workers.submit(run_seed, rep, binary, out, refs, ids) for rep in range(3)]
        repeat_logs = [f.result() for f in jobs]
    assert sha(out / "finalists.json") == frozen_sha
    repeat, benchmarks, repeat_grades = summarize(repeat_logs, ids)
    paired = check_repeat(repeat, benchmarks, repeat_grades)
    write_report(out, search, repeat, paired)
    order = sorted(search["cases"], key=rank, reverse=True)
    repeated_counts = [x["finalFirstDistinctDraws"] for x in search["cases"]]
    save(out / "summary.json", dict(status="complete", caseCount=len(cases), searchDraws=250, searchSeeds=3,
        searchFinalTenInstances=64000*750, searchIndependentlyCheckedCases=64000, repeatSeeds=3,
        repeatFinalTenInstances=len(ids)*750, repeatIndependentlyCheckedInstances=len(ids)*750,
        finalistSha256=frozen_sha, seedLogHashes=dict(search=selection["seedLogHashes"], repeat=[sha(p) for p in repeat_logs]),
        searchRankedTop=order[:30], searchBestPerSource={s: next(x for x in order if x["source"] == s) for s in sources},
        searchFirstDrawDistribution={str(i): repeated_counts.count(i) for i in sorted(set(repeated_counts))},
        searchControls=search["controls"], searchReferences=search["refs"], searchUnique=search["unique"],
        repeat=repeat, paired=paired))


if __name__ == "__main__":
    out = ROOT / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8])
    out.mkdir()
    print(out, flush=True)
    with tempfile.TemporaryDirectory(prefix="lotto-final-64000-") as tmp:
        try:
            run(out, Path(tmp))
        except BaseException:
            save(out / "failure.json", dict(status="incomplete", error=traceback.format_exc()))
            raise
