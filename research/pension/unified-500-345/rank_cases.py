"""Prespecified shortlisting and chronological selection. No access to fresh outcomes."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
GOALS = ["동시 당첨 우선", "6등 이상 우선", "당첨 빈도 우선"]
REFERENCE = {-1: "현재", -2: "통합·기존 발급", -3: "끝 두 자리 균등·한 쌍", -4: "균등 무작위"}
RAW = ["중복 형태 배분", "균등 추출", "끝 두 자리 5개씩", "끝 한 자리 50개씩",
       "앞 두 자리 5개씩", "최근 출현 자리 선호", "최근 미출현 자리 선호", "끝 두 자리 156회 다빈도",
       "등간격 앞 네 자리와 끝 두 자리 순환", "끝 세 자리 분산", "끝 두 자리 78회 저빈도", "직전 끝자리 이후 분포"]
SHORT = ["끝자리별 앞 두 자리 분산", "균등 추출", "끝 두 자리 분산", "끝 세 자리 분산", "156회 다빈도",
         "78회 저빈도", "26회 대비 78회 흐름", "미출현 한 자리와 앞 두 자리 저빈도", "자리별 누적·최근 빈도",
         "앞 두 자리 분산", "끝 세 자리와 앞 두 자리 저빈도", "직전 끝자리 이후 분포"]
END = ["균등", "경과 기간", "156회 다빈도", "26회 다빈도", "26회 저빈도", "26회 대비 78회 흐름",
       "직전 끝자리 이후 다빈도", "긴 미출현 선호", "짧은 미출현 선호", "16회 다빈도", "직전 끝자리 이후 저빈도", "빈도와 기간 혼합"]
TAIL = ["균등", "78회 다빈도", "156회 다빈도", "26회 다빈도", "최근 흐름", "78회 저빈도", "미출현 기간",
        "십의 자리 빈도", "직전 끝자리 이후 십의 자리", "최근 16회 십의 자리", "26·156회 혼합", "156회 중간 빈도"]
PAIR = ["모두 다르게", "두 번째에서 한 쌍", "세 번째에서 한 쌍", "네 번째에서 한 쌍",
        "네 번째에서 오래 쉰 끝자리 한 쌍 선호", "절반은 세 번째에서 한 쌍", "75%는 네 번째에서 한 쌍", "한 쌍 한도 내 자유"]
INSIDE = ["추가 조건 없음", "십의 자리 분산", "끝 세 자리 저빈도", "중복 유형 분산",
          "앞 두 자리 다빈도", "미출현 자리 선호", "최근 출현 자리 선호", "앞 한 자리 분산"]
SCHEDULE = ["네 세트 공통", "둘째·넷째 끝자리 균등", "첫째·둘째 끝 두 자리 78회 기준"]
FIELDS = ["seventh", "sixth", "first", "multi", "any", "pairs", "failed"]


def sha(path):
    return hashlib.sha256((HERE / path).read_bytes()).hexdigest()


def describe(key):
    if key < 0:
        return dict(id=key, name=REFERENCE[key])
    v = key - 1
    return dict(id=key, raw=RAW[v // 27648 // 12], compression=SHORT[v // 27648 % 12],
                ending=END[v % 12], tail=TAIL[v // 12 % 12], pairing=PAIR[v // 144 % 8],
                preference=INSIDE[v // 1152 % 8], schedule=SCHEDULE[v // 9216 % 3])


def ranks(row, base):
    seventh, sixth, first, multi, any_hit, pairs, failed = row
    assert not failed and any_hit + multi == seventh + sixth and first <= sixth
    if sixth >= base[1]:
        simultaneous = (1, multi, sixth, any_hit)
    else:
        simultaneous = (0, sixth, multi, any_hit)
    return (simultaneous, (sixth, multi, seventh + sixth), (any_hit, sixth, multi))


def read_row(line):
    columns = line.split()
    return int(columns[0]), tuple(map(int, columns[1:8]))


def shortlist():
    import heapq
    controls = {}
    best = defaultdict(list)
    family = defaultdict(Counter)
    front = {}
    with gzip.open(HERE / "search.log.gz", "rt") as source:
        for line in source:
            key, row = read_row(line)
            if key < 0:
                controls[key] = row
                continue
            raw = (key - 1) // 27648 // 12
            compression = (key - 1) // 27648 % 12
            stat = family[raw, compression]
            if row[-1]:
                stat["failed_cases"] += 1
                stat["failed_batches"] += row[-1]
                continue
            stat["unique"] += 1
            stat["more_multi_not_less_sixth"] += int(row[3] > controls[-1][3] and row[1] >= controls[-1][1])
            stat["any_first"] += int(row[2] > 0)
            for i, rank in enumerate(ranks(row, controls[-1])):
                group = best[raw, i]
                value = (rank, -key, row)
                if len(group) < 3:
                    heapq.heappush(group, value)
                else:
                    heapq.heappushpop(group, value)
    for group in best.values():
        for rank, key, row in group:
            front[-key] = row
    n, good, failed, duplicates, seconds = (HERE / "discovery.txt").read_text().split()
    total = sum(family.values(), Counter())
    assert int(good) == total["unique"] and int(failed) == total["failed_cases"]
    assert int(n) == int(good) + int(failed) + int(duplicates) and len(family) == 144
    output = dict(tried=int(n), duplicates=int(duplicates), totals=total, seconds=float(seconds),
                  groups=[dict(raw=RAW[r], compression=SHORT[c], **info) for (r, c), info in sorted(family.items())],
                  panels={key:dict(zip(FIELDS, row)) for key, row in (controls | front).items()},
                  searchHash=sha("search.log.gz"))
    with (HERE / "screen.json").open("x") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    with (HERE / "candidates.txt").open("x") as f:
        f.writelines(f"{key}\n" for key in [*controls, *sorted(front)])
    print("discovery", n, total, "shortlisted", len(front), flush=True)


def lock():
    table = dict(read_row(line) for line in (HERE / "selection.txt").read_text().splitlines())
    assert list(table) == list(map(int, (HERE / "candidates.txt").read_text().splitlines()))
    controls = {key:row for key, row in table.items() if key < 0}
    assert all(row[-1] == 0 for row in controls.values())
    valid = {key:row for key, row in table.items() if key > 0 and row[-1] == 0}
    assert valid
    goals = {}
    for index, goal in enumerate(GOALS):
        goals[goal] = max(valid, key=lambda key: (ranks(valid[key], controls[-1])[index], -key))
    ids = list(dict.fromkeys([*controls, *goals.values()]))
    with (HERE / "finalists.txt").open("x") as f:
        f.writelines(f"{key}\n" for key in ids)
    evidence = ["plan.json", "prepare.py", "history.txt", "reference.json", "Compare.java", "PensionPool.java",
                "Evaluate.java", "rank_cases.py", "screen.json", "selection.txt", "finalists.txt"]
    report = dict(goals=goals, fallback=valid[goals[GOALS[0]]][1] < controls[-1][1], methods=[describe(k) for k in ids],
                  selected={k:dict(zip(FIELDS, table[k])) for k in ids}, valid=len(valid),
                  failed=len(table)-len(controls)-len(valid), hashes={name:sha(name) for name in evidence})
    with (HERE / "locked.json").open("x") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("selection completed", len(valid), goals, "fallback", report["fallback"], flush=True)


if __name__ == "__main__":
    {"shortlist":shortlist, "lock":lock}[sys.argv[1]]()
