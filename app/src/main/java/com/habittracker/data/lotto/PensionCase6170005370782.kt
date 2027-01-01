package com.habittracker.data.lotto

import kotlin.math.abs
import kotlin.math.min

// 6170005370782번 고정 설정. history[0]은 직전 회차이며 조정은 최초 네 번호에 한 번만 적용한다.
internal class PensionCase6170005370782(private val round: Int, private val history: IntArray) {
    private val weights = intArrayOf(-2, 3, -10, 1, 7)
    private val slotBias = intArrayOf(-1, -171, -137, -57)

    fun laboratoryExclusion(): Int = ExclusionScores(round, history).excludedSuffix()

    fun adjust(
        base: IntArray,
        priorSets: (Int) -> IntArray,
        allowed: (Int, Int) -> Boolean,
    ): IntArray {
        require(history.size >= 17) { "번호 생성을 위해 당첨번호가 17회 이상 필요합니다." }
        val primary = features(52, 156, 6, 32, 12)
        val alternate = features(32, 12, 281, 52, 156)
        val penalty = ExclusionScores(round, history).penalties()
        val risk = slotScores(base, priorSets, penalty)
        val scores = IntArray(100) { suffix ->
            val a = weights.indices.sumOf { weights[it] * primary[it][suffix] }
            val b = weights.indices.sumOf { weights[it] * alternate[it][suffix] }
            val tie = (mix(1_327_129L * round + 9_206L + 977L * suffix) % 101uL).toInt()
            (3 * a + b) / 4 - abs(a - b) / 5 - penalty[suffix] + 4 * tie
        }
        var bestGain = Int.MIN_VALUE
        var bestSlot = -1
        var replacement = 0
        for (slot in base.indices) {
            val old = base[slot] % 100
            var best = Int.MIN_VALUE
            var runner = Int.MIN_VALUE
            var choice = -1
            for (ten in 0..9) {
                val suffix = ten * 10 + old % 10
                if (suffix == old || !allowed(slot, base[slot] - old + suffix)) continue
                val score = scores[suffix] + spread(base, slot, suffix)
                if (score > best) {
                    runner = best
                    best = score
                    choice = suffix
                } else if (score > runner) runner = score
            }
            if (runner == Int.MIN_VALUE || best - runner < 51) continue
            if (weights.indices.none { weights[it] * (primary[it][choice] - primary[it][old]) > 0 }) continue
            val gain = best - scores[old] - spread(base, slot, old) + risk[slot]
            if (gain >= 1_017 && gain > bestGain) {
                bestGain = gain
                bestSlot = slot
                replacement = base[slot] - old + choice
            }
        }
        return if (bestSlot < 0) base else base.copyOf().also { it[bestSlot] = replacement }
    }

    // 00~99 전체에서 같은 척도로 바꾼 후, 실제로 교체 가능한 십의 자리만 비교한다.
    private fun features(pairWindow: Int, long: Int, short: Int, unitWindow: Int, last: Int): Array<IntArray> {
        fun frequency(window: Int): IntArray {
            val counts = IntArray(100)
            for (i in 0 until min(window, history.size)) counts[history[i] % 100]++
            return normalize(counts)
        }
        val n = min(pairWindow, history.size)
        val pairs = IntArray(100)
        val tens = IntArray(10)
        val units = IntArray(10)
        for (i in 0 until n) {
            val suffix = history[i] % 100
            pairs[suffix]++
            tens[suffix / 10]++
            units[suffix % 10]++
        }
        val association = IntArray(100) { pairs[it] * n - tens[it / 10] * units[it % 10] }
        val unitCounts = IntArray(10)
        for (i in 0 until min(unitWindow, history.size)) unitCounts[history[i] % 10]++
        return arrayOf(normalize(association), frequency(long), frequency(short),
            normalize(IntArray(100) { unitCounts[it % 10] }), frequency(last))
    }

    private fun slotScores(base: IntArray, priorSets: (Int) -> IntArray, penalty: IntArray): IntArray {
        val n = min(32, history.size - 17)
        val recent = min(n, 12)
        val score = IntArray(4)
        val aligned = IntArray(4)
        for (offset in 1..n) {
            val issued = priorSets(offset)
            val actual = history[offset - 1]
            for (j in base.indices) {
                var x = issued[j]
                var y = actual
                if (x % 10 == y % 10) score[j] -= 15
                if (x % 100 == y % 100) score[j] -= 13
                if (x / 10 % 10 == y / 10 % 10) score[j] += 6
                repeat(6) {
                    if (x % 10 == y % 10) {
                        score[j] -= 4
                        if (offset <= recent) aligned[j]++
                    }
                    x /= 10
                    y /= 10
                }
            }
        }
        return IntArray(4) { j ->
            val suffix = base[j] % 100
            val repeats = base.count { it / 10 % 10 == suffix / 10 } - 1
            score[j] * 125 / (n + 4) + aligned[j] * 12 * 85 / (recent + 4) +
                slotBias[j] + 12 * repeats + penalty[suffix] * 2 / 3
        }
    }

    private fun spread(base: IntArray, slot: Int, suffix: Int): Int {
        var score = 0
        for (j in base.indices) {
            if (j == slot) continue
            val other = base[j] % 100
            if (suffix / 10 == other / 10) score -= 137
            score += 17 * min(5, distance(suffix / 10, other / 10) + distance(suffix % 10, other % 10))
        }
        return score
    }
}

private fun distance(a: Int, b: Int): Int = abs(a - b).let { min(it, 10 - it) }

private fun normalize(raw: IntArray): IntArray {
    val low = raw.min()
    val span = (raw.max() - low).coerceAtLeast(1)
    return IntArray(raw.size) { ((raw[it] - low) * 100L / span).toInt() }
}

private fun mix(seed: Long): ULong {
    var z = seed.toULong() + 0x9e3779b97f4a7c15uL
    z = (z xor (z shr 30)) * 0xbf58476d1ce4e5b9uL
    z = (z xor (z shr 27)) * 0x94d049bb133111ebuL
    return z xor (z shr 31)
}

// 7170000000002번 중 끝 두 자리의 규칙만 사용한다. 일치해도 제외하지 않고 감점한다.
private class ExclusionScores(private val round: Int, history: IntArray) {
    private val rows = Array(history.size) { i ->
        var x = history[i]
        IntArray(6).also { digits ->
            for (j in 5 downTo 0) {
                digits[j] = x % 10
                x /= 10
            }
        }
    }

    private enum class Rule(val position: Int, val window: Int) {
        TENS_VOTE(4, 16), TENS_SELECT(4, 78), UNIT_VOTE(5, 208), UNIT_SELECT(5, 32),
    }

    private class Ranking(raw: IntArray, start: Int) {
        val scores = normalize(raw)
        val first: Int
        val second: Int

        init {
            var a = -1
            var b = -1
            for (i in 0..9) {
                val digit = (start + i) % 10
                if (a < 0 || raw[digit] > raw[a]) {
                    b = a
                    a = digit
                } else if (b < 0 || raw[digit] > raw[b]) b = digit
            }
            first = a
            second = b
        }
    }

    // 실험 2는 감점 강도와 무관하게 현재의 두 제외 숫자만 사용한다.
    fun excludedSuffix(): Int {
        val pool = Array(min(rows.size, 53)) { rankings(it, Rule.TENS_SELECT) }
        return tensAt(0, pool) * 10 + unitAtCurrentRound()
    }

    fun penalties(): IntArray {
        val n = min(156, rows.size - 17)
        // 십의 자리 감점 강도에는 18회부터 각 회차 직전 자료로 계산한 오차만 반영한다.
        val pool = Array(min(rows.size, n + 53)) { rankings(it, Rule.TENS_SELECT) }
        val tens = tensAt(0, pool)
        var misses = 0
        for (offset in 1..n) {
            if (tensAt(offset, pool) == rows[offset - 1][4]) misses++
        }
        val strength = 614 * (1 + (120 - (misses + 1) * 650 / (n + 10)).coerceAtLeast(0)) / 85
        val unit = unitAtCurrentRound()
        return IntArray(100) { suffix ->
            val sameTen = suffix / 10 == tens
            val sameUnit = suffix % 10 == unit
            (if (sameTen) strength else 0) + (if (sameUnit) 102 else 0) + (if (sameTen && sameUnit) 130 else 0)
        }
    }

    private fun errors(pool: Array<Array<Ranking>>, offset: Int, position: Int, window: Int): IntArray {
        val n = min(window, pool.lastIndex - offset)
        return IntArray(8) { rule ->
            var misses = 0
            for (age in 1..n) {
                if (pool[offset + age][rule].first == rows[offset + age - 1][position]) misses++
            }
            min(255, (misses + 1) * 500 / (n + 10))
        }
    }

    // 십의 자리 4140265433750번. 16회 투표, 24회 유사 이력, 78회 규칙을 결합한다.
    private fun tensAt(offset: Int, pool: Array<Array<Ranking>>): Int {
        val votes = IntArray(10)
        for (rank in rankings(offset, Rule.TENS_VOTE)) {
            val weight = 10 + rank.scores[rank.first] - rank.scores[rank.second]
            votes[rank.first] += 100 * weight
            votes[rank.second] += 40 * weight
        }
        val ballot = Ranking(votes, (rows[offset][4] + 5) % 10)
        val similar = IntArray(10)
        for (i in offset until min(offset + 24, rows.lastIndex)) {
            var distance = 1
            for (p in 0..5) distance += abs(rows[offset][p] - rows[i + 1][p])
            similar[rows[i][4]] -= 10_000 / (distance * distance)
        }
        val comparison = normalize(similar)
        val costs = errors(pool, offset, 4, 52)
        val selected = pool[offset][costs.indices.minBy { costs[it] }].scores
        val key = mix(232_859_214L + (round - offset) * 1_030_231L + 4 * 7_867L)
        return choose(ballot.first + 94, key, 14) { d ->
            9 * ballot.scores[d] - 4 * comparison[d] + 13 * selected[d]
        }
    }

    // 일의 자리 4090205491408번. 208회 투표와 32회 규칙의 과거 오차 구간이 서로 다르다.
    private fun unitAtCurrentRound(): Int {
        val pool = Array(min(rows.size, 346)) { rankings(it, Rule.UNIT_VOTE) }
        val costs = errors(pool, 0, 5, 345)
        val votes = IntArray(10)
        for (i in costs.indices) votes[pool[0][i].first] += 100 * (101 - costs[i]).coerceAtLeast(1)
        val ballot = Ranking(votes, (rows[0][5] + 6) % 10)
        val recent = Array(min(rows.size, 33)) { rankings(it, Rule.UNIT_SELECT) }
        val recentCosts = errors(recent, 0, 5, 32)
        val selected = recent[0][recentCosts.indices.minBy { recentCosts[it] }].scores
        val transitions = IntArray(10)
        val n = min(78, rows.size)
        for (i in 0 until min(n, rows.lastIndex)) {
            if (rows[i + 1][5] == rows[0][5]) transitions[rows[i][5]] -= n - i
        }
        val comparison = normalize(transitions)
        val key = mix(218_949_209L + round * 1_030_231L + 5 * 7_867L)
        return choose(ballot.first + 48, key, 18) { d ->
            9 * ballot.scores[d] + 9 * selected[d] + 15 * comparison[d]
        }
    }

    private inline fun choose(start: Int, key: ULong, weight: Int, score: (Int) -> Int): Int {
        var best = -1
        var value = Int.MIN_VALUE
        for (i in 0..9) {
            val d = (start + i) % 10
            val candidate = score(d) + ((key shr (6 * d)) and 63uL).toInt() * weight
            if (candidate > value) {
                value = candidate
                best = d
            }
        }
        return best
    }

    private fun rankings(offset: Int, rule: Rule): Array<Ranking> {
        val p = rule.position
        val left = p - 1
        val right = (p + 1) % 6
        val last = rows[offset]
        val n = min(rule.window, rows.size - offset)
        val fresh = (n / 4).coerceAtLeast(1)
        val nearGap = (n / 8).coerceIn(2, 12)
        val first = IntArray(10)
        val oldest = IntArray(10)
        val count = IntArray(10)
        val recent = IntArray(10)
        val close = IntArray(10)
        val sum = IntArray(10)
        val raw = Array(8) { IntArray(10) }
        for (age in 1..n) {
            val i = offset + age - 1
            val number = rows[i]
            val d = number[p]
            val weight = n + 1 - age
            if (first[d] == 0) first[d] = age else if (age - oldest[d] <= nearGap) close[d]++
            oldest[d] = age
            count[d]++
            if (age <= fresh) recent[d]++
            sum[d] += weight
            when (rule) {
                Rule.TENS_VOTE -> {
                    if (age <= 2 || age == n) raw[0][d]++
                    raw[1][d] += if (age <= fresh) 4 else 1
                }
                Rule.UNIT_SELECT -> {
                    if (age == 1) raw[0][d]++
                    raw[1][d]++
                }
                Rule.TENS_SELECT, Rule.UNIT_VOTE -> {
                    raw[0][d] += if (age == n) 3 else if (age == 1) 1 else 0
                    raw[1][d] += weight * weight
                    if (number[left] == last[left]) raw[6][d] -= n + weight
                    if (number[right] == last[right]) raw[6][d] -= n + weight
                }
            }
            val previous = rows.getOrNull(i + 1) ?: continue
            val same = previous[p] == last[p]
            val sameLeft = previous[left] == last[left]
            val sameRight = previous[right] == last[right]
            when (rule) {
                Rule.TENS_VOTE -> {
                    if (abs(previous[p] - last[p]) <= 1) raw[5][d] -= if (same) 3 * weight else weight
                    if (sameRight) raw[6][d] -= if (same) 2 else 1
                    var dist = 1
                    for (j in 0..5) dist += distance(previous[j], last[j])
                    raw[7][d] -= (if (same) 20_000 else 10_000) / (dist * dist)
                }
                Rule.UNIT_SELECT -> {
                    if (same) raw[5][d]--
                    if (sameLeft) raw[6][d] -= weight
                    val matches = (0..5).count { previous[it] == last[it] }
                    raw[7][d] -= 1 shl (2 * matches)
                }
                Rule.TENS_SELECT, Rule.UNIT_VOTE -> {
                    if (same) raw[5][d] -= 2 + (if (sameLeft) 1 else 0) + (if (sameRight) 1 else 0)
                    val matches = (0..5).count { previous[it] == last[it] }
                    raw[7][d] -= (1 + matches * matches) * (weight + n)
                }
            }
        }
        for (d in 0..9) {
            val age = if (first[d] == 0) n + 1 else first[d]
            when (rule) {
                Rule.TENS_VOTE -> {
                    raw[2][d] = first[d]
                    if (count[d] >= 2) raw[3][d] = 10_000 * count[d] / oldest[d]
                    raw[4][d] = if (recent[d] > 0) -recent[d] else count[d]
                }
                Rule.UNIT_SELECT -> {
                    raw[2][d] = age
                    if (count[d] >= 2) raw[3][d] = 10_000 * (count[d] - 1) / (oldest[d] - first[d])
                    raw[4][d] = count[d] * fresh - recent[d] * n
                }
                Rule.TENS_SELECT, Rule.UNIT_VOTE -> {
                    raw[2][d] = age * (n + 1) / (count[d] + 1)
                    if (count[d] >= 2) raw[3][d] = close[d] * 1_000 / count[d]
                    raw[4][d] = count[d] * (n + 1) - 2 * sum[d]
                }
            }
        }
        return Array(8) { Ranking(raw[it], (last[p] + p + 1) % 10) }
    }
}
