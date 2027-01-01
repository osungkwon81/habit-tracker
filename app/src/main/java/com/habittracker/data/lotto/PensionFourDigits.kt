package com.habittracker.data.lotto

import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import java.util.SplittableRandom
import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.min

// 78073164 → 90621369 → 156236598 → 180723005. 인덱스 0은 추첨 직전 회차다.
internal class PensionFourDigits(
    draws: List<PensionLotteryDrawEntity>,
    private val includePreviousUnit: Boolean = false,
) {
    private val round = draws.first().roundNo + 1
    private val recent = draws.take(32 + 24 + 52).mapIndexed { index, draw ->
        require(draw.roundNo == round - 1 - index && draw.winningNumber.length == 6 &&
            draw.winningNumber.all { it in '0'..'9' }) { "연금 당첨번호의 회차와 여섯 자리를 확인해 주세요." }
        draw.winningNumber
    }
    private val units = recent.map { it[5].digitToInt() }
    private val references = mutableMapOf<Int, Endings>()
    private val ends = mutableMapOf<Int, List<Int>>()

    private data class Endings(
        val a: Array<IntArray>, val b: Array<IntArray>, val aMasks: IntArray, val bMasks: IntArray,
        val tie: IntArray,
    )

    private fun tie(seed: Long, target: Int, suffix: Int = 0): IntArray {
        val rng = SplittableRandom(seed + 1009L * target + 37L * suffix)
        val order = IntArray(10) { it }
        for (j in 9 downTo 1) {
            val other = rng.nextInt(j + 1)
            val value = order[j]
            order[j] = order[other]
            order[other] = value
        }
        return IntArray(10).also { rank -> order.forEachIndexed { i, digit -> rank[digit] = i } }
    }

    private fun normalized(raw: DoubleArray, reverse: Boolean = false): IntArray {
        val mean = raw.sum() / 10
        val peak = raw.maxOf { abs(it - mean) }
        if (peak < 1e-10) return IntArray(10)
        val sign = if (reverse) -1 else 1
        return IntArray(10) { sign * Math.round((raw[it] - mean) * 1024 / peak).toInt() }
    }

    private fun maskAfter(mask: Int, key: (Int) -> Int): Int {
        val remove = (0..9).filter { mask and (1 shl it) != 0 }.minBy(key)
        return mask xor (1 shl remove)
    }

    // 54063597번은 각 숫자의 직전 등장 이후 다른 숫자가 몇 종류 나왔는지 비교한다.
    private fun recency(past: List<Int>, window: Int, reverse: Boolean): IntArray {
        val size = min(window, past.size)
        fun rank(start: Int, digit: Int): Int {
            var seen = 0
            for (i in start until size) {
                if (past[i] == digit) break
                seen = seen or (1 shl past[i])
            }
            return Integer.bitCount(seen)
        }
        val counts = DoubleArray(10)
        for (i in 0 until size - 1) counts[rank(i + 1, past[i])] += exp(-i * 7.0 / size)
        return normalized(DoubleArray(10) { counts[rank(0, it)] }, reverse)
    }

    private fun referencesAt(offset: Int): Endings = references.getOrPut(offset) {
        val past = units.subList(offset, min(offset + 52, units.size))
        val keys = tie(345171219L, round - offset)
        val similar = DoubleArray(10)
        val distance = DoubleArray(10)
        for (i in past.indices) {
            if (i + 4 < past.size) {
                var cost = 1
                for (j in 0..3) if (past[j] != past[i + 1 + j]) cost += 4 - j
                similar[past[i]] += 1.0 / (cost * cost)
            }
            distance[(past[i] + 2) % 10]++
            distance[(past[i] + 8) % 10]++
        }
        val a = arrayOf(normalized(similar, true), normalized(distance, true))
        val b = arrayOf(recency(past, 24, false), recency(past, 32, true))
        fun masks(scores: Array<IntArray>, switchAt: Int): IntArray {
            val masks = IntArray(10)
            masks[9] = 1023 xor (1 shl past.first())
            for (n in 8 downTo 4) {
                val score = scores[if (n >= switchAt) 0 else 1]
                masks[n] = maskAfter(masks[n + 1]) { score[it] * 16 + keys[it] }
            }
            return masks
        }
        Endings(a, b, masks(a, 7), masks(b, 6), keys)
    }

    private fun endsAt(offset: Int): List<Int> = ends.getOrPut(offset) {
        val ref = referencesAt(offset)
        val gaps = IntArray(10)
        for (i in offset until min(offset + 24, units.lastIndex)) {
            val older = referencesAt(i + 1)
            for (n in 4..8) {
                gaps[n] += ((older.aMasks[n] shr units[i]) and 1) - ((older.bMasks[n] shr units[i]) and 1)
            }
        }
        var mask = if (includePreviousUnit) 1023 else ref.aMasks[9]
        for (n in 8 downTo 4) {
            val front = if (n >= 7) 0 else 1
            val weight = ((if (n >= 7) 28 else 10) + gaps[n]).coerceIn(0, 32)
            while (Integer.bitCount(mask) > n) mask = maskAfter(mask) { x ->
                val a = 1024 + (3 * ref.a[front][x] + ref.a[1 - front][x]) / 4
                val bonus = if ((ref.bMasks[4] shr x) and 1 == 1) 2048 else 0
                val b = (1024 + ref.b[if (n >= 6) 0 else 1][x] + bonus) / 2
                (a * weight + b * (32 - weight)) * 16 + ref.tie[x]
            }
        }
        (0..9).filter { mask and (1 shl it) != 0 }
    }

    private fun weighted(window: Int, rate: Int, digit: (String) -> Int): IntArray {
        val size = min(window, recent.size)
        val raw = DoubleArray(10)
        val decay = exp(-rate.toDouble() / size)
        var weight = 1.0
        for (i in 0 until size) {
            raw[digit(recent[i])] += weight
            weight *= decay
        }
        return normalized(raw, reverse = true)
    }

    private fun shortlist(first: IntArray, count: Int, keys: IntArray) =
        (0..9).sortedByDescending { first[it] * 16 + keys[it] }.take(count)

    fun initialTensMask(unit: Int): Int =
        shortlist(tensFrequency, 3, tie(78073164000L, round, unit)).sumOf { 1 shl it }

    private fun reduce(first: IntArray, count: Int, second: IntArray, seed: Long, suffix: Int): Int {
        val keys = tie(seed, round, suffix)
        return shortlist(first, count, keys).maxBy { second[it] * 16 + keys[it] }
    }

    private val tensFrequency by lazy { weighted(32, 5) { it[4].digitToInt() } }
    private val missed by lazy {
        val raw = DoubleArray(10)
        for (i in min(units.lastIndex, 32) - 1 downTo 0) {
            if (units[i] !in endsAt(i + 1)) raw[recent[i][4].digitToInt()] += 1.0 / (i + 1)
        }
        normalized(raw)
    }
    private val hundredsHistory by lazy {
        val past = recent.take(52).map { it[3].digitToInt() }
        val raw = DoubleArray(10)
        for (i in past.size - 6 downTo 0) {
            var cost = 1
            for (j in 0..4) {
                val diff = abs(past[i + j + 1] - past[j])
                cost += (5 - j) * min(diff, 10 - diff)
            }
            raw[past[i]] += 1.0 / (cost * cost)
        }
        normalized(raw, reverse = true)
    }
    private val thousandsFrequency by lazy { weighted(16, 1) { it[2].digitToInt() } }
    private val change by lazy {
        val size = min(recent.size, 52)
        val half = size / 2
        val raw = DoubleArray(10)
        for (i in 0 until size) raw[recent[i][2].digitToInt()] += (if (i < half) size - half else -half).toDouble()
        normalized(raw)
    }

    fun suffix(slot: Int): String = suffix(slot, 3, 4, 6)

    fun suffix(slot: Int, tensCount: Int, hundredsCount: Int, thousandsCount: Int): String {
        require(slot in 1..4)
        val last = endsAt(0)[slot - 1]
        val tens = reduce(tensFrequency, tensCount, missed, 78073164000L, last)
        val two = tens * 10 + last
        val relative = weighted(24, 3) { (10 + it[3].digitToInt() + tens - it[4].digitToInt()) % 10 }
        val three = reduce(relative, hundredsCount, hundredsHistory, 90621369000L, two) * 100 + two
        val four = reduce(thousandsFrequency, thousandsCount, change, 156236598000L, three) * 1000 + three
        return four.toString().padStart(4, '0')
    }
}
