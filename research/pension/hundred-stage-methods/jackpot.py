"""After freezing selections, trace the ordinary winning six digits through each complete stage."""
from array import array
from collections import defaultdict
from functools import lru_cache
import gzip
import hashlib
import itertools
import json
from math import comb
from pathlib import Path
import re
import sys

ARMS = {0, -1, -8, -12, -14, -17, *range(1, 101)}
SEEDS = ("sequence", "replicate", "third")
TYPES = ("APPEARED", "COLD_MIX")
STAGES = ("raw", "short", "final")
SIX = re.compile("[0-9]{6}")
TIERS = (3, 4, 5, 6)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def rowstream(path):
    with gzip.open(path, "rt") as f:
        for line in f:
            yield json.loads(line)


def load_lists(path):
    numbers = {}
    for item in rowstream(path):
        key, values = item["hash"], item["numbers"]
        check(key not in numbers and len(values) in (0, 50, 250) and len(set(values)) == len(values),
              "여섯 자리 후보 사전 중복 또는 개수 오류")
        check(all(isinstance(v, str) and SIX.fullmatch(v) for v in values), "후보 여섯 자리 형식 오류")
        check(hashlib.sha256(",".join(values).encode("ascii")).hexdigest() == key, "후보 사전의 순서 해시 오류")
        numbers[key] = array("I", map(int, values))
    return numbers


def matched(numbers, win):
    if win is None:
        return 0
    best = 0
    for n in numbers:
        if n % 1000 != win % 1000:
            continue
        if n == win:
            return 6
        depth = 5 if n % 100000 == win % 100000 else 4 if n % 10000 == win % 10000 else 3
        best = max(best, depth)
    return best


def blank():
    return {"n": 0, "completed": 0, "failures": 0,
            "tiers": {str(k): dict.fromkeys(STAGES, 0) for k in TIERS},
            "rounds6": {s: set() for s in STAGES}, "new_raw6_vs_app": dict.fromkeys(STAGES, 0)}


def add(metrics, depth, base, r, complete, scored):
    metrics["n"] += 1
    metrics["completed"] += int(complete)
    metrics["failures"] += int(not complete)
    if not scored:
        return
    for i, s in enumerate(STAGES):
        for k in TIERS:
            metrics["tiers"][str(k)][s] += int(depth[i] >= k)
        if depth[i] == 6:
            metrics["rounds6"][s].add(r)
            metrics["new_raw6_vs_app"][s] += int(base[0] < 6 and depth[0] == 6)


def purchases(path, draws):
    rows = json.loads(path.read_text())
    group_available = any("group_no" in row for row in rows)
    result = dict(total_rows=len(rows), missing_round_or_number=0, pending_rows=0, scored_rows=0,
                  six_digit_hits=0, group_confirmed_first_prizes=0, group_unknown_among_six_hits=0,
                  group_field_available=group_available)
    rounds = set()
    for p in rows:
        r, n = p.get("round_no"), p.get("pension_number")
        if type(r) is not int or not isinstance(n, str) or not SIX.fullmatch(n):
            result["missing_round_or_number"] += 1
            continue
        if r not in draws:
            result["pending_rows"] += 1
            continue
        rounds.add(r)
        result["scored_rows"] += 1
        if n != draws[r]["winning_number"]:
            continue
        result["six_digit_hits"] += 1
        g = p.get("group_no")
        if g is None:
            result["group_unknown_among_six_hits"] += 1
        elif g == draws[r]["group_no"]:
            result["group_confirmed_first_prizes"] += 1
    result["independent_rounds"] = len(rounds)
    return result


def run(domain, output):
    manifest = json.loads((output / "generation.json").read_text())
    frozen = output / "frozen.jsonl.gz"
    full = output / "pools-full.jsonl.gz"
    drawfile = domain / "draws.json"
    for p, key in ((frozen, "frozen_sha256"), (full, "full_pools_sha256"), (drawfile, "draws_sha256")):
        check(digest(p) == manifest[key], f"{p.name} 고정 입력 불일치")
    draws = {row["round_no"]: row for row in json.loads(drawfile.read_text())}
    check(set(draws) == set(range(1,344)), "1~343회 당첨 이력 필요")
    lists = load_lists(full)
    used = set()
    @lru_cache(maxsize=4000)
    def list_set(key):
        return set(lists[key])
    @lru_cache(maxsize=4000)
    def verify_pair(raw, short):
        check(list_set(short) <= list_set(raw), "압축 여섯 자리 번호가 원본에 없음")
    @lru_cache(maxsize=8000)
    def best(key, win):
        return matched(lists[key], win)
    def stage(item, win):
        raw, short = item["raw_hash"], item["short_hash"]
        used.update((raw, short))
        check(len(lists[raw]) == item["raw_count"] and len(lists[short]) == item["short_count"], "고정 후보 수 불일치")
        verify_pair(raw, short)
        num = item["selected"]
        if num is not None:
            check(int(num) in list_set(short) and SIX.fullmatch(num), "고정 선택 번호가 압축에 없음")
        return best(raw, win), best(short, win), matched([int(num)] if num is not None else [], win)

    methods = {str(arm): defaultdict(blank) for arm in sorted(ARMS)}
    nrows = ncontexts = 0
    seen = set()
    for rid, entries in itertools.groupby(rowstream(frozen), key=lambda row: row["id"]):
        batch = list(entries)
        check(rid not in seen and len(batch) == len(ARMS) and {i["arm"] for i in batch} == ARMS, "케이스 수 또는 입력 순서 오류")
        seen.add(rid)
        nrows += len(batch)
        ncontexts += 1
        r, kind = batch[0]["round"], batch[0]["segment"]
        win = int(draws[r]["winning_number"]) if kind != "pending" else None
        values = {}
        for row in batch:
            check((row["round"], row["segment"]) == (r, kind), "대조 조건 불일치")
            if kind not in SEEDS:
                scores = {kind: (stage(row, win), not row["failure"])}
            else:
                stages = {t: stage(p, win) for t, p in row["pools"].items()}
                picks = row["picks"]
                for j, n in enumerate(picks):
                    short = row["pools"][TYPES[j%2]]["short_hash"]
                    check(SIX.fullmatch(n) and int(n) in list_set(short), "실제 발급한 여섯 자리 번호가 유형별 압축에 없음")
                check(len(set(picks)) == len(picks), "같은 여섯 자리 재발급")
                raw = max((v[0] for v in stages.values()), default=0)
                short = max((v[1] for v in stages.values()), default=0)
                scores = {}
                for k in (5,10):
                    complete = len(picks) >= k
                    final = matched(map(int, picks[:k]), win) if complete else 0
                    scores[kind+str(k)] = ((raw, short, final), complete)
            values[row["arm"]] = scores
        for arm, scores in values.items():
            for g, (depth, complete) in scores.items():
                m = methods[str(arm)]
                baseline = values[0][g][0]
                add(m[g], depth, baseline, r, complete, win is not None)
                if kind in SEEDS:
                    add(m[("early_" if r <= 279 else "late_")+g], depth, baseline, r, complete, True)
    check(ncontexts == 955 and nrows == 101230 and set(lists) == used, "고정 기록 수 또는 전체 번호 사전 참조 불일치")
    comparisons, nominees = {}, {}
    for k in (5, 10):
        def ranking(i):
            counts = [methods[str(i)][f"early_{s}{k}"]["tiers"]["6"]["final"] for s in SEEDS[:2]]
            return min(counts), sum(counts), -i
        candidate = max(range(1,101), key=ranking)
        nominees[str(k)] = candidate if ranking(candidate)[0] > 0 else None
        comparisons[str(k)] = {}
        base = methods["0"][f"sequence{k}"]["rounds6"]["final"]
        for i in range(1,101):
            group = methods[str(i)][f"sequence{k}"]
            exact = group["rounds6"]["final"]
            gains, losses = len(exact-base), len(base-exact)
            n = gains+losses
            p = min(1., 2*sum(comb(n,j) for j in range(min(gains,losses)+1))/2**n)
            comparisons[str(k)][str(i)] = {"gained":gains,"lost":losses,"p_exact":p,"p_bonferroni200":min(1.,p*200)}
    for groups in methods.values():
        for stats in groups.values():
            stats["rounds6"] = {s: sorted(rs) for s,rs in stats["rounds6"].items()}
        groups["pending"].pop("tiers")
        groups["pending"].pop("rounds6")
        groups["pending"].pop("new_raw6_vs_app")
    report = {"methods":methods, "primary_nominees":nominees, "comparison":comparisons,
              "purchases":purchases(domain / "purchases.json", draws), "verified_full_lists":len(lists),
              "verified_rows":nrows, "verification":"여섯 자리 전체 목록·순서·해시 및 발급 포함 관계",
              "frozen_sha256":manifest["frozen_sha256"],"full_pools_sha256":manifest["full_pools_sha256"],
              "purchase_input_sha256":digest(domain / "purchases.json"), "scorer_sha256":digest(Path(__file__))}
    with (output / "jackpot.json").open("x") as f:
        json.dump(report, f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
