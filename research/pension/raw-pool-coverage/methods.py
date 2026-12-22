"""Build fixed-size six-digit pools from each run's chronological eligible proposals."""
from collections import Counter


SIZE = 250
NAMES = ("baseline", "cap_two", "min225", "extra25", "extra50", "distinct250")


def result(numbers, attempts, target_met, fallback_count=0):
    if numbers and (len(numbers) != SIZE or len(set(numbers)) != SIZE):
        raise ValueError("완성한 원본에는 서로 다른 6자리 번호 250개가 필요합니다.")
    return {"numbers": numbers, "attempts": attempts, "fallback_count": fallback_count,
            "target_met": target_met}


def cap_two(eligible, limit):
    counts = Counter()
    accepted, deferred = [], []
    for attempt, number in eligible:
        suffix = number[-3:]
        if counts[suffix] >= 2:
            deferred.append(number)
        else:
            counts[suffix] += 1
            accepted.append(number)
            if len(accepted) == SIZE:
                return result(accepted, attempt, True)
    missing = SIZE - len(accepted)
    return result(accepted + deferred[:missing], limit, False, missing)


def cover_suffixes(eligible, baseline, target, limit):
    numbers = baseline.copy()
    counts = Counter(n[-3:] for n in numbers)
    if len(counts) >= target:
        return result(numbers, eligible[SIZE - 1][0], True)
    # A new suffix always has count one. Once a slot becomes unique it stays unique.
    slot = SIZE - 1
    for i in range(SIZE, len(eligible)):
        attempt, number = eligible[i]
        if attempt > limit:
            break
        suffix = number[-3:]
        if suffix in counts:
            continue
        while counts[numbers[slot][-3:]] == 1:
            slot -= 1
        counts[numbers[slot][-3:]] -= 1
        numbers[slot] = number
        counts[suffix] = 1
        if len(counts) == target:
            return result(numbers, attempt, True)
    return result(numbers, limit, False)


def policies(stream: list[tuple[int, str]], max_attempts=20000):
    if type(max_attempts) is not int or not 1 <= max_attempts <= 20000:
        raise ValueError("생성 시도 한도는 1~20,000이어야 합니다.")
    eligible = []
    seen = set()
    last = 0
    for attempt, number in stream:
        if type(attempt) is not int or not last < attempt <= 20000:
            raise ValueError("시도 번호는 1~20,000 범위에서 엄격하게 증가해야 합니다.")
        if (not isinstance(number, str) or len(number) != 6 or not number.isascii()
                or not number.isdecimal() or number in seen):
            raise ValueError("유효 후보는 중복 없는 6자리 숫자 문자열이어야 합니다.")
        last = attempt
        seen.add(number)
        if attempt <= max_attempts:
            eligible.append((attempt, number))
    if len(eligible) < SIZE:
        return {name: result([], max_attempts, False) for name in NAMES}

    baseline = [number for _, number in eligible[:SIZE]]
    base_attempts = eligible[SIZE - 1][0]
    output = {"baseline": result(baseline, base_attempts, True),
              "cap_two": cap_two(eligible, max_attempts)}
    design = (("min225", 225, max_attempts),
              ("extra25", SIZE, min(max_attempts, (base_attempts * 5 + 3) // 4)),
              ("extra50", SIZE, min(max_attempts, (base_attempts * 3 + 1) // 2)),
              ("distinct250", SIZE, max_attempts))
    original_suffixes = {n[-3:] for n in baseline}
    for name, target, limit in design:
        arm = cover_suffixes(eligible, baseline, target, limit)
        if not original_suffixes <= {n[-3:] for n in arm["numbers"]}:
            raise ValueError(f"{name}의 교체로 기존 끝 세 자리가 사라졌습니다.")
        output[name] = arm
    return output
