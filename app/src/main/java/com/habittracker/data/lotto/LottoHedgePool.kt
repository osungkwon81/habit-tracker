package com.habittracker.data.lotto

import kotlin.math.abs
import kotlin.random.Random

internal object LottoHedgePool {
    const val POLICY = "joint156-hedge2and5-keep40-fair-fifth-v1"
    private const val poolSize = 12_000
    private const val keepSize = 4_800
    private const val window = 156
    private const val focusSize = 15
    private const val outerSize = 45 - focusSize
    private const val parts = 20

    data class Result(val masks: List<Long>, val metadata: Map<String, Any?>)

    fun generate(history: List<List<Int>>, seed: Long): Result {
        val draws = history.take(window)
        require(draws.isNotEmpty() && draws.all { row ->
            row.size == 6 && row.all { it in 1..45 } && row.distinct().size == 6
        }) { "핵심 번호를 계산할 로또 본번호 이력을 확인할 수 없습니다." }
        val focus = jointFocus(draws)
        val numbers = (1..45).partition { bit(it) and focus != 0L }
        val inside = numbers.first.map(::bit).toLongArray()
        val outside = numbers.second.map(::bit).toLongArray()

        val parentRandom = Random(seed xor 0x5e777fb9c330f1b7L xor 0x734aae29L)
        val parent = LinkedHashSet<Long>(poolSize)
        var parentAttempts = 0
        while (parent.size < poolSize) {
            val h = if (parent.size % 2 == 0) 2 else 5
            parent += ticket(inside, outside, h, parentRandom)
            parentAttempts++
        }
        val shuffled = parent.toMutableList()
        val variantSeed = seed xor 0x1d5ce8b77L
        shuffled.shuffle(Random(variantSeed xor 0xd0517L))
        val result = LinkedHashSet<Long>(poolSize)
        val retainedCounts = IntArray(7)
        for (index in 0 until keepSize) {
            val mask = shuffled[index]
            result += mask
            retainedCounts[(mask and focus).countOneBits()]++
        }
        val mix = chooseDonorMix(retainedCounts)
        val donorRandom = Random(variantSeed xor 0x317acL)
        var donorAttempts = 0
        while (result.size < poolSize) {
            check(++donorAttempts <= 3_000_000) { "로또 원본 보충 실패: 시드=$seed, 확보한 후보=${result.size}" }
            val slot = result.size - keepSize
            val h = if (slot % parts < mix.firstParts) mix.first else mix.second
            result += ticket(inside, outside, h, donorRandom)
        }
        return Result(result.toList(), mapOf(
            "policy" to POLICY, "seed" to seed.toString(), "random" to "kotlin.random.Random",
            "historyCount" to draws.size, "focusNumbers" to numbers.first,
            "parentSize" to poolSize, "retainedSize" to keepSize, "retainedFocusCounts" to retainedCounts.toList(),
            "donorFocusCounts" to listOf(mix.first, mix.second),
            "donorPartsOutOf20" to listOf(mix.firstParts, parts - mix.firstParts),
            "attempts" to parentAttempts + donorAttempts, "parentAttempts" to parentAttempts,
            "donorAttempts" to donorAttempts,
        ))
    }

    private fun bit(number: Int) = 1L shl (number - 1)

    fun jointFocus(draws: List<List<Int>>): Long {
        var focus = 0L
        val masks = draws.map { draw -> draw.fold(0L) { mask, n -> mask or bit(n) } }
        val overlaps = IntArray(draws.size)
        repeat(focusSize) {
            val triples = IntArray(46)
            val pairs = IntArray(46)
            val singles = IntArray(46)
            for ((i, draw) in draws.withIndex()) {
                val matches = overlaps[i]
                for (ball in draw) {
                    triples[ball] += matches * (matches - 1) / 2
                    pairs[ball] += matches
                    singles[ball]++
                }
            }
            val selected = (1..45).filter { bit(it) and focus == 0L }.minWith(
                compareByDescending<Int> { triples[it] }.thenByDescending { pairs[it] }
                    .thenByDescending { singles[it] }.thenBy { it },
            )
            val selectedBit = bit(selected)
            focus = focus or selectedBit
            for (i in masks.indices) if (masks[i] and selectedBit != 0L) overlaps[i]++
        }
        // 핵심 번호 4개 이상인 과거 회차가 늘어날 때만 한 번호를 교체한다.
        var bestGain = 0
        var bestFocus = focus
        for (old in 1..45) {
            val oldBit = bit(old)
            if (oldBit and focus == 0L) continue
            for (new in 1..45) {
                val newBit = bit(new)
                if (newBit and focus != 0L) continue
                var gain = 0
                for (i in masks.indices) {
                    val draw = masks[i]
                    if (overlaps[i] == 3 && draw and newBit != 0L && draw and oldBit == 0L) gain++
                    if (overlaps[i] == 4 && draw and oldBit != 0L && draw and newBit == 0L) gain--
                }
                if (gain > bestGain) {
                    bestGain = gain
                    bestFocus = focus xor oldBit xor newBit
                }
            }
        }
        return bestFocus
    }

    fun ticket(inside: LongArray, outside: LongArray, focusCount: Int, random: Random): Long {
        var mask = 0L
        while (mask.countOneBits() < focusCount) mask = mask or inside[random.nextInt(inside.size)]
        while (mask.countOneBits() < 6) mask = mask or outside[random.nextInt(outside.size)]
        return mask
    }

    fun choose(n: Int, k: Int): Int {
        if (k !in 0..n) return 0
        var result = 1L
        for (i in 1..k) result = result * (n - i + 1) / i
        return result.toInt()
    }

    private val capacity = IntArray(7) { h -> choose(focusSize, h) * choose(outerSize, 6 - h) }
    // 당첨번호 중 핵심 번호가 k개일 때, 핵심 번호 h개인 조합이 본번호 3개를 맞힐 확률.
    private val exactThree = Array(7) { h -> DoubleArray(7) { k ->
        var ways = 0L
        for (x in 0..3) {
            ways += choose(k, x).toLong() * choose(focusSize - k, h - x) *
                choose(6 - k, 3 - x) * choose(outerSize - (6 - k), 6 - h - (3 - x))
        }
        ways.toDouble() / capacity[h]
    } }

    data class DonorMix(val first: Int, val second: Int, val firstParts: Int)

    fun chooseDonorMix(retained: IntArray, additional: Int = poolSize - keepSize): DonorMix {
        val base = DoubleArray(7) { k -> retained.indices.sumOf { h -> retained[h] * exactThree[h][k] } }
        var maximumBand = -1
        var minimumLow = 0
        var minimumDeviation = 0.0
        var best: DonorMix? = null
        for (a in 0 until 6) for (b in a + 1..6) for (weight in 0..parts) {
            val countA = additional / parts * weight
            val countB = additional - countA
            if (countA > capacity[a] - retained[a] || countB > capacity[b] - retained[b]) continue
            var band = 0
            var low = 0
            var deviation = 0.0
            for (k in 0..6) {
                val value = base[k] + countA * exactThree[a][k] + countB * exactThree[b][k]
                if (value in 415.0..485.0) {
                    band += capacity[k]
                    deviation += capacity[k] * abs(value - 450.0)
                }
                if (value < 200.0) low += capacity[k]
            }
            if (band > maximumBand || band == maximumBand &&
                (low < minimumLow || low == minimumLow && deviation < minimumDeviation - 1e-8)) {
                best = DonorMix(a, b, weight)
                maximumBand = band
                minimumLow = low
                minimumDeviation = deviation
            }
        }
        return checkNotNull(best) { "로또 원본을 보충할 핵심 번호 개수와 비율을 정할 수 없습니다." }
    }
}
