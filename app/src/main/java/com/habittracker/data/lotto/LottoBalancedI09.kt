package com.habittracker.data.lotto

import com.habittracker.data.lotto.LottoLaboratoryPool.SplitMix64
import java.util.BitSet
import kotlin.math.abs
import org.json.JSONArray
import org.json.JSONObject

/** 직전 회차까지의 이력과 생성 시드만 사용하는 G6 → I09-03 → 1500·3장. */
internal object LottoBalancedI09 {
    const val POLICY = "balanced-g6-i09-03-1500-3-v1"
    const val FIRST_ROUND = 1255
    const val LABEL = "균형형 · G6 → I09-03 → 1500·3장"
    private const val HISTORY = 312
    private const val PACKETS = 1_200
    private const val PACKET_TRIALS = 8
    private const val TEN = 10
    private const val FROZEN = 26
    const val SHORTLIST = 260
    const val STRIDE = 6
    private const val WEIGHT = 1_500
    private const val PINNED = 3
    private const val TRIALS = 512
    private val budgets = intArrayOf(24, 72, 96, 48, 72, 96)
    private val choose = Array(7) { k -> IntArray(46) { n -> LottoHedgePool.choose(n, k) } }

    fun settings(): JSONObject = JSONObject().put("method", POLICY).put("raw", "G6")
        .put("historyWindow", HISTORY).put("packetTrials", PACKET_TRIALS).put("frozenPackets", FROZEN)
        .put("swapBudgets", JSONArray(budgets.toList())).put("shortlist", "I09-03")
        .put("initialRange", SHORTLIST * STRIDE).put("shortlistSize", SHORTLIST)
        .put("weight", WEIGHT).put("pinned", PINNED).put("trials", TRIALS).put("finalSize", TEN)

    data class Result(val masks: List<Long>, val order: List<Int>, val ranked: List<Int>, val attempts: Int)

    private inline fun bits(mask: Long, action: (Int, Long) -> Unit) {
        var left = mask
        while (left != 0L) {
            val ball = left.countTrailingZeroBits()
            left = left and (left - 1)
            action(ball, left)
        }
    }

    private fun permutation(size: Int, rng: SplitMix64): IntArray {
        val order = IntArray(size) { it }
        for (i in 1 until size) {
            val j = rng.below(i + 1)
            order[i] = order[j]
            order[j] = i
        }
        return order
    }

    private class Profile(history: List<List<Int>>) {
        private val heat = IntArray(45)
        private val pairs = Array(45) { IntArray(45) }
        private val lag = IntArray(45)
        private val latest = LottoBatchCoverage.mask(history.first())

        init {
            for (i in 0 until HISTORY) {
                val weight = when {
                    i < 16 -> 12
                    i < 52 -> 6
                    i < 156 -> 3
                    else -> 1
                }
                bits(LottoBatchCoverage.mask(history[i])) { b, rest ->
                    if (lag[b] == 0) lag[b] = i + 1
                    heat[b] += weight
                    if (i < 156) bits(rest) { c, _ -> pairs[b][c]++ }
                }
            }
            for (b in lag.indices) lag[b] = abs(minOf(lag[b], 30) - 7)
        }

        fun penalty(game: Long): Int {
            var cost = 0
            bits(game) { b, _ -> cost += lag[b] }
            return cost
        }

        fun packetScore(pool: LongArray, start: Int): Int {
            var total = 0
            for (i in start until start + TEN) {
                val game = pool[i]
                var recent = 0
                var pair = 0
                var sum = 0
                var odd = 0
                var low = 0
                var areas = 0
                var digits = 0
                bits(game) { b, rest ->
                    recent += heat[b]
                    bits(rest) { c, _ -> pair += pairs[b][c] }
                    sum += b + 1
                    odd += (b + 1) % 2
                    if (b < 22) low++
                    areas = areas or (1 shl (b / 9))
                    digits = digits or (1 shl ((b + 1) % 10))
                }
                val consecutive = (game and (game shr 1)).countOneBits()
                val data = (500 + (recent - 702) * 2 + (pair - 35) * 5).coerceIn(0, 1000)
                val shape = 1000 - abs(sum - 138) * 4 - abs(odd - 3) * 75 - abs(low - 3) * 65 -
                    maxOf(0, consecutive - 1) * 100
                val spread = 1000 - (5 - areas.countOneBits()) * 140 - (6 - digits.countOneBits()) * 80 -
                    abs((latest and game).countOneBits() - 1) * 75
                total += 45 * data + 35 * maxOf(shape, 0) + 20 * maxOf(spread, 0)
            }
            return total
        }
    }

    // 각 부분집합의 조합 순번으로 출현 횟수를 찾아 12,000개 전체와의 중복 비용을 계산한다.
    private class Exposure {
        private val counts = Array(6) { IntArray(choose[it][45]) }
        private val present = BitSet(choose[6][45])

        private fun index(game: Long): Int {
            var k = 1
            var result = 0
            bits(game) { n, _ -> result += choose[k++][n] }
            return result
        }

        fun contains(game: Long) = present[index(game)]

        fun change(game: Long, add: Boolean) {
            val id = index(game)
            check(present[id] != add) { "G6 원본에 중복 또는 누락된 조합이 있습니다." }
            present.set(id, add)
            cost(game, change = if (add) 1 else -1)
        }

        fun cost(game: Long, initial: Boolean = false, change: Int = 0): Int {
            var total = 0
            bits(game) { a, afterA ->
                total += counts[1][a] * (if (initial) 1 else 3300)
                if (change != 0) counts[1][a] += change
                bits(afterA) { b, afterB ->
                    val ab = a + choose[2][b]
                    total += counts[2][ab] * (if (initial) 8 else 6900)
                    if (change != 0) counts[2][ab] += change
                    bits(afterB) { c, afterC ->
                        val abc = ab + choose[3][c]
                        total += counts[3][abc] * (if (initial) 32 else 470)
                        if (change != 0) counts[3][abc] += change
                        if (!initial) bits(afterC) { d, afterD ->
                            val abcd = abc + choose[4][d]
                            total += counts[4][abcd] * 3606
                            if (change != 0) counts[4][abcd] += change
                            bits(afterD) { e, _ ->
                                val abcde = abcd + choose[5][e]
                                total += counts[5][abcde] * 1140
                                if (change != 0) counts[5][abcde] += change
                            }
                        }
                    }
                }
            }
            return total
        }
    }

    private fun packet(rng: SplitMix64): LongArray {
        val balls = permutation(45, rng)
        val games = LongArray(TEN)
        var pos = 0
        for (i in 0..5) for (j in 0 until i) {
            val shared = 1L shl balls[pos++]
            games[i] = games[i] or shared
            games[j] = games[j] or shared
        }
        for (i in 0..5) games[i] = games[i] or (1L shl balls[pos++])
        for (i in 6..9) repeat(6) { games[i] = games[i] or (1L shl balls[pos++]) }
        for (i in 1 until TEN) {
            val j = rng.below(i + 1)
            val tmp = games[i]
            games[i] = games[j]
            games[j] = tmp
        }
        return games
    }

    private fun fill(pool: LongArray, exposure: Exposure, seed: Long): Int {
        val rng = SplitMix64(seed xor 0x74696D65646C3530L)
        var attempts = 0
        for (start in pool.indices step TEN) {
            var best = Int.MAX_VALUE
            repeat(PACKET_TRIALS) {
                var games: LongArray
                do {
                    games = packet(rng)
                    attempts += TEN
                } while (games.any { exposure.contains(it) })
                val cost = games.sumOf { exposure.cost(it, initial = true) }
                if (cost < best) {
                    best = cost
                    games.copyInto(pool, start)
                }
            }
            for (i in start until start + TEN) exposure.change(pool[i], true)
        }
        return attempts
    }

    private fun refine(pool: LongArray, exposure: Exposure, profile: Profile, seed: Long) {
        val scores = IntArray(PACKETS) { profile.packetScore(pool, it * TEN) }
        val top = scores.indices.sortedByDescending { scores[it] }.take(FROZEN)
        val threshold = scores[top.last()]
        val frozen = BooleanArray(PACKETS)
        for (index in top) frozen[index] = true
        val original = LongArray(TEN)
        val current = IntArray(TEN)
        val proposed = IntArray(TEN)
        val changed = IntArray(TEN)
        for ((pass, budget) in budgets.withIndex()) {
            val rng = SplitMix64(seed xor (0x47415244454E4530L + pass))
            for (p in permutation(PACKETS, rng)) {
                if (frozen[p]) continue
                val start = p * TEN
                pool.copyInto(original, 0, start, start + TEN)
                for (game in original) exposure.change(game, false)
                for (i in original.indices) current[i] = exposure.cost(original[i])
                trial@ for (step in 0 until budget) {
                    val a = 1L shl rng.below(45)
                    val b = 1L shl rng.below(45)
                    if (a == b) continue
                    val flip = a or b
                    var n = 0
                    var delta = 0
                    for (i in original.indices) {
                        val game = pool[start + i]
                        if ((game and flip).countOneBits() != 1) continue
                        val next = game xor flip
                        if (exposure.contains(next)) continue@trial
                        changed[n++] = i
                        proposed[i] = exposure.cost(next)
                        delta += proposed[i] - current[i]
                    }
                    if (delta < 0) for (k in 0 until n) {
                        val i = changed[k]
                        pool[start + i] = pool[start + i] xor flip
                        current[i] = proposed[i]
                    }
                }
                // G6는 최초 상위 26묶음의 구성과 경계 점수를 보존한다.
                if (profile.packetScore(pool, start) >= threshold) original.copyInto(pool, start)
                for (i in start until start + TEN) exposure.change(pool[i], true)
            }
        }
    }

    fun generate(history: List<List<Int>>, seed: Long): Result {
        require(history.size >= HISTORY) { "균형형 G6 생성에는 직전 312회 당첨 이력이 필요합니다." }
        val profile = Profile(history)
        val pool = LongArray(PACKETS * TEN)
        val exposure = Exposure()
        val attempts = fill(pool, exposure, seed)
        refine(pool, exposure, profile, seed)

        val tie = SplitMix64(seed xor 0x5532363047524336L)
        val shuffled = IntArray(pool.size) { it }
        for (i in shuffled.indices) {
            val j = i + tie.below(shuffled.size - i)
            val tmp = shuffled[i]
            shuffled[i] = shuffled[j]
            shuffled[j] = tmp
        }
        val penalties = IntArray(pool.size) { profile.penalty(pool[it]) }
        val order = shuffled.sortedBy { penalties[it] }
        return Result(pool.toList(), order, shortlist(order, seed), attempts)
    }

    private fun shortlist(order: List<Int>, seed: Long): List<Int> {
        val strata = SplitMix64(seed xor 0x53454C4341534502L)
        val limit = minOf(order.size, SHORTLIST * STRIDE)
        val size = minOf(limit, SHORTLIST)
        return List(size) { i ->
            val start = i * limit / size
            val end = (i + 1) * limit / size
            order[start + strata.below(end - start)]
        }
    }

    fun extend(pool: List<Long>, order: List<Int>, ranked: List<Int>, seed: Long, unavailable: Set<Long>): List<Int> {
        val remaining = ranked.count { pool[it] !in unavailable }
        val candidates = if (remaining >= LottoBatchCoverage.PORTFOLIO_SIZE) ranked else
            shortlist(order.filter { pool[it] !in unavailable }, seed)
        return compress(pool, candidates, seed, unavailable)
    }

    private fun simulatedWins(games: LongArray, seed: Long): Array<LongArray> {
        val rng = SplitMix64(seed xor 0x4356524D43514232L)
        // 기존 실험의 앞선 세 모의 추첨 구간과 동일하게 난수를 소비한다.
        repeat(512) {
            var mask = 0L
            while (mask.countOneBits() < 6) mask = mask or (1L shl rng.below(45))
        }
        repeat(1024) { i ->
            rng.below(if (i < 512) 260 else 156)
            repeat(3) { k ->
                rng.below(39 - k)
                rng.below(6 - k)
            }
        }
        val balls = Array(games.size) { i ->
            val values = LongArray(6)
            var index = 0
            bits(games[i]) { b, _ -> values[index++] = 1L shl b }
            values
        }
        val wins = Array(games.size) { LongArray(TRIALS / 64) }
        repeat(TRIALS) { trial ->
            var draw = 0L
            while (draw.countOneBits() < 6) {
                draw = draw or balls[rng.below(games.size)][rng.below(6)]
            }
            for (i in games.indices) if ((games[i] and draw).countOneBits() >= 3) {
                val word = trial / 64
                wins[i][word] = wins[i][word] or (1L shl (trial % 64))
            }
        }
        return wins
    }

    private fun chooseTen(cost: Array<IntArray>, wins: Array<LongArray>, used: BooleanArray, size: Int): IntArray {
        val sum = IntArray(used.size)
        val covered = LongArray(TRIALS / 64)
        val picked = IntArray(size)
        for (step in picked.indices) {
            var best = Int.MAX_VALUE
            var next = -1
            for (i in used.indices) {
                if (used[i]) continue
                var value = sum[i]
                if (step < PINNED) for (word in covered.indices) {
                    value -= WEIGHT * (wins[i][word] and covered[word].inv()).countOneBits()
                }
                if (value < best) {
                    best = value
                    next = i
                }
            }
            require(next >= 0) { "이번 회차 균형형 후보에 새 조합이 부족합니다." }
            picked[step] = next
            used[next] = true
            for (i in sum.indices) sum[i] += cost[next][i]
            for (word in covered.indices) covered[word] = covered[word] or wins[next][word]
        }
        repeat(6) {
            var best = 0
            var slot = -1
            var next = -1
            for (k in PINNED until picked.size) {
                val current = picked[k]
                val held = sum[current] - cost[current][current]
                for (i in used.indices) if (!used[i]) {
                    val delta = sum[i] - cost[current][i] - held
                    if (delta < best) {
                        best = delta
                        slot = k
                        next = i
                    }
                }
            }
            if (slot < 0) return picked
            val previous = picked[slot]
            used[previous] = false
            used[next] = true
            picked[slot] = next
            for (i in sum.indices) sum[i] += cost[next][i] - cost[previous][i]
        }
        return picked
    }

    // 저장 단위는 20게임이다. 앞 10게임을 확정한 다음 이들을 제외하고 뒤 10게임을 고른다.
    fun compress(pool: List<Long>, ranked: List<Int>, seed: Long, unavailable: Set<Long>): List<Int> {
        if (ranked.isEmpty()) return emptyList()
        require(ranked.size <= SHORTLIST && ranked.distinct().size == ranked.size)
        val games = LongArray(ranked.size) { pool[ranked[it]] }
        val used = BooleanArray(games.size) { games[it] in unavailable }
        val count = minOf(LottoBatchCoverage.PORTFOLIO_SIZE, used.count { !it })
        val wins = simulatedWins(games, seed)
        val costs = Array(games.size) { i ->
            IntArray(games.size) { j -> LottoBatchCoverage.overlapCost((games[i] and games[j]).countOneBits()) }
        }
        return buildList {
            while (size < count) {
                val picked = chooseTen(costs, wins, used, minOf(TEN, count - size))
                for (index in picked) add(ranked[index])
            }
        }
    }
}
