"""Counterfactual shortlist choices from one phone-frozen pension pool."""
from collections import Counter, defaultdict
from hashlib import sha256


NAMES = ("spread", "middle", "consensus", "novel", "half_swap")


def select_lists(record: dict, previous: list[dict]) -> dict[str, list[int]]:
    pool = record["pool"]
    order = record["order"]
    ranked = record["ranked"]
    if (len(pool) != 250 or len(set(pool)) != 250
            or any(len(n) != 6 or not n.isascii() or not n.isdigit() for n in pool)):
        raise ValueError("서로 다른 원본 여섯 자리 번호 250개가 필요합니다.")
    if (len(order) != 250 or set(order) != set(range(250))
            or len(ranked) != 50 or len(set(ranked)) != 50 or not set(ranked) <= set(order)):
        raise ValueError("원본 순위 또는 압축 인덱스가 올바르지 않습니다.")

    by_ending = defaultdict(list)
    group_positions = {}
    for index in order:
        group = by_ending[pool[index][-2:]]
        group_positions[index] = len(group)
        group.append(index)

    raw_votes, shortlist_votes = Counter(), Counter()
    for prior in previous:
        prior_pool = prior["pool"]
        raw_votes.update({n[-3:] for n in prior_pool})
        shortlist_votes.update({prior_pool[i][-3:] for i in prior["ranked"]})

    original_indices = set(ranked)
    result = {"baseline": list(ranked)}
    for policy in NAMES:
        if not previous and policy in ("consensus", "novel"):
            result[policy] = list(ranked)
            continue
        chosen, used, suffix_counts = [], set(), Counter()
        for seat, original in enumerate(ranked):
            ending = pool[original][-2:]
            group = by_ending[ending]
            available = [index for index in group if index not in used]
            if not available:
                raise ValueError(f"{record['run_id']} {policy} {seat}번 좌석의 끝 두 자리 후보가 없습니다.")
            if policy == "half_swap":
                index = original
                if seat >= 25:
                    outside = [i for i in available if i not in original_indices]
                    if outside:
                        prefix = f"{policy}|{record['run_id']}|{seat}|"
                        index = min(outside, key=lambda i: sha256((prefix + pool[i]).encode()).digest())
                    elif original not in available:
                        index = available[0]
            else:
                # min() keeps the first candidate in frozen raw rank order on remaining ties.
                def priority(i):
                    suffix = pool[i][-3:]
                    if policy == "spread":
                        score = suffix_counts[suffix]
                    elif policy == "middle":
                        score = abs(2 * group_positions[i] - (len(group) - 1))
                    elif policy == "consensus":
                        score = -raw_votes[suffix]
                    else:
                        score = shortlist_votes[suffix]
                    return score, i != original

                index = min(available, key=priority)
            chosen.append(index)
            used.add(index)
            suffix_counts[pool[index][-3:]] += 1
        if (len(chosen) != 50 or len(used) != 50 or not used <= set(order)
                or any(pool[i][-2:] != pool[j][-2:] for i, j in zip(chosen, ranked))):
            raise ValueError(f"{record['run_id']} {policy} 압축 후보의 수·중복·끝 두 자리 검증 실패")
        result[policy] = chosen
    return result
