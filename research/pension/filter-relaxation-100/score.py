"""Score the frozen filter-relaxation experiment against ordinary and bonus numbers."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import groupby
from math import comb
from pathlib import Path
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREVIOUS = HERE.parent / "hundred-stage-methods"
sys.path.insert(0, str(PREVIOUS))
from jackpot import STAGES, TYPES, SEEDS, SIX, check, digest, load_lists, matched, rowstream
sys.path.insert(0, str(HERE.parent / "phone-shortlist-study"))
from load_archives import load_one, read_record

REFS = {0: 0, -8: -8, -17: -17, 20: -120, 1: -101, 5: -105, 13: -113, 38: -138}
NEW = range(1, 101)
ARMS = set(REFS.values()) | {-999, *NEW}
ROUNDS = set(range(157, 342))
DEPTHS = (3, 4, 5, 6)


def load(path):
    return json.loads(path.read_bytes())


def comparison_id(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                                     allow_nan=False).encode()).digest()


def history(archive, domain):
    draws = {r["round_no"]: r for r in load(domain / "draws.json")}
    check(set(draws) == set(range(1, 344)), "일반 당첨 이력 범위 오류")
    user = archive if archive.name == "user" else archive / "user"
    snapshots = sorted(user.glob("344*.json.gz"))
    check(len(snapshots) == 2, "344회 보관 입력 두 건 필요")
    bonus = None
    proofs = {}
    for p in snapshots:
        ident = p.name.removesuffix(".json.gz")
        load_one(user, ident, draws)
        record = read_record(p)
        source = {r["roundNo"]: r["bonusNumber"] for r in record["input"]["draws"]}
        check(set(source) == set(draws) and all(isinstance(n,str) and SIX.fullmatch(n) for n in source.values()),
              "보너스 이력 누락 또는 형식 오류")
        check(bonus is None or source == bonus, "344회 두 입력의 보너스 번호가 다릅니다.")
        bonus = source
        proofs[ident] = {"record":record["recordHash"], "input":record["inputHash"]}
    return draws, bonus, proofs


def reference_hashes(study, frozen, full, domain):
    manifest = load(study / "generation.json")
    for key, path in (("frozen_sha256",frozen), ("full_pools_sha256",full), ("draws_sha256",domain / "draws.json")):
        check(digest(path) == manifest[key], f"{path.name} 입력 해시 오류")
    if "study_sha256" in manifest:
        for rel, expected in manifest["study_sha256"].items():
            check(digest(ROOT / rel) == expected, f"생성 당시 소스 불일치 {rel}")
    before = load(PREVIOUS / "generation.json")
    oldfile = PREVIOUS / "frozen.jsonl.gz"
    oldhash = digest(oldfile)
    check(oldhash == before["frozen_sha256"] == load(PREVIOUS / "results.json")["frozen_sha256"],
          "직전 100개 실험 고정 결과 해시 오류")
    check(before["inputs_sha256"] == manifest["inputs_sha256"] and before["draws_sha256"] == manifest["draws_sha256"],
          "실험 대조 조건 또는 추첨 자료가 바뀌었습니다.")
    expected = {}
    for row in rowstream(oldfile):
        if row["arm"] in REFS:
            row["arm"] = REFS[row["arm"]]
            key = row["id"], row["arm"]
            check(key not in expected, "직전 비교행 중복")
            expected[key] = comparison_id(row)
    check(len(expected) == 7640, "직전 8개 기준 행 수 오류")
    return manifest, expected, oldhash


def empty_result():
    return {"n":0, "completed":0, "failures":0,
            "tiers":{k:dict.fromkeys(STAGES, 0) for k in ("3","4","5","6","bonus")},
            "rounds6":{k:set() for k in STAGES}, "rounds_bonus":{k:set() for k in STAGES}}


def add(record, scores, complete, round_no):
    record["n"] += 1
    record["completed"] += int(complete)
    record["failures"] += int(not complete)
    for stage, (depth, bonus) in zip(STAGES, scores):
        for k in DEPTHS:
            record["tiers"][str(k)][stage] += int(depth >= k)
        if depth == 6:
            record["rounds6"][stage].add(round_no)
        if bonus:
            record["tiers"]["bonus"][stage] += 1
            record["rounds_bonus"][stage].add(round_no)


def sequence_check(picks, pools, arm):
    check(len(picks) <= 10 and len(picks) == len(set(picks)) and all(isinstance(n,str) and SIX.fullmatch(n) for n in picks),
          "실제 연속 발급 개수 또는 번호 중복 오류")
    for j,n in enumerate(picks):
        check(TYPES[j%2] in pools, "유형별 원본 누락")
        if arm != -999:
            check(n[-2:] not in {p[-2:] for p in picks[max(0,j-3):j]}, "최근 끝 두 자리 중복")
            if j:
                prev = picks[j-1]
                check(n[-1] != prev[-1] and sum(x != y for x,y in zip(n,prev)) >= 3, "반대 유형 발급 조건 오류")


def pvalue(gain, loss):
    different = gain + loss
    return min(1., 2*sum(comb(different, i) for i in range(min(gain,loss)+1))/(2**different))


def compare(methods, failed, ref, k):
    result = {}
    key = "sequence"+str(k)
    a = methods[str(ref)][key]["rounds6"]["final"]
    for arm in NEW:
        completed = ROUNDS - failed.get((arm,k),set()) - failed.get((ref,k),set())
        b = methods[str(arm)][key]["rounds6"]["final"]
        gain, loss = len((b-a)&completed), len((a-b)&completed)
        p = pvalue(gain, loss)
        result[str(arm)] = {"paired":len(completed),"gained":gain,"lost":loss,"both":len(a&b&completed),
                            "difference_pp":100*(gain-loss)/len(completed) if completed else None}
        if ref == 0:
            result[str(arm)].update(p_exact=p,p_bonferroni200=min(1.,200*p))
    return result


def run(archive, domain, study):
    frozen, full = study / "frozen.jsonl.gz", study / "pools-full.jsonl.gz"
    manifest, expected, oldhash = reference_hashes(study, frozen, full, domain)
    draws, bonus, proofs = history(archive, domain)
    lists = load_lists(full)
    used = set()
    @lru_cache(maxsize=2048)
    def as_set(h):
        return set(lists[h])
    @lru_cache(maxsize=6000)
    def suffixes(h):
        return sorted({f"{n%1000:03}" for n in lists[h]})
    @lru_cache(maxsize=6000)
    def validate_pair(raw, short):
        check(as_set(short) <= as_set(raw), "여섯 자리 압축 후보가 원본에 없습니다.")
    @lru_cache(maxsize=8000)
    def match_stage(h, w, b):
        return matched(lists[h], w), b in as_set(h)

    stats = Counter()
    def pool(s, win, b):
        raw, short = s["raw_hash"], s["short_hash"]
        used.update((raw,short))
        validate_pair(raw,short)
        check(len(lists[raw]) == s["raw_count"] and len(lists[short]) == s["short_count"]
              and suffixes(raw) == sorted(s["raw"]) and suffixes(short) == sorted(s["short"]), "후보 개수 또는 끝 세 자리 집합 불일치")
        check(isinstance(s["failure"],str) and type(s["attempts"]) is int and 0 <= s["attempts"] <= 20000,
              "생성 시도 또는 종료 상태 오류")
        sel = s["selected"]
        if s["failure"]:
            check(sel is None, "실패 상태에서 선호 번호 반환")
        else:
            check(len(lists[raw]) == 250 and len(lists[short]) == 50 and isinstance(sel,str)
                  and SIX.fullmatch(sel) and int(sel) in as_set(short), "미완성 후보 또는 최종 번호 포함 오류")
        stats["stages"] += 1
        stats["failed_stages"] += int(bool(s["failure"]))
        stats["raw_under_250"] += int(len(lists[raw]) < 250)
        stats["short_under_50"] += int(len(lists[short]) < 50)
        return match_stage(raw,win,b), match_stage(short,win,b)

    methods = {str(i):defaultdict(empty_result) for i in sorted(ARMS)}
    failed = defaultdict(set)
    events, seen, keys = [], set(), defaultdict(list)
    reference_count = 0
    distinct_sets = defaultdict(list)
    for ident, stream in groupby(rowstream(frozen), key=lambda row: row["id"]):
        block = list(stream)
        check(len(block) == len(ARMS) and {x["arm"] for x in block} == ARMS and ident not in seen, "조건 또는 케이스 수 오류")
        seen.add(ident)
        control = next(x for x in block if x["arm"] == 0)
        seg, r, typ = control["segment"],control["round"],control.get("type")
        scored = seg != "pending"
        if seg in SEEDS:
            check(r in ROUNDS and ident == {"sequence":"seq-","replicate":"rep-","third":"tri-"}[seg]+str(r), "시드·회차 식별자 오류")
            keys[seg].append(r)
        else:
            check(seg in ("historical","phone","pending") and typ in TYPES, "발급 유형 또는 구간 오류")
            keys[seg].append((r,typ))
        w = int(draws[r]["winning_number"]) if scored else None
        b = int(bonus[r]) if scored else None
        raw_isolation = {}
        diverse = defaultdict(set)
        for row in block:
            arm = row["arm"]
            check((row["segment"],row["round"],row.get("type"))==(seg,r,typ),"기준과 발급 환경 불일치")
            if arm in REFS.values():
                check(expected.pop((ident,arm), None) == comparison_id(row), f"직전 고정 기록 불일치 {ident}/{arm}")
                reference_count += 1
            stats["failed_rows"] += int(bool(row["failure"]))
            if seg in SEEDS:
                pools, picks = row["pools"], row["picks"]
                check(set(pools)<=set(TYPES) and bool(row["failure"]) == (len(picks)<10), "연속 발급 상태 불일치")
                sequence_check(picks,pools,arm)
                for j,n in enumerate(picks):
                    check(int(n) in as_set(pools[TYPES[j%2]]["short_hash"]), "실제 발급 번호가 해당 유형의 압축에 없습니다.")
                valuations = [pool(s,w,b) for s in pools.values()]
                stages = [(max((v[i][0] for v in valuations),default=0),any(v[i][1] for v in valuations)) for i in (0,1)]
                budgets = (5,10)
            else:
                stages = list(pool(row,w,b))
                picks = [row["selected"]] if row["selected"] is not None else []
                budgets = (1,)
                if arm in NEW:
                    criterion = (arm-1)//5
                    h = raw_isolation.setdefault(criterion, row["raw_hash"])
                    check(h == row["raw_hash"], "같은 원본 조건에 상이한 압축 전 후보")
                    if criterion == 0:
                        check(all(row[field] == control[field] for field in ("raw_hash","raw_count","attempts")),
                              f"{ident}/{arm}: 두 필터와 앱 제안을 유지한 원본 순서·시도 수 불일치")
                        stats["app_raw_controls_checked"] += 1
            depths = []
            for j,n in enumerate(picks,1):
                d = matched([int(n)],w)
                is_bonus = b is not None and int(n) == b
                depths.append((d,is_bonus))
                if scored and (d >= 3 or is_bonus):
                    actual_suffix = 0
                    for chosen, winning in zip(reversed(n), reversed(draws[r]["winning_number"])):
                        if chosen != winning:
                            break
                        actual_suffix += 1
                    events.append(dict(arm=arm,id=ident,segment=seg,round=r,slot=j,number=n,ordinary_suffix=actual_suffix,
                                       official=draws[r]["winning_number"],group=draws[r]["group_no"],
                                       bonus_number=bonus[r],bonus_hit=is_bonus))
            for k in budgets:
                g = seg+str(k) if k != 1 else seg
                complete = len(picks)>=k
                right = depths[:k] if complete else []
                final = (max((v[0] for v in right),default=0),any(v[1] for v in right))
                metrics = methods[str(arm)]
                if scored:
                    add(metrics[g], [*stages,final], complete, r)
                    if seg in SEEDS:
                        add(metrics[("early_" if r<=279 else "late_")+g], [*stages,final], complete, r)
                        if seg == "sequence" and not complete:
                            failed[(arm,k)].add(r)
                        if complete and arm in NEW:
                            diverse[k].add(tuple(sorted(picks[:k])))
                else:
                    stats_pending = metrics[g]
                    stats_pending["n"] += 1
                    stats_pending["completed"] += int(complete)
                    stats_pending["failures"] += int(not complete)
        for k, variants in diverse.items():
            distinct_sets[seg+str(k)].append(len(variants))

    check(not expected and reference_count == 7640 and len(seen)==955 and used==set(lists),"기준·원본 사전·조건 수 불일치")
    for seg in SEEDS:
        check(set(keys[seg])==ROUNDS and len(keys[seg])==185,"185개 회차 누락")
    check(set(keys["historical"])=={(r,t) for r in ROUNDS for t in TYPES} and len(keys["historical"])==370,
          "단독 370조합 누락")
    check(Counter(r for r,t in keys["phone"]) == {342:5,343:23} and set(keys["pending"])=={(344,t) for t in TYPES},
          "휴대폰 평가/보류 범위 불일치")
    comparisons, versus_uniform, nominees = {},{},{}
    for k in (5,10):
        comparisons[str(k)] = compare(methods,failed,0,k)
        versus_uniform[str(k)] = compare(methods,failed,-999,k)
        def rank(arm):
            hits = [methods[str(arm)][f"early_{seg}{k}"]["tiers"]["6"]["final"] for seg in SEEDS[:2]]
            return min(hits),sum(hits),-arm
        candidate = max(NEW,key=rank)
        nominees[str(k)] = candidate if rank(candidate)[0] else None
    for gs in methods.values():
        for name, group in gs.items():
            if name=="pending":
                for key in ("tiers","rounds6","rounds_bonus"):
                    group.pop(key)
            else:
                for key in ("rounds6","rounds_bonus"):
                    group[key] = {s:sorted(v) for s,v in group[key].items()}
    summary = {"rows":len(seen)*len(ARMS),"contexts":len(seen),"verified_reference_rows":reference_count,
               "previous_frozen_sha256":oldhash,"full_lists":len(lists),"diagnostics":dict(stats),
               "diversity":{g:{"mean":sum(v)/len(v),"min":min(v),"max":max(v)} for g,v in distinct_sets.items()},
               "bonus_input_proofs":proofs}
    result = {"methods":methods,"events":events,"primary_nominees":nominees,"comparison":comparisons,
              "uniform_comparison":versus_uniform,"verification":summary,"frozen_sha256":manifest["frozen_sha256"],
              "full_pools_sha256":manifest["full_pools_sha256"],"scorer_sha256":digest(Path(__file__)),
              "imported_sources_sha256":{"jackpot.py":digest(PREVIOUS/"jackpot.py"),
                  "load_archives.py":digest(HERE.parent/"phone-shortlist-study/load_archives.py")}}
    with (study/"results.json").open("x") as f:
        json.dump(result,f,ensure_ascii=False,separators=(",",":"),allow_nan=False)
        f.write("\n")
    print(f"채점한 생성 조건 {summary['contexts']}개, 케이스별 기록 {summary['rows']}개, 직전 기준 대조 {reference_count}건")

if __name__ == "__main__":
    run(*map(Path,sys.argv[1:]))
