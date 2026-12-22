package com.habittracker.data.lotto

import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import java.util.SplittableRandom
import kotlin.math.abs
import kotlin.math.min
import kotlin.math.roundToInt

internal enum class PensionLabMethod(val id: String, val label: String) {
    PORTFOLIO("310138435241", "실험 1"),
    RANK("820004447280", "실험 2"),
    UNIFORM("uniform", "무작위"),
}

// 실험 원본과 같이 회차는 1부터, 여섯 자리는 왼쪽부터 0..5로 센다.
internal class PensionLaboratoryNumbers(private val draws: List<PensionLotteryDrawEntity>) {
    private val round = draws.size + 1
    private val history = Array(round) { IntArray(6) }

    init {
        require(round >= 18)
        draws.forEachIndexed { index, draw ->
            require(draw.roundNo == round - 1 - index && draw.winningNumber.all { it in '0'..'9' })
            history[draw.roundNo] = IntArray(6) { draw.winningNumber[it].digitToInt() }
        }
    }

    val uniformSeed = mix(2026122099L + 1000003L * round)

    fun settings() = mapOf(
        "implementation" to "pension-laboratory-v1",
        "reference" to "pension-18487575-pairs-v1",
        "310138435241" to listOf(parentSettings, portfolioSettings).map { it.toList() },
        "820004447280" to listOf(rankSettings, intervalSettings, voteSettings, frequencySettings, relationSettings).map { it.toList() },
        "uniform" to "SplittableRandom-no-replacement",
        "seed" to uniformSeed.toString(),
    )

    fun generate(): Map<PensionLabMethod, List<String>> {
        val random = SplittableRandom(uniformSeed)
        val control = linkedSetOf<String>()
        while (control.size < 4) control += random.nextInt(1_000_000).toString().padStart(6, '0')
        return mapOf(
            PensionLabMethod.PORTFOLIO to portfolio(),
            PensionLabMethod.RANK to rankedFour(),
            PensionLabMethod.UNIFORM to control.toList(),
        )
    }

    private fun mix(value: Long): Long {
        var x = value + 0x9e3779b97f4a7c15UL.toLong()
        x = (x xor (x ushr 30)) * 0xbf58476d1ce4e5b9UL.toLong()
        x = (x xor (x ushr 27)) * 0x94d049bb133111ebUL.toLong()
        return x xor (x ushr 31)
    }

    private fun mod(value: Int) = Math.floorMod(value, 10)
    private fun distance(a: Int, b: Int) = abs(a - b).let { min(it, 10 - it) }
    private fun IntArray.number() = joinToString("")
    private fun IntArray.same(other: IntArray) = indices.count { this[it] == other[it] }

    // 310138435241. 18487575의 첫 네 번호를 발급 기록이나 품절 교체 없이 계산한다.
    private fun portfolio(): List<String> {
        val generator = PensionCase18487575(draws)
        val first = generator.pair(1, null, emptySet())
        val base = (first + generator.pair(3, first.last(), first.toSet())).map { number ->
            IntArray(6) { number[it].digitToInt() }
        }
        val past = draws.mapTo(hashSetOf()) { it.winningNumber }
        val alternatives = parentNumbers(base, past).filter { x -> base.none { it.contentEquals(x) } }
        val pool = base + alternatives.take(2)
        check(pool.size == 6) { "${round}회 실험 1 대체 후보가 두 세트에 미달합니다." }
        val g = portfolioSettings
        val transition = Array(6) { feature310(it, 60) }
        val scores = pool.mapIndexed { index, x ->
            val info = IntArray(20)
            info[0] = if (index < 4) 1 else 0
            info[3] = x.same(history[round - 2])
            info[6] = x.indices.sumOf { p -> (0 until p).count { x[it] == x[p] } }
            info[15] = x.indices.sumOf { transition[it][x[it]] } / 50
            info[18] = x.indices.count { x[it] == history[round - 1][(it + 1) % 6] }
            info[19] = x.count { it % 2 == 1 }
            var score = g[index] % 81 - 40
            for (k in 0..5) score += info[g[6 + k] % 20] * (g[12 + k] % 15 - 7)
            if (index >= 4) score += g[19] % 151 - 75
            score
        }
        var best = Int.MIN_VALUE
        var selected: List<IntArray>? = null
        for (mask in 0 until (1 shl pool.size)) {
            if (mask.countOneBits() != 4) continue
            val indices = pool.indices.filter { mask and (1 shl it) != 0 }
            val batch = indices.map { pool[it] }.sortedBy { it[5] }
            if (batch.zipWithNext().any { (a, b) -> a[5] >= b[5] || a.same(b) > 3 }) continue
            val overlap = (0..5).sumOf { p -> 4 - batch.map { it[p] }.distinct().size }
            val score = indices.sumOf { scores[it] } - overlap * (g[18] % 21 - 7)
            if (score > best) {
                selected = batch
                best = score
            }
        }
        return checkNotNull(selected) { "${round}회 실험 1의 유효한 네 세트가 없습니다." }.map { it.number() }
    }

    // 100005859455의 고정 설정. 기존 네 세트 중 두 세트를 유지한 뒤 나머지 자리를 채운다.
    private fun parentNumbers(base: List<IntArray>, past: Set<String>): List<IntArray> {
        val g = parentSettings
        val order = IntArray(4) { it }
        var shuffle = g[0] % 24
        for (i in 3 downTo 1) {
            val j = shuffle % (i + 1)
            order[i] = order[j].also { order[j] = order[i] }
            shuffle /= i + 1
        }
        val numbers = List(4) { IntArray(6) }
        val taken = Array(6) { BooleanArray(10) }
        val features = Array(6) { p -> Array(2) { feature310(p, g[6 + p * 4 + it] % 96) } }
        order.forEachIndexed { index, slot ->
            val x = numbers[slot]
            for (p in 5 downTo 0) {
                val original = base[slot][p]
                val offset = 6 + p * 4
                val y = g[offset + 3] % 15 - 7
                val w = (g[offset + 2] % 15 - 7).let { if (it == 0 && y == 0) 1 else it }
                val seed = mix(g[33] + round * 100003L + slot * 613L + p * 23L)
                x[p] = if (index < 1 + g[4] % 3) original else (0..9).maxBy { d ->
                    if (p == 5 && taken[p][d]) return@maxBy Int.MIN_VALUE
                    var score = w * features[p][0][d] + y * features[p][1][d]
                    if (taken[p][d]) score -= 150 + g[32] % 900
                    if (base.any { it[p] == d }) score -= g[30] % 360
                    if (d == original) score += g[31] % 500
                    if (p < 5 && d == x[p + 1]) score += g[34] % 221 - 110
                    score * 32 + ((seed ushr (6 * d)).toInt() and 31)
                }
                taken[p][x[p]] = true
            }
        }
        val sorted = numbers.sortedBy { it[5] }
        sorted.forEachIndexed { index, x ->
            val start = 10 * x[0] + x[1]
            val left = sorted.getOrNull(index - 1)
            check((0..99).any { step ->
                val front = (start + 37 * step) % 100
                x[0] = front / 10
                x[1] = front % 10
                x.number() !in past && (left == null || x.same(left) <= 3)
            }) { "${round}회 실험 1 후보의 앞 두 자리를 배치할 수 없습니다." }
        }
        return sorted
    }

    private fun feature310(p: Int, feature: Int): IntArray {
        val n = min(round - 1, widths310[feature % 8])
        val raw = DoubleArray(10)
        val prev = history[round - 1][p]
        val adj = (p + 1) % 6
        val other = (p + 3) % 6
        for (age in 1..n) {
            val i = round - age
            val d = history[i][p]
            val t = (n - age + 1).toDouble() / n
            val old = history[i - 1][p]
            when (feature / 8) {
                0 -> raw[d] += 1.0
                1 -> raw[d] += t * t * t
                2 -> if (raw[d] == 0.0) raw[d] = (n + 1 - age).toDouble()
                3 -> raw[d] += if (age <= n / 3) 2.0 else -1.0
                4 -> raw[mod(d + 5)] += t
                5 -> if (i > 1 && old == prev) raw[d] += 1 + t
                6 -> if (i > 1) raw[mod(prev + d - old)] += t
                7 -> if (i > 1 && history[i - 1][adj] == history[round - 1][adj]) raw[d] += 1 + t
                8 -> if (i > 1) raw[mod(d + history[round - 1][other] - history[i - 1][other])] += t
                9 -> if (i > 1) {
                    val cost = 1 + (0..5).sumOf { j ->
                        distance(history[i - 1][j], history[round - 1][j]) * (if (j == p) 2 else 1)
                    }
                    raw[d] += 10.0 / (cost * cost)
                }
                10 -> if (i > 2 && mod(old - history[i - 2][p]) == mod(prev - history[round - 2][p])) {
                    raw[mod(prev + d - old)] += 1 + t
                }
                11 -> if (i > 2) {
                    val cost = 1 + 2 * distance(old, prev) + distance(history[i - 2][p], history[round - 2][p])
                    raw[d] += t / (cost * cost)
                }
            }
        }
        val low = raw.min()
        val span = raw.max() - low
        return IntArray(10) { if (span < 1e-10) 0 else (100 * (raw[it] - low) / span).roundToInt() }
    }

    // 820004447280은 12단계 0번 변형이다. 선택된 원본은 출현 간격(0)과 세 방식의 투표(2)다.
    private fun rankedFour(): List<String> {
        val g = rankSettings
        val spans = intArrayOf(10, 20, 40, 156)
        val counts = Array(6) { IntArray(10) }
        for (r in maxOf(18, round - spans.last()) until round) {
            val original = originalRanks(r)
            for (p in 0..5) {
                if (r >= round - spans[g[6 + p] % 4]) counts[p][original[p].indexOf(history[r][p])]++
            }
        }
        val original = originalRanks(round)
        val digits = Array(6) { p ->
            val scores = IntArray(10)
            original[p].forEachIndexed { k, d ->
                scores[d] = (9 - k) * (g[12 + p] % 20) + counts[p][k] * (g[18 + p] % 100)
            }
            rank(scores, g, round, p, g[31] % 5)
        }

        // 자리별 상위 두 숫자로 만든 64개를 인접 자리 동시 출현과 앞서 뽑은 세트와의 차이로 선발한다.
        val candidates = Array(64) { mask -> IntArray(6) { p -> digits[p][(mask shr p) and 1] } }
        val scores = IntArray(64) { mask ->
            val x = candidates[mask]
            var score = (mix(seed(g, round, 7) + mask).toULong() % 17UL).toInt()
            for (p in 0..5) {
                if (mask and (1 shl p) != 0) score += g[35 + p] % 121 - 78
                if (p == 0) continue
                if (x[p - 1] == x[p]) score += g[44] % 61 - 30
                score += (g[41] % 15 - 7) * together(round, p - 1, p, x[p - 1], x[p])
            }
            score
        }
        return List(4) {
            val winner = scores.indices.maxBy { scores[it] }
            scores[winner] = -100_000_000
            for (i in scores.indices) scores[i] += (g[45] % 35 - 6) * (i xor winner).countOneBits()
            candidates[winner].number()
        }
    }

    private fun seed(g: IntArray, r: Int, p: Int) = mix(g[47] + r * 1000003L + p * 613L)

    private fun rank(scores: IntArray, g: IntArray, r: Int, p: Int, fluctuation: Int): IntArray {
        val bits = seed(g, r, p)
        val values = IntArray(10) { d ->
            val noise = ((bits ushr (6 * d)).toInt() and 63) - 32
            (scores[d] + fluctuation * noise) * 64 + noise
        }
        return values.indices.sortedByDescending { values[it] }.toIntArray()
    }

    private fun originalRanks(r: Int): Array<IntArray> {
        val related = relationRanks(r)
        return Array(6) { p ->
            val interval = intervalRanks(r, p)
            if (rankSettings[p] % 5 == 0) interval else {
                val g = voteSettings
                val scores = IntArray(10)
                listOf(interval, frequencyRanks(r, p), related[p]).forEachIndexed { j, order ->
                    val weight = 1 + g[j * 6 + p] % 13
                    order.forEachIndexed { k, d -> scores[d] += weight * (100 / (1 + k)) }
                }
                rank(scores, g, r, p, g[29] % 4)
            }
        }
    }

    private fun intervalRanks(r: Int, p: Int): IntArray {
        val g = intervalSettings
        val feature = feature820(r, p, g[18 + p] % 48)
        val scores = IntArray(10) { d ->
            var age = 1
            while (age < r && history[r - age][p] != d) age++
            var last = -1
            var sum = 0
            var close = 0
            var repeated = 0
            var seen = 0
            for (i in r - 1 downTo maxOf(1, r - 156)) {
                if (history[i][p] != d) continue
                if (last != -1) {
                    val gap = last - i
                    sum += gap
                    if (abs(gap - age) <= 1) close++
                    if (gap == 1) repeated++
                }
                last = i
                seen++
            }
            val gaps = maxOf(0, seen - 1)
            val nearby = 100 * (close + 1) / (gaps + 3)
            val extra = when (g[p] % 4) {
                0 -> min(age, 45) * 2
                1 -> 100 - 4 * min(25, abs(age - (sum + 20) / (gaps + 2)))
                2 -> nearby
                else -> (repeated + 1) * 100 / (seen + 2) + (if (age == 1) 40 else 0)
            }
            nearby * (g[6 + p] % 15 - 7) + extra * (g[12 + p] % 11 - 5) + feature[d] * (g[24 + p] % 9 - 4)
        }
        return rank(scores, g, r, p, g[30] % 9)
    }

    private fun frequencyRanks(r: Int, p: Int): IntArray {
        val g = frequencySettings
        val a = feature820(r, p, 18 + g[p] % 6)
        val b = feature820(r, p, g[6 + p] % 24)
        val y = g[18 + p] % 15 - 7
        val x = (g[12 + p] % 15 - 7).let { if (it == 0 && y == 0) 1 else it }
        val scores = IntArray(10) { d ->
            x * a[d] + y * b[d] + (if (d == history[r - 1][p]) g[24 + p] % 241 - 120 else 0)
        }
        return rank(scores, g, r, p, g[30] % 8)
    }

    private fun relationRanks(r: Int): Array<IntArray> {
        val g = relationSettings
        val order = Array(6) { IntArray(10) }
        val start = g[0] % 6
        val step = if (g[1] % 2 == 1) 1 else 5
        for (i in 0..5) {
            val p = (start + i * step) % 6
            val k = (p + step * 5) % 6
            val q = if (i == 0) p else (start + (g[p + 2] % i) * step) % 6
            val feature = feature820(r, p, g[8 + p] % 72)
            val scores = IntArray(10) { d ->
                var score = feature[d] * (g[p + 14] % 9 - 4)
                if (i > 0) {
                    val delta = mod(history[r - 1][p] - history[r - 1][q])
                    val similarity = 5 - distance(mod(d - order[q][0]), delta)
                    score += (g[20 + p] % 17 - 8) * similarity * 15
                    score += together(r, k, p, order[k][0], d) * (g[27] % 41 - 20)
                    score += together(r, q, p, order[q][0], d) * (g[28] % 41 - 20)
                }
                score
            }
            order[p] = rank(scores, g, r, p, g[29] % 12)
        }
        return order
    }

    private fun together(r: Int, p: Int, q: Int, u: Int, v: Int): Int {
        var count = 0
        for (i in maxOf(1, r - 80) until r) {
            if (history[i][p] == u && history[i][q] == v) count += if (i > r - 16) 2 else 1
        }
        return count
    }

    private fun feature820(r: Int, p: Int, feature: Int): IntArray {
        val n = min(r - 1, widths820[feature % 6])
        val raw = IntArray(10)
        val prev = history[r - 1]
        val adj = (p + 1) % 6
        for (age in 1..n) {
            val i = r - age
            val x = history[i][p]
            val k = n - age + 1
            val old = history[i - 1]
            when (feature / 6) {
                0 -> raw[x]++
                1 -> raw[x] += k
                2 -> raw[x] += k * k
                3 -> raw[x] += if (age <= maxOf(1, n / 3)) 2 else -1
                4 -> if (i > 1 && old[p] == prev[p]) raw[x] += k
                5 -> if (i > 1) raw[mod(prev[p] + x - old[p])] += k
                6 -> if (i > 1 && prev[adj] == old[adj]) raw[x] += k
                7 -> if (i > 1 && old[p] == x) raw[x] += k
                8 -> if (i > 1) {
                    val cost = 1 + (0..5).sumOf { distance(prev[it], old[it]) }
                    raw[x] += 1024 / (cost * cost)
                }
                9 -> raw[x] += (0..5).count { it != p && x == history[i][it] }
                10 -> for (q in 0..5) if (p != q) raw[history[i][q]] += k
                11 -> for (q in 0..5) if (p != q) raw[mod(x + prev[q] - history[i][q])] += k
            }
        }
        val low = raw.min()
        val span = raw.max() - low
        return IntArray(10) { if (span == 0) 0 else (raw[it] - low) * 100 / span }
    }

    private companion object {
        val widths310 = intArrayOf(8, 14, 24, 36, 52, 78, 120, 252)
        val parentSettings = intArrayOf(
            11459,54601,23699,416,60139,38473,1895,36183,28937,56080,37360,32398,
            27895,18567,26121,4408,58809,37175,42850,60202,3656,39661,44689,56301,
            54385,22158,17334,46517,19706,45351,8233,23419,36897,30176,1888,51037,
        )
        val portfolioSettings = intArrayOf(
            4395,6138,23661,16290,34931,53978,30159,42026,24623,24435,28600,20578,
            54368,54651,61332,54918,10561,58820,9158,7454,10431,33934,17955,7753,
            9365,15296,17828,57239,22928,1249,3362,23632,9872,55752,34904,43556,
        )
        val widths820 = intArrayOf(5, 10, 20, 40, 96, 264)
        val rankSettings = intArrayOf(
            8580,59950,32087,58712,49910,13757,29698,29781,39743,17339,61667,37175,
            22864,11218,56769,55688,51042,16245,63602,37900,27112,54732,3602,40211,
            47500,29454,16057,3780,18101,36111,61591,28545,16603,702,12838,51665,
            24170,49623,49304,44275,11351,65028,52331,25146,29582,52220,13402,4301,
        )
        val intervalSettings = intArrayOf(
            40001,49511,961,46079,22078,20750,64229,48953,12668,1554,13044,41861,
            60839,54483,23982,10050,60790,51966,49469,24762,43507,37556,19183,63496,
            39189,45880,34714,32822,4563,16159,3654,2283,27068,64336,28783,56361,
            15479,23148,62226,13287,29867,21046,29294,43006,12593,27161,26305,59703,
        )
        val voteSettings = intArrayOf(
            16102,39740,42271,63607,4924,44898,19035,9048,53547,29042,34789,52444,
            3110,51649,8935,64235,48581,17381,23324,15118,58288,26576,31521,42713,
            16471,8217,3929,44456,42271,10955,6884,62894,5228,64039,43324,37591,
            14855,65151,42404,15212,14136,20475,3306,47590,36691,62722,64286,22759,
        )
        val frequencySettings = intArrayOf(
            32943,3463,55569,42431,57762,52877,24721,3904,2857,57039,37933,27286,
            65157,23440,60858,32312,33375,54337,56023,31638,30706,40280,13441,21831,
            21297,32422,26994,31874,17221,8165,37967,11569,57059,29754,58994,29870,
            36507,42771,44131,9075,44382,13297,2111,32011,46004,19220,3004,41243,
        )
        val relationSettings = intArrayOf(
            63061,426,45344,42305,49368,63092,22804,38299,59789,64400,63845,14115,
            18754,47135,51760,48531,21026,45666,27963,35346,7745,47821,33849,2408,
            45926,11062,41747,4222,36575,60824,25318,14678,55754,26542,32973,61935,
            48518,58787,37078,32276,1101,48200,24364,3634,28320,49455,48011,2047,
        )
    }
}
