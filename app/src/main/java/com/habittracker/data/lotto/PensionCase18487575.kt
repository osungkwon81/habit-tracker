package com.habittracker.data.lotto

import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import java.util.SplittableRandom
import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.min

// research/pension/pair-18296151-345/final-rules.json 의 H4. 이력 인덱스 0은 직전 회차다.
internal class PensionCase18487575(private val draws: List<PensionLotteryDrawEntity>) {
    private val round = draws.first().roundNo + 1
    private val history = IntArray(draws.size) { i ->
        val draw = draws[i]
        require(draw.roundNo == round - 1 - i && draw.winningNumber.length == 6 &&
            draw.winningNumber.all { it in '0'..'9' }) { "${round}회 생성에 필요한 연금 당첨 이력을 확인해 주세요." }
        draw.winningNumber.toInt()
    }
    private val past = history.toHashSet()
    private val four by lazy { generate() }
    private val adjustedFour by lazy {
        // 과거 적중 기록은 조정 전 18487575번의 네 세트로 계산한다.
        adjustForPurchase { offset -> PensionCase18487575(draws.subList(offset, draws.size)).generate() }
    }

    private fun adjustForPurchase(priorSets: (Int) -> IntArray) =
        PensionCase6170005370782(round, history).adjust(
            base = four,
            priorSets = priorSets,
            allowed = { slot, number -> fits(number, four.getOrNull(slot - 1), four.getOrNull(slot + 1)) },
        )

    // 939의 과거 E 발급도 동일한 원본을 참조한다.
    fun laboratoryBaseline(lookback: Int = 32): Array<IntArray> {
        val cases = mutableMapOf(0 to this)
        fun at(offset: Int) = cases.getOrPut(offset) { PensionCase18487575(draws.subList(offset, draws.size)) }
        return Array(min(lookback, round - 18) + 1) { offset ->
            at(offset).adjustForPurchase { age -> at(offset + age).four }
        }
    }
    private val Int.unit get() = this % 10
    private val Int.ten get() = this / 10 % 10
    private val Int.hundred get() = this / 100 % 10
    private val Int.thousand get() = this / 1000 % 10
    private val Int.second get() = this / 10000 % 10
    private val Int.first get() = this / 100000
    private fun mod(x: Int) = Math.floorMod(x, 10)
    private fun distance(x: Int, y: Int): Int = abs(x - y).let { min(it, 10 - it) }
    private fun differences(a: Int, b: Int): Int {
        var x = a
        var y = b
        var count = 0
        repeat(6) {
            if (x.unit != y.unit) count++
            x /= 10
            y /= 10
        }
        return count
    }

    private fun fits(number: Int, left: Int?, right: Int?) =
        number !in past && (left == null || left.unit < number.unit && differences(left, number) >= 3) &&
            (right == null || number.unit < right.unit && differences(number, right) >= 3)

    // 37과 100은 서로소이므로 끝 네 자리를 유지하면서 앞 두 자리 후보를 한 번씩 방문한다.
    private fun available(number: Int, left: Int?, right: Int?, excluded: Set<Int> = emptySet()): Int {
        for (step in 0 until 100) {
            val candidate = (number / 10000 + step * 37) % 100 * 10000 + number % 10000
            if (candidate !in excluded && fits(candidate, left, right)) return candidate
        }
        error("${round}회 끝 네 자리를 유지하면서 발급할 수 있는 번호가 없습니다.")
    }

    private fun repair(numbers: IntArray, order: IntArray = intArrayOf(0, 1, 2, 3)): IntArray {
        val fixed = arrayOfNulls<Int>(4)
        for (i in order) fixed[i] = available(numbers[i], fixed.getOrNull(i - 1), fixed.getOrNull(i + 1))
        return IntArray(4) { requireNotNull(fixed[it]) }
    }

    fun pair(start: Int, previous: String?, excluded: Set<String>, useCase6170005370782: Boolean = false): List<String> {
        require(start == 1 || start == 3)
        val numbers = if (useCase6170005370782) adjustedFour else four
        val blocked = excluded.mapTo(hashSetOf()) { it.toInt() }
        var left = if (start == 3) requireNotNull(previous).toInt() else null
        return (start - 1..start).map { i ->
            val value = available(numbers[i], left, null, blocked)
            left = value
            value.toString().padStart(6, '0')
        }
    }

    fun replacement(slot: Int, original: String, fixed: Map<Int, String>, excluded: Set<String>): String {
        require(slot in 1..4)
        val blocked = excluded.mapTo(hashSetOf()) { it.toInt() }
        blocked.add(original.toInt())
        val value = available(original.toInt(), fixed[slot - 1]?.toInt(), fixed[slot + 1]?.toInt(), blocked)
        return value.toString().padStart(6, '0')
    }

    private fun generate(): IntArray {
        val endings = PensionFourDigits(draws)
        val base = IntArray(4) { complete(endings.suffix(it + 1).toInt()) }
        val priority = prioritize(base)
        val placement = place(base, priority)
        val front = adjustFirst(placement, priority)
        val back = adjustLast(front, priority)
        return adjustSuffix(back, priority)
    }

    private enum class Adjustment {
        STANDARD, FREE_FRONT, FREE_BACK, FREE_SAME, FREE_ORDER,
        FRONT_LOW, FRONT_HIGH, BACK_LOW, BACK_HIGH, SUFFIX_LOW, SUFFIX_HIGH, KEEP_UNIT, KEEP_TEN;

        fun scale(cost: Int, low: Adjustment, high: Adjustment) = when (this) {
            low -> cost / 2
            high -> cost * 3 / 2
            else -> cost
        }
    }

    class LaboratorySignals(val initialTens: IntArray, val support: IntArray)

    // 8630005461497번은 원본의 십의 자리 후보와 실험 당시 31개 중간 결과의 끝 두 자리 빈도를 쓴다.
    fun laboratorySignals(): LaboratorySignals {
        val endings = PensionFourDigits(draws)
        val initialTens = IntArray(10)
        val support = IntArray(100)
        fun count(row: IntArray) = row.forEach { support[it % 100]++ }
        fun raw(digits: PensionFourDigits = endings, tens: Int = 3, hundreds: Int = 4, thousands: Int = 6) =
            IntArray(4) { complete(digits.suffix(it + 1, tens, hundreds, thousands).toInt()) }

        val base = raw()
        base.forEach { initialTens[it.unit] = endings.initialTensMask(it.unit) }
        val priority = prioritize(base)
        val placement = place(base, priority)
        val front = adjustFirst(placement, priority)
        val back = adjustLast(front, priority)
        listOf(base, priority, placement, front, back, four).forEach(::count)

        fun finish(row: IntArray, order: IntArray = prioritize(row), placed: IntArray = place(row, order)) {
            count(adjustSuffix(adjustLast(adjustFirst(placed, order), order), order))
        }
        finish(base, base)
        finish(base, priority, if (legal(base)) base else repair(base))
        count(adjustSuffix(adjustLast(placement, priority), priority))
        count(adjustSuffix(front, priority))
        count(back)

        for (width in intArrayOf(1, 2, 4, 5, 10)) finish(raw(tens = width))
        finish(raw(PensionFourDigits(draws, includePreviousUnit = true)))
        finish(raw(hundreds = 10))
        finish(raw(thousands = 10))
        for (variant in Adjustment.entries) {
            if (variant == Adjustment.STANDARD) continue
            val first = adjustFirst(placement, priority, variant)
            count(adjustSuffix(adjustLast(first, priority, variant), priority, variant))
        }
        return LaboratorySignals(initialTens, support)
    }

    private fun keys(seed: Long, inverse: Boolean): IntArray {
        val random = SplittableRandom(seed)
        val order = IntArray(10) { it }
        for (j in 9 downTo 1) {
            val other = random.nextInt(j + 1)
            val temp = order[j]
            order[j] = order[other]
            order[other] = temp
        }
        return if (inverse) IntArray(10).also { rank -> order.forEachIndexed { i, d -> rank[d] = i } } else order
    }

    private fun select(scores: Array<DoubleArray>, signs: IntArray, tie: IntArray): Int {
        val widths = intArrayOf(6, 4, 2, 1)
        var candidates = (0..9).toList()
        scores.forEachIndexed { i, row ->
            val mean = row.sum() / 10
            val scale = row.maxOf { abs(it - mean) }
            candidates = candidates.sortedByDescending { d ->
                val score = if (scale < 1e-10) 0 else Math.round((row[d] - mean) * 1024 / scale).toInt()
                signs[i] * score * 16 + tie[d]
            }.take(widths[i])
        }
        return candidates.single()
    }

    // A의 두 번째 자리 1392·5225·1402·5499와 첫 자리 937·2133·2814·1131.
    private fun complete(four: Int): Int {
        val n = min(156, history.size)
        val second = Array(4) { DoubleArray(10) }
        for (i in n - 1 downTo 0) {
            val x = history[i]
            val weight = 1.0 / (1 + (i + 1).toDouble() / n)
            if (i + 1 < n && mod(x.unit - history[i + 1].unit) == mod(four.unit - history[0].unit)) {
                second[0][x.second] += weight
            }
            if (i + 10 < min(n, 90)) {
                val a = mod(history[4].second - history[9].second)
                val b = mod(history[i + 5].second - history[i + 10].second)
                second[1][mod(x.second + history[4].second - history[i + 5].second)] += 1.0 / (1 + distance(a, b))
            }
            if (i + 7 < n && mod(x.unit - history[i + 7].unit) == mod(four.unit - history[6].unit)) {
                second[2][x.second] += weight
            }
            if (i + 8 < n) {
                val a = mod(history[i + 1].second - history[i + 8].hundred)
                val b = mod(history[0].second - history[7].hundred)
                second[3][mod(x.second + history[6].hundred - history[i + 7].hundred)] += 1.0 / (1 + distance(a, b))
            }
        }
        val fifthKeys = keys(180723005000L + 1009L * round + 37L * four, true)
        val five = select(second, intArrayOf(1, -1, 1, -1), fifthKeys) * 10000 + four
        val first = Array(4) { DoubleArray(10) }
        val decay = exp(-2.0 / min(n, 52))
        var weight = 1.0
        for (i in 0 until n) {
            val x = history[i]
            if (i + 5 < min(n, 16)) {
                first[0][mod(history[4].first + x.first - history[i + 5].first)] += 1.0 / (i + 2)
            }
            if (i < 52) {
                first[1][mod(x.first + five.thousand - x.thousand)] += weight
                weight *= decay
            }
            if (i + 14 < n) {
                val a = mod(history[i + 1].first - history[i + 14].thousand)
                val b = mod(history[0].first - history[13].thousand)
                first[2][mod(x.first + history[12].thousand - history[i + 13].thousand)] += 1.0 / (1 + distance(a, b))
            }
            if (i < 90 && distance(five.unit, x.unit) <= 1) first[3][x.first] += 1.0 / (i + 2)
        }
        val firstKeys = keys(20261218060001L + 1000003L * round + 37L * five, false)
        return select(first, intArrayOf(-1, -1, 1, -1), firstKeys) * 100000 + five
    }

    private fun pairs() = (0..2).flatMap { i -> (i + 1..3).map { j -> i to j } }

    private fun gap(digit: Int, window: Int): Int {
        val size = min(history.size, window)
        for (i in 0 until size) if (history[i].unit == digit) return i
        return size
    }

    // 18296151번에서 선택된 다섯 항목만 여섯 조합 간 정규화한다.
    private fun prioritize(base: IntArray): IntArray {
        val pairs = pairs()
        val rows = pairs.map { (i, j) ->
            val x = base[i]
            val y = base[j]
            var hits = 0
            var spread = 0
            for (k in 0 until min(63, history.size)) {
                val v = history[k]
                if (v % 100 == x % 100 || v % 100 == y % 100) hits++
                spread += distance(v.unit, x.unit) + distance(v.unit, y.unit)
            }
            intArrayOf(hits, 12 - differences(x, history[0]) - differences(y, history[0]), spread,
                abs(gap(x.unit, 52) - gap(y.unit, 52)), distance(x.unit, y.unit))
        }
        val weights = intArrayOf(-6, 4, -6, 3, 3)
        val scores = DoubleArray(pairs.size)
        for (k in weights.indices) {
            val mean = rows.sumOf { it[k] / 6.0 }
            val peak = rows.maxOf { abs(it[k] - mean) }
            if (peak >= 1e-10) for (i in rows.indices) {
                scores[i] += weights[k] * ((rows[i][k] - mean) / peak)
            }
        }
        val (i, j) = pairs[scores.indices.maxBy { scores[it] }]
        return (listOf(base[i], base[j]) + base.filterIndexed { index, _ -> index != i && index != j }).toIntArray()
    }

    private fun IntArray.priorityOf(x: Int): Int = indexOfFirst { it.unit == x.unit }.let { if (it < 0) 4 else it }

    // 1165500번. 뒤 두 세트를 놓을 수 있는 끝자리 조합 사이에서만 점수를 비교한다.
    private fun place(base: IntArray, priority: IntArray): IntArray {
        val pairs = pairs().filter { base[it.second].unit <= 7 }
        val rows = pairs.map { (i, j) ->
            val x = base[i]
            val y = base[j]
            val left = priority.priorityOf(x)
            val right = priority.priorityOf(y)
            val features = intArrayOf((if (left < 2) 1 else 0) + (if (right < 2) 1 else 0), j - 1,
                if (left == 1 || right == 1) 1 else 0, gap(x.unit, 32) + gap(y.unit, 32), 0, 0, 0, 0, 0, 0)
            val n63 = min(63, history.size)
            for (age in 0 until min(282, history.size)) {
                val v = history[age]
                if (v % 100 == x % 100 || v % 100 == y % 100) features[4]++
                val hit = when (v.unit) {
                    x.unit -> 1
                    y.unit -> -1
                    else -> 0
                }
                if (age < n63) {
                    features[5] += abs(hit) * (n63 - age)
                    features[7] += hit
                }
                if (age < 8) features[6] += distance(v.ten, x.ten) + distance(v.ten, y.ten)
                features[8] += hit
                features[9] += distance(v.unit, x.unit) + distance(v.unit, y.unit)
            }
            features[7] = abs(features[7])
            features[8] = abs(features[8])
            features
        }
        val weights = intArrayOf(6, -4, 5, 11, 12, 4, 12, -8, -10, -7)
        val scores = IntArray(rows.size)
        for (k in weights.indices) {
            val low = rows.minOf { it[k] }
            val span = (rows.maxOf { it[k] } - low).coerceAtLeast(1)
            for (i in rows.indices) scores[i] += weights[k] * ((rows[i][k] - low) * 100 / span)
        }
        val (i, j) = pairs[scores.indices.maxBy { scores[it] }]
        val out = mutableListOf(base[i], base[j])
        for (k in j + 1..3) out.add(base[k])
        for (digit in base[j].unit + 1..9) {
            if (out.size == 4) break
            if (priority.priorityOf(digit) == 4) out.add(base[out.size] / 10 * 10 + digit)
        }
        return repair(out.sortedBy { it.unit }.toIntArray(), intArrayOf(1, 0, 3, 2))
    }

    // H1 다음 단계는 실험의 C++ round와 같이 절반값을 0에서 먼 쪽으로 반올림한다.
    private fun IntArray.addFeature(raw: DoubleArray, weight: Int) {
        val mean = raw.sum() / raw.size
        val peak = raw.maxOf { abs(it - mean) }
        if (peak <= 1e-10) return
        for (i in indices) {
            val x = (raw[i] - mean) * 100 / peak
            this[i] += weight * (if (x < 0) x - 0.5 else x + 0.5).toInt()
        }
    }

    private data class Choice(val digit: Int, val margin: Int)

    private fun choose(scores: IntArray, original: Int, threshold: Int): Choice {
        var first = original
        var second = original
        for (d in 0..9) {
            if (scores[d] > scores[first]) {
                second = first
                first = d
            } else if (d != first && scores[d] > scores[second]) second = d
        }
        val margin = scores[first] - scores[original] + (scores[first] - scores[second]) * 3 / 2 - threshold
        return Choice(if (margin > 0) first else original, margin)
    }

    private fun legal(row: IntArray) = row.indices.all { i -> fits(row[i], row.getOrNull(i - 1), null) }

    // 7769126번. 우선순위 상위 두 끝자리는 보호한다.
    private fun adjustFirst(base: IntArray, priority: IntArray, variant: Adjustment = Adjustment.STANDARD): IntArray {
        val result = base.copyOf()
        for (slot in 0..1) {
            val x = base[slot]
            if (variant != Adjustment.FREE_FRONT && priority.priorityOf(x) < 2) continue
            val raw = Array(5) { DoubleArray(10) }
            val n63 = min(63, history.size)
            for (i in 0 until min(180, history.size)) {
                val v = history[i]
                val lag = history.getOrNull(i + 1)
                if (lag != null && i + 1 < 180 && lag.ten == history[0].ten) raw[0][v.ten]++
                if (i < n63) {
                    raw[1][v.ten] += (1 + exp(-3.0 * i / n63)) /
                        (1 + distance(v.unit, x.unit) + distance(v.hundred, x.hundred))
                }
                if (lag != null && i + 1 < 32 && lag.unit == history[0].unit) raw[2][v.ten]++
                if (lag != null && i + 1 < 90) {
                    val weight = if (lag.ten == history[0].ten) 2.0 else 1.0
                    if (v.unit == x.unit) raw[3][v.ten] += weight
                    if (v.hundred == x.hundred) raw[3][v.ten] += weight
                }
                if (i < 52) raw[4][mod(v.ten + v.unit - x.unit)]++
            }
            val scores = IntArray(10)
            intArrayOf(-4, 7, 1, -6, 7).forEachIndexed { i, weight -> scores.addFeature(raw[i], weight) }
            val cost = variant.scale(50 * (17 + 2 * slot), Adjustment.FRONT_LOW, Adjustment.FRONT_HIGH)
            val choice = choose(scores, x.ten, cost)
            result[slot] += (choice.digit - x.ten) * 10
        }
        if (legal(result)) return result
        val second = result[1]
        result[1] = base[1]
        if (legal(result)) return result
        result[0] = base[0]
        result[1] = second
        return if (legal(result)) result else base
    }

    // 149329번. 같은 거리라면 최신 구간이 우선이다.
    private fun similarScores(x: Int): IntArray {
        val scores = IntArray(10)
        if (history.size < 3) return scores
        val prev = history[0]
        val older = history[1]
        val cost = Array(5) { IntArray(history.size - 2) }
        for (i in cost[0].indices) {
            val actual = history[i]
            val a = history[i + 1]
            val b = history[i + 2]
            val lastGap = distance(x.unit, actual.unit)
            val prefix = distance(x.hundred, actual.hundred) + distance(x.thousand, actual.thousand)
            val du = distance(prev.unit, a.unit)
            val dt = distance(prev.ten, a.ten)
            val du2 = distance(older.unit, b.unit)
            val dt2 = distance(older.ten, b.ten)
            var trend = 0
            var near = 0
            for (scale in intArrayOf(1, 10, 100, 1000)) {
                val p = (prev / scale).unit
                val q = (a / scale).unit
                trend += distance(mod(p - (older / scale).unit), mod(q - (b / scale).unit))
                near += distance(p, q)
            }
            cost[0][i] = du + dt + near + prefix
            cost[1][i] = 2 * lastGap + prefix + du + dt + du2 + dt2
            cost[2][i] = 2 * dt + dt2 + prefix + near
            cost[3][i] = 2 * trend + near + lastGap
            cost[4][i] = 2 * (du + dt) + du2 + dt2
        }
        val sizes = intArrayOf(2, 4, 20, 32, 2)
        val weights = intArrayOf(5, 6, 6, 6, -1)
        for (j in cost.indices) {
            val raw = DoubleArray(10)
            val closest = cost[j].indices.sortedBy { cost[j][it] }.take(sizes[j])
            for (i in closest) {
                val offset = when (j) {
                    1 -> x.unit - history[i].unit
                    4 -> prev.ten - history[i + 1].ten
                    else -> prev.unit - history[i + 1].unit
                }
                raw[mod(history[i].ten + offset)] += 1.0 / (1.0 + 0.12 * cost[j][i])
            }
            scores.addFeature(raw, weights[j])
        }
        return scores
    }

    private fun adjustLast(base: IntArray, priority: IntArray, variant: Adjustment = Adjustment.STANDARD): IntArray {
        val choices = (2..3).map { slot ->
            val x = base[slot]
            val protection = if (variant != Adjustment.FREE_BACK && priority.priorityOf(x) < 2) 10 else 0
            val cost = variant.scale(40 * (9 + protection - 2 * (slot - 2)), Adjustment.BACK_LOW, Adjustment.BACK_HIGH)
            choose(similarScores(x), x.ten, cost)
        }
        val pick = if (choices[0].margin >= choices[1].margin) 0 else 1
        val slot = pick + 2
        val result = base.copyOf()
        result[slot] += (choices[pick].digit - base[slot].ten) * 10
        return if (legal(result)) result else repair(result)
    }

    private fun suffixScores(): IntArray {
        val raw = Array(5) { DoubleArray(100) }
        val units = IntArray(10)
        val tens = IntArray(10)
        val recent = IntArray(10)
        val gaps = IntArray(10) { min(16, history.size) }
        val n90 = min(90, history.size)
        val n63 = min(63, history.size)
        val last = history[0] % 100
        for (i in 0 until min(252, history.size)) {
            val v = history[i] % 100
            if (i + 1 < min(252, history.size)) {
                val older = history[i + 1] % 100
                if (i + 1 < 24) {
                    raw[0][v] += 1.0 / (1 + distance(last.unit, older.unit) + distance(last.ten, older.ten))
                }
                raw[2][Math.floorMod(v + last - older, 100)]++
            }
            if (i < n90) {
                units[v.unit]++
                tens[v.ten]++
                raw[1][v]++
            }
            if (i < n63) recent[v.unit] += if (i < n63 / 3) 2 else -1
            if (i < 16) gaps[v.unit] = min(gaps[v.unit], i)
        }
        for (y in 0..99) {
            raw[1][y] -= units[y.unit] * tens[y.ten].toDouble() / n90
            raw[3][y] = recent[y.unit].toDouble()
            raw[4][y] = gaps[y.unit].toDouble()
        }
        val scores = IntArray(100)
        intArrayOf(5, -4, -5, 3, 5).forEachIndexed { i, w -> scores.addFeature(raw[i], w) }
        return scores
    }

    // 18487575번은 네 번째 번호만 교체 대상으로 삼고 뒤 두 번호를 다시 정렬한다.
    private fun adjustSuffix(base: IntArray, priority: IntArray, variant: Adjustment = Adjustment.STANDARD): IntArray {
        val scores = suffixScores()
        val old = base[3] % 100
        val rank = priority.priorityOf(old)
        val protection = if (variant != Adjustment.FREE_ORDER && rank < 2) 5 else 0
        val same = if (variant != Adjustment.FREE_SAME && rank < 4 && old == priority[rank] % 100) 7 else 0
        val cost = variant.scale(40 * (7 + protection + same), Adjustment.SUFFIX_LOW, Adjustment.SUFFIX_HIGH)
        var best = 0
        var chosen = old
        for (unit in base[1].unit + 1..9) {
            if (unit == base[2].unit) continue
            if (variant == Adjustment.KEEP_UNIT && unit != old.unit) continue
            if (variant == Adjustment.KEEP_TEN && unit == old.unit) continue
            for (ten in 0..9) {
                val y = ten * 10 + unit
                if (y == old || (variant == Adjustment.KEEP_TEN && ten != old.ten)) continue
                val value = scores[y] - scores[old] - cost + (if (unit != old.unit) 40 else 0)
                if (value > best) {
                    best = value
                    chosen = y
                }
            }
        }
        if (chosen == old) return base
        val index = priority.priorityOf(chosen)
        val donor = if (index < 4 && chosen.unit != old.unit) priority[index] else base[3]
        val result = base.copyOf()
        val replacement = donor / 100 * 100 + chosen
        if (result[2].unit > replacement.unit) {
            result[3] = result[2]
            result[2] = replacement
        } else result[3] = replacement
        return if (legal(result)) result else repair(result)
    }
}
