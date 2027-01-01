package com.habittracker.data.lotto

import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import java.util.SplittableRandom
import kotlin.math.abs
import kotlin.math.min

internal enum class PensionLabMethod(val id: String, val label: String, val description: String) {
    MOVEMENT("9390000818969", "실험 1", "자리 이동"),
    UNUSED_TEN("T04", "실험 2", "미사용 십의 자리"),
    TENS("8630005461497", "실험 1", "십의 자리"),
    EXCLUSION("8700002304117", "실험 2", "조건부 제외"),
    UNIFORM("uniform", "무작위", "균등"),
    PORTFOLIO("310138435241", "실험 1", "기존 보완"),
    RANK("820004447280", "실험 2", "자리별"),
}

internal enum class PensionLabVersion(val number: Int, first: PensionLabMethod, second: PensionLabMethod) {
    PREVIOUS(1, PensionLabMethod.PORTFOLIO, PensionLabMethod.RANK),
    SECOND(2, PensionLabMethod.TENS, PensionLabMethod.EXCLUSION),
    CURRENT(3, PensionLabMethod.MOVEMENT, PensionLabMethod.UNUSED_TEN);

    val visible = listOf(first, second)
    val methods = visible + PensionLabMethod.UNIFORM
}

internal class PensionLaboratoryNumbers(private val draws: List<PensionLotteryDrawEntity>) {
    private val round = draws.size + 1
    private val history = IntArray(draws.size) { i ->
        val draw = draws[i]
        require(draw.roundNo == round - 1 - i && draw.winningNumber.length == 6 &&
            draw.winningNumber.all { it in '0'..'9' })
        draw.winningNumber.toInt()
    }
    private val past = history.toHashSet()
    private val uniformSeed = mix(2026122099L + 1000003L * round)

    init {
        require(round >= 18)
    }

    // 2026-12-26 고정 설정에서 실제로 사용한 계수만 보존한다. 두 방법 모두 같은 네 세트에서 시작한다.
    private class Rule(
        val method: PensionLabMethod,
        val windows: List<Int>,
        val weights: List<Int>,
        val accuracy: List<Int>,
        val recent: List<Int>,
        val bias: List<Int>,
        val repeatedTen: Int,
        val spread: Int,
        val seed: Long,
        val tieWeight: Int,
        val margin: Int,
        val threshold: Int,
    ) {
        val tensOnly = method == PensionLabMethod.TENS
        fun settings() = mapOf(
            "windows" to windows, "weights" to weights, "accuracy" to accuracy, "recent" to recent,
            "bias" to bias, "repeatedTen" to repeatedTen, "spread" to spread, "seed" to seed.toString(),
            "tieWeight" to tieWeight, "margin" to margin, "threshold" to threshold,
        )
    }

    private val tens = Rule(
        PensionLabMethod.TENS, windows = listOf(52, 156, 12, 32, 90), weights = listOf(-4, -3, 6, -2, 3),
        accuracy = listOf(6, -4, -7, -15, -6), recent = listOf(32, -24, 12, -8, -20),
        bias = listOf(-23, -194, 17, -191), repeatedTen = 169, spread = -3,
        seed = 202612270649L, tieWeight = 2, margin = 106, threshold = 290,
    )
    private val exclusion = Rule(
        PensionLabMethod.EXCLUSION, windows = listOf(12, 32, 281, 12, 281), weights = listOf(-7, 10, 8, -3, -7),
        accuracy = listOf(16, 5, 13, 4, 1), recent = listOf(6, 15, 2, 8, -18),
        bias = listOf(-70, -191, 111, 13), repeatedTen = 34, spread = 16,
        seed = 202612303974L, tieWeight = 1, margin = 163, threshold = 2060,
    )

    fun settings() = mapOf(
        "implementation" to "pension-laboratory-v3",
        PensionLabMethod.MOVEMENT.id to "9150016410469+9390000818969",
        PensionLabMethod.UNUSED_TEN.id to mapOf("window" to 64, "seed" to tieSeed.toString()),
        "reference" to "pension-6170005370782-pairs-v1",
        tens.method.id to tens.settings(),
        exclusion.method.id to exclusion.settings(),
        "uniform" to "SplittableRandom-no-replacement",
        "seed" to uniformSeed.toString(),
    )

    fun generate(): Map<PensionLabMethod, List<String>> {
        val baseline = PensionCase18487575(draws).laboratoryBaseline(128)
        val random = SplittableRandom(uniformSeed)
        val control = linkedSetOf<String>()
        while (control.size < 4) control += random.nextInt(1_000_000).toString().padStart(6, '0')
        return mapOf(
            PensionLabMethod.MOVEMENT to movement(baseline).map { it.toString().padStart(6, '0') },
            PensionLabMethod.UNUSED_TEN to unusedTen(baseline.first()).map { it.toString().padStart(6, '0') },
            PensionLabMethod.UNIFORM to control.toList(),
        )
    }

    private fun mix(value: Long): Long {
        var x = value + 0x9e3779b97f4a7c15UL.toLong()
        x = (x xor (x ushr 30)) * 0xbf58476d1ce4e5b9UL.toLong()
        x = (x xor (x ushr 27)) * 0x94d049bb133111ebUL.toLong()
        return x xor (x ushr 31)
    }

    private fun distance(a: Int, b: Int) = abs(a - b).let { min(it, 10 - it) }

    private fun matches(a: Int, b: Int): Int {
        var x = a
        var y = b
        var count = 0
        repeat(6) {
            if (x % 10 == y % 10) count++
            x /= 10
            y /= 10
        }
        return count
    }

    // 00~99를 모두 계산한 뒤 각 지표를 0~100으로 환산한다. 후보 제외는 이 단계 이후에 한다.
    private fun scores(rule: Rule): IntArray {
        val raw = Array(5) { IntArray(100) }
        val sizes = rule.windows.map { min(it, history.size) }
        val ten = IntArray(10)
        val unit = IntArray(10)
        val last = history.first() % 100
        for (i in 0 until sizes.max()) {
            val z = history[i] % 100
            if (i < sizes[0]) {
                raw[0][z]++
                ten[z / 10]++
                unit[z % 10]++
            }
            if (i < sizes[4]) {
                if (!rule.tensOnly) raw[4][z]++ else if (raw[4][z] == 0) raw[4][z] = i + 1
            }
            val previous = history.getOrNull(i + 1) ?: continue
            val p = previous % 100
            val sameUnit = p % 10 == last % 10
            val sameTen = p / 10 == last / 10
            if (i < sizes[1]) {
                val cost = 1 + distance(p / 10, last / 10) + distance(p % 10, last % 10)
                raw[1][z] += (sizes[1] - i) * 100 / (cost * cost)
            }
            if (i < sizes[2]) {
                val hit = if (rule.tensOnly) p % 10 == last / 10 || p / 10 == last % 10 else sameUnit
                if (hit) raw[2][z] += sizes[2] - i
            }
            if (i < sizes[3]) {
                val factor = if (rule.tensOnly) {
                    1 + (if (sameUnit) 4 else 0) + (if (sameTen) 4 else 0)
                } else {
                    1 shl matches(history.first(), previous)
                }
                raw[3][z] += (sizes[3] - i) * factor
            }
        }
        for (z in 0..99) {
            raw[0][z] = raw[0][z] * sizes[0] - ten[z / 10] * unit[z % 10]
            if (rule.tensOnly && raw[4][z] == 0) raw[4][z] = sizes[4] + 1
        }
        val result = IntArray(100)
        raw.forEachIndexed { i, row ->
            val low = row.min()
            val span = (row.max() - low).coerceAtLeast(1)
            for (z in result.indices) result[z] += rule.weights[i] * ((row[z] - low) * 100 / span)
        }
        for (z in result.indices) {
            val key = mix(rule.seed + round * 1000003L + z * 1091L)
            result[z] += (key.toULong() % 101uL).toInt() * rule.tieWeight
        }
        return result
    }

    private fun penalty(rule: Rule, suffix: Int, excluded: Int): Int {
        if (rule.tensOnly) return 0
        return (if (suffix / 10 == excluded / 10) 1292 else 0) +
            (if (suffix % 10 == excluded % 10) 1007 else 0) + (if (suffix == excluded) 646 else 0)
    }

    // 기준 발급표의 각 세트를 같은 위치의 과거 발급 결과와 비교한다.
    private fun slotScore(rule: Rule, baseline: Array<IntArray>, slot: Int, excluded: Int): Int {
        val current = baseline[0][slot] % 100
        val n = min(rule.accuracy[0], baseline.lastIndex)
        val recent = min(rule.recent[0], baseline.lastIndex)
        var quality = 0
        var context = 0
        for (age in 1..maxOf(n, recent)) {
            val number = baseline[age][slot]
            val actual = history[age - 1]
            val old = number % 100
            val unitHit = old % 10 == actual % 10
            val pairHit = old == actual % 100
            val tenHit = old / 10 == actual / 10 % 10
            if (age <= n) {
                if (unitHit) quality += rule.accuracy[1]
                if (pairHit) quality += rule.accuracy[2]
                if (tenHit) quality += rule.accuracy[3]
                quality += rule.accuracy[4] * matches(number, actual)
            }
            if (age <= recent) {
                if (unitHit && !pairHit) context += rule.recent[1]
                if (pairHit) context += rule.recent[2]
                if (unitHit && old % 10 == current % 10) context += rule.recent[3]
                if (tenHit && old / 10 == current / 10) context += rule.recent[4]
            }
        }
        val repeats = baseline[0].count { it / 10 % 10 == current / 10 } - 1
        return quality * 135 / (n + 5) + rule.bias[slot] + repeats * rule.repeatedTen +
            context * 160 / (recent + 6) + penalty(rule, current, excluded) * 2 / 3
    }

    private fun select(
        rule: Rule,
        baseline: Array<IntArray>,
        signals: PensionCase18487575.LaboratorySignals,
        excluded: Int,
    ): Selection {
        val base = baseline.first()
        val scores = scores(rule)
        fun shortlisted(z: Int) = signals.initialTens[z % 10] and (1 shl (z / 10)) != 0
        fun score(slot: Int, z: Int): Int {
            var value = scores[z] - penalty(rule, z, excluded)
            for (k in base.indices) {
                if (slot == k) continue
                val other = base[k] % 100
                if (z / 10 == other / 10) value -= 8
                value += min(5, distance(z / 10, other / 10) + distance(z % 10, other % 10)) * rule.spread
            }
            if (rule.tensOnly) {
                if (shortlisted(z)) value -= 228
                value -= signals.support[z] * 25
            }
            return value
        }

        val ranked = Array(4) { mutableListOf<Pair<Int, Int>>() }
        var result = base
        var bestGain = Int.MIN_VALUE
        for (slot in base.indices) {
            val old = base[slot] % 100
            var best = Int.MIN_VALUE
            var runner = Int.MIN_VALUE
            var selected: IntArray? = null
            for (z in 0..99) {
                if (z == old) continue
                if (rule.tensOnly) {
                    if (z % 10 != old % 10 || shortlisted(z)) continue
                } else if (z % 10 == excluded % 10 || z / 10 == excluded / 10) continue
                val number = base[slot] - old + z
                if (number in past) continue
                val row = base.copyOf()
                row[slot] = number
                // 끝자리가 바뀌면 순서도 달라지므로 새 이웃끼리 다시 비교한다.
                val ordered = row.sortedBy { it % 10 }.toIntArray()
                if ((1..3).any { ordered[it - 1] % 10 >= ordered[it] % 10 ||
                        matches(ordered[it - 1], ordered[it]) > 3 }) continue
                val candidate = score(slot, z)
                if (rule.tensOnly) ranked[slot].add(z to (candidate - score(slot, old)))
                if (candidate > best) {
                    runner = best
                    best = candidate
                    selected = ordered
                } else if (candidate > runner) runner = candidate
            }
            if (selected == null || runner == Int.MIN_VALUE) continue
            val gap = best - runner
            if (gap < rule.margin) continue
            val gain = best - score(slot, old) + slotScore(rule, baseline, slot, excluded) + gap
            if (gain >= rule.threshold && gain > bestGain) {
                bestGain = gain
                result = selected
            }
        }
        return Selection(result, ranked.map { row -> row.sortedByDescending { it.second } }, ::score)
    }

    private val tieSeed = 20270101150000L * 10000 + round * 10L

    // 실험에서 쓴 Python Random(seed).random()의 첫 100개를 53비트 정수로 비교한다.
    private fun pairTies(): LongArray {
        val state = IntArray(624)
        state[0] = 19650218
        fun shift(x: Int) = x xor (x ushr 30)
        for (i in 1..623) state[i] = 1812433253 * shift(state[i - 1]) + i
        var i = 1
        fun advance() {
            if (++i == 624) {
                state[0] = state[623]
                i = 1
            }
        }
        repeat(624) {
            val j = it % 2
            state[i] = (state[i] xor (shift(state[i - 1]) * 1664525)) + (tieSeed ushr (32 * j)).toInt() + j
            advance()
        }
        repeat(623) {
            state[i] = (state[i] xor (shift(state[i - 1]) * 1566083941)) - i
            advance()
        }
        state[0] = Int.MIN_VALUE
        fun word(index: Int): Int {
            val bits = (state[index] and Int.MIN_VALUE) or (state[index + 1] and Int.MAX_VALUE)
            var x = state[index + 397] xor (bits ushr 1)
            if (bits and 1 != 0) x = x xor 0x9908b0dfL.toInt()
            x = x xor (x ushr 11)
            x = x xor ((x shl 7) and 0x9d2c5680L.toInt())
            x = x xor ((x shl 15) and 0xefc60000L.toInt())
            return x xor (x ushr 18)
        }
        return LongArray(100) { (word(2 * it) ushr 5).toLong() * 67108864 + (word(2 * it + 1) ushr 6) }
    }

    private fun legal(row: IntArray) = row.none { it in past } &&
        (1..3).all { row[it - 1] % 10 < row[it] % 10 && matches(row[it - 1], row[it]) <= 3 }

    private fun replace(row: IntArray, slot: Int, value: Int): IntArray =
        row.copyOf().also { it[slot] = value }.sortedBy { it % 10 }.toIntArray()

    private fun unusedTen(base: IntArray): IntArray {
        val n = min(history.size, 64)
        val units = IntArray(10)
        val tensCount = IntArray(10)
        val pairs = IntArray(100)
        repeat(n) {
            val z = history[it] % 100
            units[z % 10]++
            tensCount[z / 10]++
            pairs[z]++
        }
        val ties = pairTies()
        val order = compareBy<Int> {
            val z = it % 100
            val u = units[z % 10]
            (u + 1) * (pairs[z] * (n + 10) + 10 * (tensCount[z / 10] + 1)) / (u + 10.0)
        }.thenBy { ties[it % 100] }
        val used = base.map { it / 10 % 10 }
        for (slot in base.indices.sortedWith { a, b -> order.compare(base[a], base[b]) }) {
            val x = base[slot]
            val best = (0..9).filterNot { it in used }.map { x / 100 * 100 + it * 10 + x % 10 }
                .filter { legal(replace(base, slot, it)) }.maxWithOrNull(order)
            if (best != null) return replace(base, slot, best)
        }
        return base
    }

    private class Selection(
        val row: IntArray,
        val ranked: List<List<Pair<Int, Int>>>,
        val score: (Int, Int) -> Int,
    )

    private fun scaled(values: IntArray): IntArray {
        val low = values.min()
        val span = (values.max() - low).coerceAtLeast(1)
        return IntArray(values.size) { (values[it] - low) * 100 / span }
    }

    private fun movement(rows: Array<IntArray>): IntArray {
        val contexts = mutableMapOf<Int, PensionLaboratoryNumbers>()
        val choices = mutableMapOf<Int, Pair<Selection, Selection>>()
        fun context(age: Int) = contexts.getOrPut(age) {
            if (age == 0) this else PensionLaboratoryNumbers(draws.subList(age, draws.size))
        }
        fun prior(age: Int) = rows.copyOfRange(age, min(rows.size, age + 33))
        fun options(age: Int) = choices.getOrPut(age) {
            val c = context(age)
            val signals = PensionCase18487575(c.draws).laboratorySignals()
            val excluded = PensionCase6170005370782(c.round, c.history).laboratoryExclusion()
            val b = prior(age)
            c.select(tens, b, signals, excluded) to c.select(exclusion, b, signals, excluded)
        }
        // E에서 두 실험이 같은 세트를 선택하거나 합친 번호가 충돌할 때만 추세로 결정한다.
        fun preferFirst(age: Int): Boolean {
            var total = 0
            for (i in 1..min(64, round - age - 18)) {
                val (a, b) = options(age + i)
                val y = history[age + i - 1]
                fun points(row: IntArray) = if (row.any { it % 100 == y % 100 }) 1 else 0
                total += (points(a.row) - points(b.row)) * when {
                    i <= 16 -> 14
                    i <= 32 -> 13
                    else -> 5
                }
            }
            return total >= 0
        }
        fun reference(age: Int): IntArray {
            val base = rows[age]
            val (a, b) = options(age)
            val i = base.indexOfFirst { it !in a.row }
            val j = base.indexOfFirst { it !in b.row }
            if (i < 0 && j < 0) return context(age).weakReplacement(prior(age), a, b)
            if (i < 0) return b.row
            if (j < 0) return a.row
            if (i != j) {
                val merged = replace(a.row, a.row.indexOf(base[j]), b.row.first { it !in base })
                if (context(age).legal(merged)) return merged
            }
            return if (preferFirst(age)) a.row else b.row
        }
        val references = Array(min(32, round - 18) + 1) { reference(it) }
        return adjustMovement(references)
    }

    // E(9150016410469)에서 두 기준 모두 교체하지 않은 경우의 후보 선택.
    private fun weakReplacement(rows: Array<IntArray>, first: Selection, second: Selection): IntArray {
        val base = rows.first()
        val support = PensionCase18487575(draws).laboratorySignals().support
        val last = history.first()
        val frequency = IntArray(100)
        val recent = IntArray(100)
        val near = IntArray(100)
        val afterUnit = IntArray(100)
        val restored = IntArray(100)
        val hundreds = IntArray(10)
        val n = min(history.size, 90)
        for (i in 0 until min(156, history.size)) {
            val z = history[i] % 100
            if (i < 16) recent[z] += if (i < 4) 3 else -1
            if (i < n) frequency[z]++
            val prev = history.getOrNull(i + 1) ?: continue
            if (prev % 10 == last % 10) afterUnit[z] += min(history.size, 156) - i
            if (i < n) {
                val dist = 1 + distance(prev % 10, last % 10) + distance(prev / 10 % 10, last / 10 % 10)
                near[z] += (n - i) * 100 / (dist * dist)
            }
            if (i < 52) {
                val d = (history[i] / 100 + last / 100 % 10 - prev / 100 % 10 + 10) % 10
                hundreds[d] += min(history.size, 52) - i
            }
            if (i < 16 && i < rows.lastIndex) for (j in base.indices) {
                val old = rows[i + 1][j] % 100
                if (old % 10 != z % 10) continue
                val cur = base[j] % 100
                restored[(cur / 10 + z / 10 - old / 10 + 10) % 10 * 10 + cur % 10] += 16 - i
                restored[z / 10 * 10 + cur % 10] += 16 - i
            }
        }
        val correlation = IntArray(100) { z ->
            frequency[z] * n - (0..9).sumOf { frequency[it * 10 + z % 10] } *
                (0..9).sumOf { frequency[z / 10 * 10 + it] }
        }
        val common = scaled(afterUnit)
        val trend = scaled(recent)
        val corr = scaled(correlation)
        val bias = intArrayOf(-344, -68, -380, 105)
        val risks = IntArray(4) { j ->
            val z = base[j] % 100
            var pastScore = 0
            for (i in 1..rows.lastIndex) {
                val x = rows[i][j]
                val y = history[i - 1]
                pastScore += matches(x, y)
                if (x % 10 == y % 10) pastScore++
                if (x % 100 == y % 100) pastScore += 7
                if (x % 1000 == y % 1000) pastScore += 10
            }
            slotScore(tens, rows, j, 0) * 3 / 6 + pastScore * 3 + bias[j] + support[z] * 2 -
                (-3 * common[z] + trend[z] + 5 * corr[z]) / 2
        }
        val slot = risks.indices.maxBy { risks[it] }
        val x = base[slot]
        val old = x % 100
        val h = x / 100 % 10
        val prefix = scaled(hundreds)
        val recover = scaled(restored)
        val proximity = scaled(near)
        fun signal(z: Int) = -3 * common[z] + recover[z] + 5 * proximity[z]
        fun noise(z: Int) = (mix(20261226080021L + round * 1000003L + 26980L * 197 + z * 1091L)
            .toULong() % 101uL).toInt() - 50
        fun third(z: Int): IntArray {
            val raw = IntArray(10)
            for (i in 0 until n) {
                val y = history[i]
                val b = y / 100 % 10
                val t = y / 10 % 10
                val weight = 90 - i
                val same = y % 10 == z % 10
                raw[b] += weight * (1 + (if (same) 3 else 0) + (if (t == z / 10) 2 else 0) +
                    (if (y % 100 == z) 11 else 0))
                raw[(b + z / 10 - t + 10) % 10] += weight * (if (same) 5 else 1)
                val prev = history.getOrNull(i + 1) ?: continue
                raw[(b + last / 100 % 10 - prev / 100 % 10 + 10) % 10] += weight * (if (h == b) 2 else 1)
            }
            val scores = scaled(raw)
            return IntArray(10) { d ->
                -10 * scores[d] + 9 * prefix[d] - 109 * base.indices.count { it != slot && base[it] / 100 % 10 == d } +
                    (if (d == h) 152 else 0) + 3 * noise(d * 100 + z)
            }
        }
        val previous = third(old)[h]
        var best = -100000000
        var runner = best
        var chosen = base
        for ((index, option) in first.ranked[slot].take(7).withIndex()) {
            val (z, delta) = option
            val powers = third(z)
            val digit = powers.indices.maxBy { powers[it] }
            val row = replace(base, slot, x / 1000 * 1000 + digit * 100 + z)
            if (!legal(row)) continue
            val other = second.score(slot, z) - second.score(slot, old)
            val value = signal(z) - signal(old) + delta * -4 / 8 + other * -3 / 10 +
                noise(z) * 9 - index * 29 - 405 + (powers[digit] - previous) * 5 / 8
            if (value > best) {
                runner = best
                best = value
                chosen = row
            } else runner = maxOf(runner, value)
        }
        return if (best - runner >= 43 && best + risks[slot] >= -149) chosen else base
    }

    private val place = intArrayOf(1, 10, 100, 1000, 10000, 100000)
    private fun digit(value: Int, p: Int) = value / place[p] % 10

    // 939가 사용하는 이동량 지표와 16회 대체 점수만 계산한다. p=0은 일의 자리다.
    private fun movementScores(p: Int, window: Int, kind: Int): IntArray {
        val raw = IntArray(10)
        val n = min(window, history.size)
        val last = digit(history[0], p)
        val step = (last - digit(history[1], p) + 10) % 10
        for (i in 0 until min(n, history.lastIndex)) {
            val d = digit(history[i], p)
            val prev = digit(history[i + 1], p)
            val move = (last + d - prev + 10) % 10
            val w = n - i
            when (kind) {
                0 -> raw[move] -= w
                1 -> raw[move] -= w * w
                2 -> {
                    val dist = 1 + distance(last, prev)
                    raw[d] -= 100 * w / (dist * dist)
                }
                3 -> raw[(last - d + prev + 10) % 10] -= w
                4 -> raw[move] -= w * (if (prev == last) 5 else 1)
                5 -> if (i + 2 < history.size) {
                    val before = (prev - digit(history[i + 2], p) + 10) % 10
                    raw[move] -= 100 * w / (1 + distance(before, step))
                }
            }
        }
        return scaled(raw)
    }

    private fun qualitySignal(p: Int, first: Boolean): IntArray {
        val family = if (first) p else (4 + 2 * p) % 7
        if (family == 4) return movementScores(p, 16, if (first) 4 else 5)
        val raw = IntArray(10)
        val left = (p + 1) % 6
        val right = (p + 5) % 6
        val last = digit(history[0], p)
        val age = IntArray(10)
        val far = IntArray(10)
        val squares = IntArray(10)
        val count = IntArray(10)
        for (i in 0..15) {
            val w = 16 - i
            val d = digit(history[i], p)
            val prev = history[i + 1]
            val b = digit(prev, p)
            val l = distance(digit(prev, left), digit(history[0], left))
            val r = distance(digit(prev, right), digit(history[0], right))
            when (family) {
                0 -> if ((if (first) l else r) == 0) raw[d] -= w
                1 -> raw[d] += if (first) (if ((i + 1) % 3 == 0) 3 else 1) * w else (if (i < 8) 2 else 1)
                2 -> raw[d] -= w * w
                3 -> {
                    if (age[d] == 0) age[d] = i + 1
                    if (far[d] != 0) {
                        val gap = i + 1 - far[d]
                        raw[d] -= 100 / (1 + abs(age[d] - 2 * gap))
                        squares[d] += gap * gap
                        count[d]++
                    }
                    far[d] = i + 1
                }
                5 -> if (first) {
                    raw[d] -= w * (1 + (if (l == 0) 3 else 0) + (if (r == 0) 3 else 0)) *
                        (if (b == last) 3 else 1)
                } else raw[(d + last - b + 10) % 10] -= 100 * w / (1 + l + r)
                6 -> if (i + 3 < history.size) {
                    raw[d] -= 100 * w / (1 + distance(last, b) +
                        distance(digit(history[1], p), digit(history[i + 2], p)) +
                        distance(digit(history[2], p), digit(history[i + 3], p)))
                }
            }
        }
        if (family == 0) raw[last] += 256
        if (family == 3 && !first) for (d in 0..9) {
            raw[d] = abs(squares[d] - age[d] * age[d] * count[d]) * 10 / maxOf(1, count[d])
        }
        return scaled(raw)
    }

    private fun adjustMovement(rows: Array<IntArray>): IntArray {
        val base = rows.first()
        val n = min(64, history.size)
        val pairs = IntArray(100)
        val units = IntArray(10)
        val tensCount = IntArray(10)
        repeat(n) {
            val z = history[it] % 100
            pairs[z]++
            units[z % 10]++
            tensCount[z / 10]++
        }
        val correlation = scaled(IntArray(100) { pairs[it] * n - units[it % 10] * tensCount[it / 10] })
        val bias = intArrayOf(-29, -174, -29, 123)
        val risks = IntArray(4) { j ->
            var cost = 0
            for (i in 1..rows.lastIndex) {
                val x = rows[i][j]
                val y = history[i - 1]
                if (x % 10 == y % 10) cost -= 9
                if (x % 100 == y % 100) cost -= 17
                if (x / 10 % 10 == y / 10 % 10) cost += 31
                cost -= 8 * matches(x, y)
            }
            cost * 32 / (rows.lastIndex + 5) + bias[j]
        }
        val windows = intArrayOf(156, 8, 281, 156, 16, 156)
        val longWindows = intArrayOf(64, 281, 156, 64, 8, 64)
        val tie = Array(6) { p -> IntArray(10) { d ->
            (mix(202612260000L + 63120 + round * 100003L + 1099L * p + 19L * d).toULong() % 101uL).toInt()
        } }
        val cuts = Array(6) { p ->
            val a = movementScores(p, windows[p], (2 + p) % 6)
            val b = movementScores(p, windows[p], (4 + p) % 6)
            val c = movementScores(p, longWindows[p], (1 + p) % 6)
            scaled(IntArray(10) { -2 * a[it] - 3 * b[it] - 7 * c[it] })
        }
        val other = Array(6) { p ->
            val a = qualitySignal(p, true)
            val b = qualitySignal(p, false)
            IntArray(10) { -4 * (a[it] + b[it] + cuts[p][it]) + tie[p][it] * 2 }
        }
        var result = base
        var bestGain = 0
        for (j in base.indices) for (p in 0..5) {
            val x = base[j]
            val old = digit(x, p)
            val order = (0..9).sortedByDescending { cuts[p][it] * 128 + tie[p][it] }
            if (old != order[0]) continue
            val next = order[1]
            if ((cuts[p][old] - cuts[p][next]) * 128 + tie[p][old] - tie[p][next] < 7 * 128) continue
            fun value(d: Int): Int {
                val z = x + (d - old) * place[p]
                return other[p][d] - (if (p <= 1) 8 * correlation[z % 100] else 0) -
                    (if (d == old) 2375 - 480 else 0)
            }
            val allowed = (0..9).filter { it != old && legal(replace(base, j, x + (it - old) * place[p])) }
                .sortedByDescending { value(it) }
            val pick = allowed.firstOrNull() ?: continue
            val gap = if (allowed.size > 1) value(pick) - value(allowed[1]) else 0
            val repeats = base.count { digit(it, p) == old } - 1
            val gain = value(pick) - value(old) + risks[j] - repeats * 36 + gap + (if (p == 1) 614 else 0)
            if (gain >= 2362 && gain > bestGain) {
                bestGain = gain
                result = replace(base, j, x + (pick - old) * place[p])
            }
        }
        return result
    }
}
