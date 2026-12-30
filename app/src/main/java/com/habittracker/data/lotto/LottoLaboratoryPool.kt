package com.habittracker.data.lotto

import java.math.BigInteger
import kotlin.math.abs
import kotlin.math.ln
import kotlin.math.round
import kotlin.math.sqrt
import kotlin.random.Random

internal object LottoLaboratoryPool {
    const val SOURCE_LABEL = "실험실"
    const val SECOND_SOURCE_LABEL = "실험실 2"
    const val THIRD_SOURCE_LABEL = "실험실 3"
    private const val poolSize = 12_000
    private const val allCombinations = 8_145_060.0
    private const val fairFifth = 182_780.0 / allCombinations

    const val RAW_CASE = 10
    const val PRIMARY_PARENT = 1218
    const val COMPRESSION_CASE = 95998
    const val INITIAL_RANGE = 3_600
    const val INITIAL_SIZE = 160
    const val MIDDLE_SIZE = 48
    const val FINAL_SIZE = 10
    const val C5_TOP_SLOTS = 96
    const val C5_TRIALS = 16
    const val DONOR_TRIALS = 8
    const val RETAINED_SIZE = 11_400
    const val POLICY = "lotto-laboratory-case10-compression95998-v1"
    private const val previousPolicy = "lotto-laboratory-case759-compression1329-v1"
    private const val legacyPolicy = "lotto-laboratory-case405-v1"

    enum class Variant(val source: String, val policy: String, val parent: Int? = null, val retained: Int = 0) {
        ORIGINAL(SOURCE_LABEL, POLICY, PRIMARY_PARENT, RETAINED_SIZE),
        R5(SECOND_SOURCE_LABEL, LottoLaboratoryR5.POLICY),
        Q01241(SECOND_SOURCE_LABEL, LottoLaboratoryR5.Q_POLICY),
        Q01241_NO_RUN4(SECOND_SOURCE_LABEL, LottoLaboratoryR5.Q_NO_RUN4_POLICY),
        REVERSE_2162(THIRD_SOURCE_LABEL, LottoLaboratory2162.POLICY),
        REVERSE_2162_NO_RUN4(THIRD_SOURCE_LABEL, LottoLaboratory2162.NO_RUN4_POLICY),
        C5(SECOND_SOURCE_LABEL, "lotto-laboratory-case10-overlap50-c5-compression95998-v1", RAW_CASE, 6_000);

        val r5Compression: String? get() = when (this) {
            R5 -> LottoLaboratoryR5.COMPRESSION
            Q01241, Q01241_NO_RUN4 -> LottoLaboratoryR5.Q_COMPRESSION
            else -> null
        }

        val isQ01241: Boolean get() = this == Q01241 || this == Q01241_NO_RUN4
        val is2162: Boolean get() = this == REVERSE_2162 || this == REVERSE_2162_NO_RUN4

        fun excludesQ4Game(mask: Long): Boolean = this == Q01241_NO_RUN4 && LottoLaboratory2162.hasFourConsecutive(mask)

        companion object {
            fun forSource(source: String?) = when (source) {
                SOURCE_LABEL -> ORIGINAL
                SECOND_SOURCE_LABEL -> Q01241_NO_RUN4
                THIRD_SOURCE_LABEL -> REVERSE_2162_NO_RUN4
                else -> null
            }
            fun forPolicy(policy: String?) = entries.find { it.policy == policy }
        }
    }

    fun sourceForPolicy(policy: String?) = when (policy) {
        previousPolicy, legacyPolicy -> SOURCE_LABEL
        else -> Variant.forPolicy(policy)?.source
    }

    fun isPolicy(policy: String?) = sourceForPolicy(policy) != null

    data class Result(val raw: LottoHedgePool.Result, val order: List<Long>, val variant: Variant,
        val q01241: LottoLaboratoryR5.Q01241? = null)
    data class Compression(val initial: List<Long>, val middle: List<Long>, val final: List<Long>)

    fun generate(history: List<List<Int>>, seed: Long): Result = generate(history, seed, Variant.ORIGINAL)

    fun generate(history: List<List<Int>>, seed: Long, variant: Variant, targetRoundNo: Int = history.size + 1,
        companions: List<Long> = emptyList()): Result {
        if (variant.r5Compression != null) return LottoLaboratoryR5.generate(history, seed, targetRoundNo, variant, companions)
        if (variant.is2162) return LottoLaboratory2162.generate(history, seed, targetRoundNo, variant)
        require(history.size >= 312) { "실험실은 이전 로또 당첨번호 312회가 필요합니다." }
        require(history.take(312).all { row -> row.size == 6 && row.distinct().size == 6 && row.all { it in 1..45 } }) {
            "실험실의 당첨번호 이력에 잘못된 번호가 있습니다."
        }
        val sampler = BankSampler()
        val app = LottoHedgePool.generate(history, seed).masks
        val appMasks = app.toHashSet()
        val focus = LottoHedgePool.jointFocus(history.take(156))
        val longFocus = LottoHedgePool.jointFocus(history.take(312))
        val recent = numberFrequency(history.take(52))
        val previous = numberFrequency(history.drop(52).take(104))
        val narrow = (1..45).filter { bit(it) and focus != 0L }
            .sortedWith(compareByDescending<Int> { 2 * recent[it] + previous[it] }.thenBy { it })
            .take(12).fold(0L) { mask, number -> mask or bit(number) }
        val widePanel = Panel(focus)
        val narrowPanel = Panel(narrow)
        val case52 = buildCase52(app, widePanel, narrowPanel, seed)
        val case242 = case52.shuffled(Random(seed xor 0x477D1923L)).take(11_640).toMutableList()
        val seen242 = case242.toHashSet()
        case242 += app.filterNot(seen242::contains).shuffled(Random(seed xor 0x5725D4AL)).take(360)
        require(case242.size == poolSize)
        val case51 = buildCase51(app, Panel(longFocus), seed)
        val case248 = buildCase248(case242, appMasks, case51, narrowPanel, seed)
        val base = fillFromBank(emptyList(), sampler.build(Random(seed xor 0x734AAE29L xor 0x5E777FB9C330F1B7L), poolSize) { i, random ->
            widePanel.sample(if (i % 2 == 0) 2 else 5, random)
        })
        val case405 = merge(sampler, case248, case52, 80, 90, 5, seed xor (3 * 0x8AD6737C51L)) { _, left, right, random ->
            crossover(left.random(random), right.random(random), random)
        }
        val case749 = merge(sampler, case242, app, 98, 50, 45, seed xor (4 * 0x8AD6737C51L)) { i, _, _, random ->
            if (i % 4 < 2) narrowPanel.sample(if (i % 4 == 0) 2 else 4, random)
            else widePanel.sample(if (i % 4 == 2) 3 else 5, random)
        }

        val historyIndex = HistoryIndex(history.take(312))
        val reference = supportCounts(listOf(app, case242, case248, case405, case749, case52))
        val commonBank = interleaveDistinct(listOf(case405, case749, app, case242, case248, case51, base), 24_000)
        val donorSeed = seed xor (5 * 0x239E17B31L) xor 0xD54FFE2DL
        val donors = rank(commonBank, breakTiesByMask = false) { mask ->
            val hits = historyIndex.hits(mask)
            noise(mask, donorSeed) + .7 * (.50 * hits.recent + .30 * hits.middle + .20 * hits.long) +
                .12 * (reference[mask] ?: 0)
        }
        val case230 = fillFromBank(rank(case405, breakTiesByMask = false) { mask ->
            val h = historyIndex.hits(mask)
            noise(mask, seed xor 0x5D1E35DBL xor 0x32921CL) +
                .45 * (h.recent - .45 * h.middle - .55 * h.long)
        }.take(10_200), donors)
        val case880 = fillFromBank(rank(app, breakTiesByMask = false) { mask ->
            val h = historyIndex.hits(mask)
            noise(mask, seed xor (4 * 0x5D1E35DBL) xor 0x6B8A11L) + .48 * h.recent + .08 * h.long
        }.take(10_200), donors)

        val strata = sampler.build(Random(seed xor 0x23AF0936L), 17_000) { i, random ->
            if (i % 4 < 2) narrowPanel.sample(if (i % 4 == 0) 2 else 4, random)
            else widePanel.sample(if (i % 4 == 2) 2 else 5, random)
        }
        val mutation = sampler.build(Random(seed xor 0x23AF0936L xor 0xD921F6A1L), 17_000) { i, random ->
            val source = if (i % 2 == 0) case405 else case230
            val anchor = source.random(random)
            val replacements = 1 + i % 2
            sampleBits(anchor, 6 - replacements, random) or sampleBits(universe and anchor.inv(), replacements, random)
        }
        val scoreSeed = seed xor 0x9971CDD221L
        val stableScore: (Long) -> Double = { mask ->
            val h = historyIndex.hits(mask)
            noise(mask, scoreSeed xor 0xC2083L) + .58 * h.stable + .10 * h.long
        }
        val bank759 = rank(strata) { mask ->
            noise(mask, scoreSeed xor 0xBAC1A2L) + .45 * (reference[mask] ?: 0) + .18 * historyIndex.hits(mask).middle
        }
        val case759 = fillFromBank(rank(case230, score = stableScore).take(10_800), bank759)
        val case988 = fillFromBank(rank(case230) { mask ->
            val h = historyIndex.hits(mask)
            noise(mask, scoreSeed xor 0x2BD0B1L) - .35 * (h.recent - h.middle - h.long * .02)
        }.take(11_880), rank(mutation) { mask ->
            val h = historyIndex.hits(mask)
            noise(mask, scoreSeed xor 0x10DCBAL) + .60 * h.stable + .10 * h.long - .15 * kotlin.math.abs((mask and narrow).countOneBits() - 2)
        })
        val case1218 = fillFromBank(rank(case880, score = stableScore).take(7_800), rank(strata) { mask ->
            val h = historyIndex.hits(mask)
            noise(mask, scoreSeed xor 0x25B7CEL) + .58 * (.43 * h.recent + .33 * h.middle + .24 * h.long)
        })
        val rawSeed = seed xor 0x845956EFL xor (2 * 0xBC01DECL)
        fun rawEvidence(h: HistoryIndex.Hits): Double =
            .58 * (.48 * h.recent + .31 * h.middle + .21 * h.long) - .12 * kotlin.math.abs(h.recent - h.middle)
        val retained = rank(case1218) { mask -> noise(mask, rawSeed) + rawEvidence(historyIndex.hits(mask)) }
            .take(RETAINED_SIZE)
        val rawDonors = rank((case759 + case230 + case880).distinct()) { mask ->
            val hits = historyIndex.hits(mask)
            noise(mask, rawSeed xor 0xA46CB5L) + .77 * rawEvidence(hits) + .13 * hits.stable
        }
        val case10 = fillFromBank(retained, rawDonors)
        val raw = if (variant == Variant.C5) supplementHalf(case10, seed, sampler) else case10
        val rankingSeed = seed xor 0x5911D7BB3L xor (3 * 0xA8A45D3FL)
        val order = rank(raw) { mask ->
            val hits = historyIndex.hits(mask)
            noise(mask, rankingSeed) + .43 * hits.recent - .18 * hits.middle + .12 * hits.long
        }
        val donorRecipe = if (variant == Variant.C5) mapOf("donorMethod" to "min-quad-repetition", "donorTrials" to DONOR_TRIALS)
            else mapOf("donorParents" to listOf(759, 230, 880))
        return Result(LottoHedgePool.Result(raw, mapOf(
            "policy" to variant.policy, "case" to RAW_CASE, "seed" to seed.toString(),
            "random" to if (variant == Variant.C5) "kotlin.random.Random/java.util.Random/java.util.SplittableRandom" else "kotlin.random.Random",
            "historyCount" to 312, "primaryParent" to variant.parent, "retainedSize" to variant.retained,
            "donorSize" to poolSize - variant.retained, "attempts" to sampler.attempts, "focusNumbers" to focusNumbers(focus),
            "narrowFocusNumbers" to focusNumbers(narrow),
        ) + donorRecipe), order, variant)
    }

    fun compress(order: List<Long>, seed: Long, reserved: Set<Long>): Compression =
        compress(order, seed, reserved, Variant.ORIGINAL)

    fun compress(order: List<Long>, seed: Long, reserved: Set<Long>, variant: Variant,
        q01241: LottoLaboratoryR5.Q01241? = null): Compression {
        if (variant.isQ01241) {
            // 원래 순위와 상위 192개 경계를 유지한 채 R5·M02682·최종 교체에서 같은 게임을 제외한다.
            val excluded = if (variant == Variant.Q01241_NO_RUN4)
                order.filterTo(reserved.toMutableSet(), variant::excludesQ4Game) else reserved
            return requireNotNull(q01241).compress(order, excluded)
        }
        if (variant == Variant.R5) return Compression(emptyList(), emptyList(), LottoLaboratoryR5.select(order, reserved))
        if (variant.is2162) {
            val indices = LottoLaboratory2162.select(order, reserved, FINAL_SIZE)
            check(indices.size == FINAL_SIZE) { "실험실 3의 10게임 묶음을 확보할 수 없습니다." }
            return Compression(emptyList(), emptyList(), indices.map(order::get))
        }
        val firstSeed = seed xor (3 * 0xDBF662AL) xor (10 * 0x1D2BA63L) xor (10 * 0x6216DBF3L)
        val initial = if (variant == Variant.C5) c5Initial(order, reserved, seed) else originalInitial(order, reserved, firstSeed)
        val middleSeed = firstSeed xor (8 * 0x41037BAL)
        val middle = selectBySum(initial, middleSeed)
        return Compression(initial, middle, selectByExposure(middle, middleSeed xor (38 * 0x74FB9263L)))
    }

    private fun originalInitial(order: List<Long>, reserved: Set<Long>, firstSeed: Long): List<Long> {
        val eligible = order.asSequence().filterNot(reserved::contains).take(INITIAL_RANGE).toList()
        check(eligible.size >= INITIAL_SIZE) { "실험실 ${COMPRESSION_CASE}번 압축 후보가 부족합니다." }
        return List(INITIAL_SIZE) { i ->
            val start = i * eligible.size / INITIAL_SIZE
            val end = (i + 1) * eligible.size / INITIAL_SIZE
            val offset = (mix(firstSeed xor i.toLong()).toULong() % (end - start).toULong()).toInt()
            eligible[start + offset]
        }
    }

    private val combinations = Array(46) { n -> IntArray(5) { k -> LottoHedgePool.choose(n, k) } }

    private fun numberIndices(mask: Long, into: IntArray) {
        var i = 0
        forEachNumber(mask) { into[i++] = it }
    }

    private fun quadScore(numbers: IntArray, counts: IntArray, add: Boolean): Int {
        var sum = 0
        for (d in 3..5) for (c in 2 until d) for (b in 1 until c) {
            val prefix = combinations[numbers[d]][4] + combinations[numbers[c]][3] + combinations[numbers[b]][2]
            for (a in 0 until b) {
                val index = prefix + numbers[a]
                sum += counts[index]
                if (add) counts[index]++
            }
        }
        return sum
    }

    private fun supplementHalf(case10: List<Long>, seed: Long, sampler: BankSampler): List<Long> {
        val shuffled = case10.toMutableList()
        java.util.Collections.shuffle(shuffled, java.util.Random(seed xor 0x52455441494EL))
        val pool = LinkedHashSet(shuffled.take(Variant.C5.retained))
        val counts = IntArray(combinations[45][4])
        val numbers = IntArray(6)
        for (mask in pool) {
            numberIndices(mask, numbers)
            quadScore(numbers, counts, true)
        }
        repeat(poolSize - pool.size) { slot ->
            val rng = java.util.SplittableRandom(mix(seed xor 0x554E49464F524DL xor slot.toLong()))
            var best = 0L
            var lowest = Int.MAX_VALUE
            var tested = 0
            while (tested < DONOR_TRIALS) {
                var mask = 0L
                while (mask.countOneBits() < 6) mask = mask or (1L shl rng.nextInt(45))
                sampler.recordAttempt()
                if (mask in pool) continue
                numberIndices(mask, numbers)
                val loss = quadScore(numbers, counts, false)
                if (loss < lowest) {
                    lowest = loss
                    best = mask
                }
                tested++
            }
            check(pool.add(best)) { "실험실 2 보강 후보가 중복되었습니다." }
            numberIndices(best, numbers)
            quadScore(numbers, counts, true)
        }
        return pool.toList()
    }

    class SplitMix64(private var state: Long) {
        fun below(size: Int): Int {
            val bound = size.toULong()
            val threshold = (0UL - bound) % bound
            var value: ULong
            do {
                state += 0x9E3779B97F4A7C15UL.toLong()
                value = mix(state).toULong()
            } while (value < threshold)
            return (value % bound).toInt()
        }
    }

    private class C5Exposure {
        private val triples = BooleanArray(combinations[45][3])
        private val pairs = IntArray(combinations[45][2])
        private val numbers = IntArray(6)

        // 번호쌍의 누적 재사용 횟수 차이(최대 15 × 159)보다 새 세 번호 조합 하나를 우선한다.
        fun score(mask: Long, add: Boolean): Int {
            numberIndices(mask, numbers)
            var fresh = 0
            var repeatedPairs = 0
            for (c in 1..5) for (b in 0 until c) {
                val pair = numbers[b] + combinations[numbers[c]][2]
                repeatedPairs += pairs[pair]
                if (add) pairs[pair]++
                val prefix = combinations[numbers[b]][2] + combinations[numbers[c]][3]
                for (a in 0 until b) {
                    val triple = numbers[a] + prefix
                    if (!triples[triple]) fresh++
                    if (add) triples[triple] = true
                }
            }
            return fresh * (15 * INITIAL_SIZE + 1) - repeatedPairs
        }
    }

    private fun c5Initial(order: List<Long>, reserved: Set<Long>, seed: Long): List<Long> {
        val upper = order.take(INITIAL_RANGE).filterNot(reserved::contains)
        val outer = order.drop(INITIAL_RANGE).filterNot(reserved::contains)
        check(upper.size + outer.size >= INITIAL_SIZE) { "실험실 2의 첫 160개를 채울 후보가 부족합니다." }
        val upperSlots = C5_TOP_SLOTS.coerceIn(maxOf(0, INITIAL_SIZE - outer.size), minOf(upper.size, INITIAL_SIZE))
        val exposure = C5Exposure()
        val rng = SplitMix64(seed xor 0x537472617461L xor 1L)
        val trials = IntArray(C5_TRIALS)
        val selected = ArrayList<Long>(INITIAL_SIZE)
        fun addStrata(group: List<Long>, slots: Int) {
            for (slot in 0 until slots) {
                val start = slot * group.size / slots
                val size = (slot + 1) * group.size / slots - start
                var best = 0L
                var bestScore = Int.MIN_VALUE
                for (i in 0 until minOf(C5_TRIALS, size)) {
                    var pos: Int
                    do { pos = rng.below(size) } while ((0 until i).any { trials[it] == pos })
                    trials[i] = pos
                    val mask = group[start + pos]
                    val score = exposure.score(mask, false)
                    if (score > bestScore) {
                        best = mask
                        bestScore = score
                    }
                }
                exposure.score(best, true)
                selected += best
            }
        }
        addStrata(upper, upperSlots)
        addStrata(outer, INITIAL_SIZE - upperSlots)
        return selected
    }

    private fun selectBySum(initial: List<Long>, seed: Long): List<Long> {
        val bins = Array(10) { mutableListOf<Long>() }
        for (mask in initial) {
            var sum = 0
            forEachNumber(mask) { sum += it + 1 }
            bins[((sum - 52) / 17).coerceIn(0, bins.lastIndex)] += mask
        }
        val offsets = IntArray(bins.size)
        val strides = IntArray(bins.size)
        for ((i, bin) in bins.withIndex()) {
            if (bin.isEmpty()) continue
            offsets[i] = (mix(seed xor ((i + 1) * 0xC556BD39L)).ushr(13) % bin.size).toInt()
            var stride = 15 + 3 * i
            while (gcd(stride, bin.size) != 1) stride++
            strides[i] = stride
        }
        val middle = ArrayList<Long>(MIDDLE_SIZE)
        for (pass in initial.indices) for (slot in bins.indices) {
            val i = (slot + 7) % bins.size
            val bin = bins[i]
            if (pass < bin.size) middle += bin[(offsets[i] + pass * strides[i]) % bin.size]
            if (middle.size == MIDDLE_SIZE) return middle
        }
        error("실험실 ${COMPRESSION_CASE}번 중간 압축 후보가 부족합니다.")
    }

    private tailrec fun gcd(a: Int, b: Int): Int = if (b == 0) a else gcd(b, a % b)

    private val sharedPrizeExposure = IntArray(7) { shared ->
        val unique = 6 - shared
        var total = 0
        for (common in 0..shared) for (left in 0..unique) for (right in 0..unique) {
            if (common + left >= 3 && common + right >= 3) {
                total += LottoHedgePool.choose(shared, common) * LottoHedgePool.choose(unique, left) *
                    LottoHedgePool.choose(unique, right) * LottoHedgePool.choose(33 + shared, 6 - common - left - right)
            }
        }
        total / 32
    }

    private fun selectByExposure(middle: List<Long>, seed: Long): List<Long> {
        val exposure = Array(middle.size) { i -> IntArray(middle.size) { j ->
            if (i == j) 0 else sharedPrizeExposure[(middle[i] and middle[j]).countOneBits()]
        } }
        val used = BooleanArray(middle.size)
        val total = IntArray(middle.size)
        val maximum = IntArray(middle.size)
        val jitter = IntArray(middle.size) { (mix(seed xor middle[it]).toULong() % 83UL).toInt() }
        val picks = IntArray(FINAL_SIZE) { slot ->
            val next = if (slot == 0) middle.size / 2 else middle.indices.asSequence().filterNot { used[it] }
                .minBy { 2 * maximum[it] + total[it] / 2 + jitter[it] }
            used[next] = true
            for (i in middle.indices) {
                total[i] += exposure[next][i]
                maximum[i] = maxOf(maximum[i], exposure[next][i])
            }
            next
        }
        var bestDelta = 0
        var swapSlot = -1
        var replacement = -1
        for ((slot, old) in picks.withIndex()) for (i in middle.indices) if (!used[i]) {
            val delta = total[i] - exposure[i][old] - total[old]
            if (delta < bestDelta) {
                bestDelta = delta
                swapSlot = slot
                replacement = i
            }
        }
        if (swapSlot >= 0) picks[swapSlot] = replacement
        return picks.map(middle::get)
    }

    private fun merge(sampler: BankSampler, a: List<Long>, b: List<Long>, sharedRate: Int, leftRate: Int, rightRate: Int, seed: Long,
        candidate: (Int, List<Long>, List<Long>, Random) -> Long): List<Long> {
        val aSet = a.toHashSet()
        val bSet = b.toHashSet()
        val random = Random(seed)
        val shared = a.filter(bSet::contains).shuffled(random)
        val left = a.filterNot(bSet::contains).shuffled(random)
        val right = b.filterNot(aSet::contains).shuffled(random)
        check(shared.isNotEmpty() && left.isNotEmpty() && right.isNotEmpty()) { "실험실 원본을 조합할 수 없습니다." }
        val bank = sampler.build(Random(seed xor 0xD9D058FFL), 10_000) { i, donorRandom ->
            candidate(i, left, right, donorRandom).takeUnless { it in aSet || it in bSet }
        }
        return fillFromBank(shared.take(shared.size * sharedRate / 100) + left.take(left.size * leftRate / 100) +
            right.take(right.size * rightRate / 100), bank.shuffled(Random(seed xor 0xA8118E3L)))
    }

    private fun crossover(left: Long, right: Long, random: Random): Long {
        val fresh = right and left.inv()
        return if (fresh.countOneBits() >= 3) sampleBits(left, 3, random) or sampleBits(fresh, 3, random)
        else sampleBits(left, 4, random) or sampleBits(universe and left.inv(), 2, random)
    }

    private class BankSampler {
        var attempts = 0
            private set

        fun recordAttempt() {
            attempts++
        }

        fun build(random: Random, size: Int, candidate: (Int, Random) -> Long?): List<Long> {
            val bank = LinkedHashSet<Long>(size)
            var bankAttempts = 0
            while (bank.size < size) {
                check(++bankAttempts <= 600_000) { "실험실 보충 후보 확보 실패. 확보 ${bank.size}개, 필요 ${size}개." }
                candidate(bank.size, random)?.let(bank::add)
            }
            attempts += bankAttempts
            return bank.toList()
        }
    }

    private fun fillFromBank(retained: List<Long>, bank: List<Long>): List<Long> {
        val pool = LinkedHashSet(retained)
        check(pool.size == retained.size && pool.size <= poolSize)
        for (mask in bank) {
            if (pool.size == poolSize) break
            pool.add(mask)
        }
        check(pool.size == poolSize) { "실험실 원본 후보가 ${pool.size}개입니다. ${poolSize}개가 필요합니다." }
        return pool.toList()
    }

    private fun interleaveDistinct(pools: List<List<Long>>, limit: Int): List<Long> {
        val result = LinkedHashSet<Long>(limit)
        for (index in 0 until poolSize) for (pool in pools) {
            result += pool[index]
            if (result.size == limit) return result.toList()
        }
        return result.toList()
    }

    private fun supportCounts(pools: List<List<Long>>): Map<Long, Int> = buildMap {
        for (pool in pools) for (mask in pool) put(mask, (get(mask) ?: 0) + 1)
    }

    private fun rank(pool: List<Long>, breakTiesByMask: Boolean = true, score: (Long) -> Double): List<Long> {
        val scores = pool.map(score)
        val ranking = compareByDescending<Int> { scores[it] }
        return pool.indices.sortedWith(if (breakTiesByMask) ranking.thenBy { pool[it] } else ranking).map(pool::get)
    }

    private inline fun forEachNumber(mask: Long, use: (Int) -> Unit) {
        var remaining = mask
        while (remaining != 0L) {
            use(remaining.countTrailingZeroBits())
            remaining = remaining and (remaining - 1)
        }
    }

    private class HistoryIndex(history: List<List<Int>>) {
        data class Hits(val recent: Double, val middle: Double, val long: Double) {
            val stable get() = minOf(recent, middle, long)
        }

        // Each triple has a 312-bit draw history. Unioning triples counts a draw once even when 4+ numbers match.
        private val byTriple = LongArray(45 * 45 * 45 * 5)
        private val periods = Array(3) { LongArray(5) }
        private val cache = HashMap<Long, Hits>()

        init {
            for ((index, row) in history.withIndex()) {
                val window = index / 64
                val bit = 1L shl (index % 64)
                val period = if (index < 52) 0 else if (index < 156) 1 else 2
                periods[period][window] = periods[period][window] or bit
                forEachTriple(row.fold(0L) { mask, n -> mask or LottoLaboratoryPool.bit(n) }) { triple ->
                    val offset = triple * 5 + window
                    byTriple[offset] = byTriple[offset] or bit
                }
            }
        }

        fun hits(mask: Long): Hits = cache.getOrPut(mask) {
            val hit = LongArray(5)
            forEachTriple(mask) { triple ->
                for (word in hit.indices) hit[word] = hit[word] or byTriple[triple * 5 + word]
            }
            val total = IntArray(3)
            for (period in total.indices) for (word in hit.indices) {
                total[period] += (hit[word] and periods[period][word]).countOneBits()
            }
            Hits(total[0].toDouble(), total[1] / 2.0, total[2] / 3.0)
        }

        private inline fun forEachTriple(mask: Long, use: (Int) -> Unit) {
            var a = mask
            while (a != 0L) {
                val x = a.countTrailingZeroBits()
                a = a and (a - 1)
                var b = a
                while (b != 0L) {
                    val y = b.countTrailingZeroBits()
                    b = b and (b - 1)
                    forEachNumber(b) { z -> use((x * 45 + y) * 45 + z) }
                }
            }
        }
    }

    private fun buildCase52(app: List<Long>, standard: Panel, narrow: Panel, seed: Long): List<Long> {
        val random = Random(seed xor 0xF593BB9DF23AC17L)
        val retained = app.mapIndexed { index, mask ->
            mask to (random.nextDouble() + if (index < 4_800) 0.6 else 0.0)
        }.sortedByDescending { it.second }.take(3_600).map { it.first }
        val probeRandom = Random(seed xor 0x607DE9118ABEL)
        val probes = probes(standard, countPerStratum = 24, random = probeRandom)
        val expected = probes.map { m -> retained.count { (it and m).countOneBits() == 3 } }
        val strata = tally(retained, narrow)
        val additions = poolSize - retained.size
        var bestScore = Double.NEGATIVE_INFINITY
        var best: LottoHedgePool.DonorMix? = null
        for (first in 0 until 6) for (second in first + 1..6) for (part in 2..18 step 2) {
            val firstCount = additions * part / 20
            val secondCount = additions - firstCount
            if (firstCount > narrow.capacity(first) - strata[first] ||
                secondCount > narrow.capacity(second) - strata[second]) continue
            var score = 0.0
            for ((i, probe) in probes.withIndex()) {
                val probeStratum = i / 24
                val k = (probe and narrow.focus).countOneBits()
                val matches = expected[i] + firstCount * narrow.exactThree[first][k] + secondCount * narrow.exactThree[second][k]
                val above = ((matches - 380.0) / 40.0).coerceIn(0.0, 1.0)
                val band = above * ((520.0 - matches) / 40.0).coerceIn(0.0, 1.0)
                val low = ((220.0 - matches) / 40.0).coerceIn(0.0, 1.0)
                score += standard.capacity(probeStratum) * (band + 0.15 * above - 0.12 * low)
            }
            if (score > bestScore) {
                best = LottoHedgePool.DonorMix(first, second, part)
                bestScore = score
            }
        }
        val mix = checkNotNull(best) { "실험실 52번 기반 원본에서 보충 비율을 정하지 못했습니다." }
        return fill(retained, narrow, mix, Random(seed xor 0x4D126FA1B5L), blockedComponents = true)
    }

    private fun buildCase51(app: List<Long>, panel: Panel, seed: Long): List<Long> {
        val retained = app.shuffled(Random(seed xor 0x93F82A16B1L)).take(9_000)
        val mix = LottoHedgePool.chooseDonorMix(tally(retained, panel), poolSize - retained.size)
        return fill(retained, panel, mix, Random(seed xor 0x2409B173L), blockedComponents = false)
    }

    private fun fill(retained: List<Long>, panel: Panel, mix: LottoHedgePool.DonorMix, random: Random,
        blockedComponents: Boolean): List<Long> {
        val pool = LinkedHashSet(retained)
        val firstCount = (poolSize - retained.size) * mix.firstParts / 20
        var attempts = 0
        while (pool.size < poolSize) {
            check(++attempts <= 500_000) { "실험실 기반 원본의 번호를 충분히 확보하지 못했습니다." }
            val slot = pool.size - retained.size
            val useFirst = if (blockedComponents) slot < firstCount else slot % 20 < mix.firstParts
            pool += panel.sample(if (useFirst) mix.first else mix.second, random)
        }
        return pool.toList()
    }

    private fun buildCase248(case242: List<Long>, app: Set<Long>, case51: List<Long>, panel: Panel, seed: Long): List<Long> {
        val caseSeed = seed xor 0x6E4217BDL
        val retained = case242.sortedByDescending { noise(it, caseSeed xor 0x498F17B2L) + if (it in app) 0.7 else 0.0 }
            .take(11_400)
        val retainedMask = retained.toHashSet()
        val probeRandom = Random(caseSeed xor 0x116D550EL)
        val reference = probes(panel, countPerStratum = 6, random = probeRandom).toMutableList()
        val seen = reference.toHashSet()
        while (reference.size < 64) {
            val probe = case242[probeRandom.nextInt(case242.size)]
            if (seen.add(probe)) reference += probe
        }
        val eligible = mutableListOf<Long>()
        val penalized = mutableListOf<Long>()
        for (probe in reference) {
            val projected = retained.count { (it and probe).countOneBits() == 3 } + 600 * fairFifth
            if (projected in 335.0..470.0) eligible += probe
            if (projected >= 495.0) penalized += probe
        }
        val donors = case51.shuffled(Random(caseSeed xor (2L * 0x3BB69B223L)))
            .asSequence().filterNot(retainedMask::contains).take(1_700)
            .map { mask ->
                val score = noise(mask, caseSeed xor 0x92BC5AL) +
                    0.09 * eligible.count { (it and mask).countOneBits() == 3 } -
                    0.075 * penalized.count { (it and mask).countOneBits() == 3 }
                mask to score
            }.sortedWith(compareByDescending<Pair<Long, Double>> { it.second }.thenBy { it.first })
            .take(600).map { it.first }.toList()
        check(donors.size == 600) { "실험실 248번 기반 원본의 보충 번호를 확보하지 못했습니다." }
        return retained + donors
    }

    private fun probes(panel: Panel, countPerStratum: Int, random: Random): List<Long> {
        val distinct = linkedSetOf<Long>()
        for (k in 0..6) {
            val limit = distinct.size + countPerStratum
            while (distinct.size < limit) distinct += panel.sample(k, random)
        }
        return distinct.toList()
    }

    private fun tally(pool: List<Long>, panel: Panel): IntArray =
        IntArray(7).also { counts -> pool.forEach { counts[(it and panel.focus).countOneBits()]++ } }

    private fun numberFrequency(history: List<List<Int>>): IntArray =
        IntArray(46).also { counts -> history.forEach { row -> row.forEach { counts[it]++ } } }

    private fun bit(number: Int) = 1L shl (number - 1)
    private val universe = (1L shl 45) - 1
    private fun focusNumbers(mask: Long) = (1..45).filter { bit(it) and mask != 0L }

    private fun sampleBits(mask: Long, size: Int, random: Random): Long {
        var remaining = mask
        var selected = 0L
        repeat(size) {
            var bitset = remaining
            repeat(random.nextInt(remaining.countOneBits())) { bitset = bitset and (bitset - 1) }
            val bit = bitset and -bitset
            remaining = remaining xor bit
            selected = selected or bit
        }
        return selected
    }

    private fun noise(mask: Long, seed: Long): Double = mix(mask xor seed).ushr(11).toDouble() / 9_007_199_254_740_992.0

    private fun mix(input: Long): Long {
        var value = input
        value = (value xor (value ushr 30)) * 0xBF58476D1CE4E5B9UL.toLong()
        value = (value xor (value ushr 27)) * 0x94D049BB133111EBUL.toLong()
        return value xor (value ushr 31)
    }

    private class Panel(val focus: Long) {
        private val inside = focusNumbers(focus).map(::bit).toLongArray()
        private val outside = focusNumbers(focus.inv()).map(::bit).toLongArray()
        fun capacity(h: Int) = LottoHedgePool.choose(inside.size, h) * LottoHedgePool.choose(outside.size, 6 - h)
        fun sample(h: Int, random: Random) = LottoHedgePool.ticket(inside, outside, h, random)
        val exactThree = Array(7) { h -> DoubleArray(7) { k ->
            var combinations = 0L
            for (x in 0..3) {
                combinations += LottoHedgePool.choose(k, x).toLong() * LottoHedgePool.choose(inside.size - k, h - x) *
                    LottoHedgePool.choose(6 - k, 3 - x) * LottoHedgePool.choose(outside.size - 6 + k, 3 - h + x)
            }
            combinations.toDouble() / capacity(h)
        } }
    }
}

internal object LottoLaboratoryR5 {
    const val POLICY = "lotto-laboratory-r5-f52-6a-v1"
    const val COMPRESSION = "F52-6A"
    const val Q_POLICY = "lotto-laboratory-r5-f52-6a-m02682-q01241-v1"
    const val Q_NO_RUN4_POLICY = "lotto-laboratory-r5-f52-6a-m02682-q01241-no-run4-v1"
    const val Q_COMPRESSION = "Q01241"
    const val HISTORY_SIZE = 104
    const val TEMPLATE_SHA256 = "4cf8df7307405b7c792be5d83bd18457699caecc3ed101b16c59b067eb6bf556"
    private const val WINDOW = 52

    // 실험의 R5.tsv 순서 그대로 유지한다. 짧은 두 패턴은 15칸마다 반복된다.
    private val shortRoots = longArrayOf(
        18254168081L, 9663971337L,
    )
    private val roots = longArrayOf(
        135790977L, 33620769L, 144719875L, 587465217L, 2633793L, 151130177L,
        67158337L, 17891473L, 671094787L, 4330688513L, 269549609L, 1441829L,
        137102337L, 9699395L, 336449L, 42993153L, 68813057L, 9664209409L,
        2363429L, 34603337L, 1079509025L, 2149616641L, 4458545L, 1208483971L,
        42206213L, 2416973825L, 8866775553L, 33568257L, 1612849153L, 4311778369L,
        279216129L, 4295562241L, 285868161L, 4260035L, 34112065L, 16803969L,
        2684624899L, 541594113L, 100664067L, 872681473L, 2315264065L, 270533897L,
        8623884289L, 1107578881L, 17197171205L, 4297605633L, 33556689L, 327957L,
        1654787L, 17247242497L, 2164826113L, 2148533381L, 575669249L, 4297228321L,
        10489987L, 17314154505L, 2171909L, 1082171409L, 100867L, 4726791L,
        1082654761L, 604047365L, 495617L, 557850689L, 17846529L, 19336266753L,
        546310401L, 2153775241L, 134774821L, 8397081L, 6476268545L, 2100801L,
        8405889L, 608174369L, 270553121L, 1076891665L, 1091600389L, 805339397L,
        35593L, 4328784193L, 269222147L, 542117893L, 25370625L, 71336009L,
        1644169249L, 4210951L, 12887001121L, 268441093L, 604028931L, 805388417L,
        70123521L, 151003425L, 134251657L, 10871701633L, 2281832709L, 4296020489L,
        537412617L, 1074799361L, 2416509441L, 2148737025L, 538968165L, 1094782977L,
        2122497L, 352583809L, 281085953L, 8728350737L, 8798225L, 1074267713L,
        1092617249L, 787077L, 8592044289L, 2166358209L, 4363142145L, 18737L,
        4298114305L, 168822787L, 2283864577L, 2703233025L, 37945349L, 269681665L,
        134348851L, 4832952385L, 4295500065L, 3229616193L, 100795457L, 2147910145L,
        8631910657L, 4329578501L, 143654993L, 71500289L, 537018465L, 67252227L,
        1205L, 312353L, 1343873L, 1081635L, 2149842963L, 276956163L,
        201871361L, 135197L, 35668041L, 4462755873L, 8413221L, 302088209L,
        1092616453L, 2164263457L, 209747973L, 1086357507L, 4208649L, 4299182145L,
        134234141L, 306184289L, 17188261899L, 872423937L, 1074937985L, 8389089L,
        201327297L, 88213505L, 8602518593L, 75817L, 1216479361L, 4259893L,
        268505123L, 5292049L, 17056773L, 1076101641L, 4304437257L, 8657584145L,
        671228929L, 1208223753L, 2432712769L, 16943109L, 4299685969L, 134226451L,
        100675713L, 2214626817L, 34632499713L, 134742087L, 21004449L, 271124481L,
        272668673L, 537927817L, 4832364673L, 860177L, 1107492867L, 272777473L,
        268607521L, 335691781L, 57355L, 35669121L, 117506053L, 33637633L,
        8422929L, 18257821705L, 720969L, 1220542721L, 270671937L, 570560769L,
        75513897L, 539525633L, 20976643L, 148009L, 285213009L, 36176133L,
        137404417L, 1090781251L, 5197L, 50397321L, 201654305L, 92274761L,
        159647745L, 538083457L, 25170497L, 102661L, 554172435L, 3491758593L,
        8487009L, 75638785L, 2223014017L, 2417000513L, 536887829L, 2295937L,
        8607827969L, 2148012305L, 26345505L, 4596737L, 1392510977L, 67115075L,
        2147647569L, 102760721L, 8859451905L, 4437705217L, 35653645L, 704741377L,
        81788933L, 50463249L, 11010097L, 2216706081L, 8623505429L, 17043497L,
        67666057L, 402932225L, 1069217L, 536944899L, 2219L, 1342570513L,
        4312137985L, 16796681L, 17247077377L, 8593098753L, 34905260545L, 1610679425L,
        672137761L, 272638085L, 1608705L, 1313409L, 1208049665L, 73401347L,
        6711019521L, 134492417L, 1094715905L, 4299424259L, 138575881L, 34080789L,
        4395665409L, 603988065L,
    )

    private fun shuffle(size: Int, seed: Long): IntArray {
        val random = LottoLaboratoryPool.SplitMix64(seed)
        val indices = IntArray(size) { it }
        for (i in indices.lastIndex downTo 1) {
            val j = random.below(i + 1)
            val old = indices[i]
            indices[i] = indices[j]
            indices[j] = old
        }
        return indices
    }

    private fun rawPool(seed: Long): List<Long> {
        val permutation = shuffle(45, seed xor 0x52494E4731323030L)
        val masks = ArrayList<Long>(12_000)
        fun expand(patterns: LongArray, period: Int) {
            for (root in patterns) for (shift in 0 until period) {
                var remaining = root
                var mask = 0L
                while (remaining != 0L) {
                    val position = (remaining.countTrailingZeroBits() + 45 - shift) % 45
                    mask = mask or (1L shl permutation[position])
                    remaining = remaining and (remaining - 1)
                }
                masks.add(mask)
            }
        }
        expand(shortRoots, 15)
        expand(roots, 45)
        return masks
    }

    private fun cell(a: Int, b: Int) = 7 * a - a * (a - 1) / 2 + b

    private class Groups(val high: Long, val middle: Long) {
        fun composition(mask: Long) = cell((high and mask).countOneBits(), (middle and mask).countOneBits())
    }

    private fun groups(history: List<List<Int>>, offset: Int, targetRoundNo: Int): Groups {
        val trend = IntArray(45)
        for (i in 0 until WINDOW) {
            val weight = if (i < 16) 9 else -4
            for (number in history[offset + i]) trend[number - 1] += weight
        }
        val ties = tieBreakers(targetRoundNo - 1 - offset)
        val order = trend.indices.sortedWith(compareByDescending<Int> { trend[it] }.thenBy { ties[it] })
        fun band(start: Int) = order.subList(start, start + 15).fold(0L) { mask, n -> mask or (1L shl n) }
        return Groups(band(0), band(15))
    }

    private val layouts = buildList {
        for (a in 0..6) for (b in 0..(6 - a)) add(intArrayOf(a, b, 6 - a - b))
    }
    private val sizes = layouts.map { layout -> layout.fold(1) { n, k -> n * LottoHedgePool.choose(15, k) } }

    private fun priority(history: List<List<Int>>, targetRoundNo: Int): List<Int> {
        val observed = IntArray(layouts.size)
        // 각 과거 회차의 그룹은 그 회차를 제외한 직전 52회로 다시 만든다.
        for (offset in 1..WINDOW) {
            val past = groups(history, offset, targetRoundNo)
            observed[past.composition(history[offset - 1].fold(0L) { mask, n -> mask or (1L shl (n - 1)) })]++
        }
        // F52-6은 본번호 6개가 모두 일치하는 한 조합만 해당 구성에서 센다.
        val scores = DoubleArray(layouts.size) { i ->
            val mix = (observed[i] + WINDOW.toDouble() * sizes[i] / 8_145_060) / (2 * WINDOW)
            round(mix * (1.0 / sizes[i]) * 1e14)
        }
        return scores.indices.sortedByDescending { scores[it] }
    }

    fun generate(history: List<List<Int>>, seed: Long, targetRoundNo: Int,
        variant: LottoLaboratoryPool.Variant = LottoLaboratoryPool.Variant.R5,
        companions: List<Long> = emptyList()): LottoLaboratoryPool.Result {
        require(history.size >= HISTORY_SIZE && targetRoundNo > HISTORY_SIZE) {
            "${targetRoundNo}회 실험실 2는 직전 ${HISTORY_SIZE}회 당첨번호가 필요합니다."
        }
        require(history.take(HISTORY_SIZE).all { row -> row.size == 6 && row.distinct().size == 6 && row.all { it in 1..45 } }) {
            "${targetRoundNo}회 실험실 2의 당첨번호 이력이 올바르지 않습니다."
        }
        val masks = rawPool(seed)
        val current = groups(history, 0, targetRoundNo)
        val buckets = Array(layouts.size) { mutableListOf<Long>() }
        for (i in shuffle(masks.size, seed xor 0x52454C4159535432L)) {
            val mask = masks[i]
            buckets[current.composition(mask)].add(mask)
        }
        val ranks = priority(history, targetRoundNo)
        val order = ranks.flatMap { buckets[it] }
        val q01241 = if (variant.isQ01241)
            Q01241(current.high, current.middle, ranks, companions) else null
        val raw = LottoHedgePool.Result(masks, mapOf(
            "policy" to variant.policy, "case" to "R5", "seed" to seed.toString(), "targetRoundNo" to targetRoundNo,
            "historyCount" to HISTORY_SIZE, "attempts" to masks.size, "templateSha256" to TEMPLATE_SHA256,
            "random" to "SplitMix64", "tieBreaker" to "PCG64", "compositionOrder" to ranks,
            "high" to current.high, "middle" to current.middle,
        ) + if (q01241 == null) emptyMap() else mapOf("companionMasks" to companions))
        return LottoLaboratoryPool.Result(raw, order, variant, q01241)
    }

    fun select(order: List<Long>, reserved: Set<Long>): List<Long> {
        val selected = ArrayList<Long>(LottoLaboratoryPool.FINAL_SIZE)
        // A는 구성 순서대로 고른다. 이전에 겹쳐서 제외된 조합은 이후에도 사용할 수 없다.
        for (mask in order) {
            if (mask in reserved || selected.any { (mask and it).countOneBits() > 1 }) continue
            selected.add(mask)
            if (selected.size == LottoLaboratoryPool.FINAL_SIZE) return selected
        }
        error("실험실 2 R5-$COMPRESSION 선발 후보가 부족합니다. 선정 수=${selected.size}")
    }

    class Q01241(private val high: Long, private val middle: Long, order: List<Int>,
        private val companions: List<Long>) {
        private val rank = IntArray(order.size).apply { order.forEachIndexed { i, group -> this[group] = i } }

        private class Game(val mask: Long, val index: Int, val donor: Boolean, val h: Int, val m: Int,
            val priority: Int, val layout: Int, val external: Int) {
            val mPrice = layout * 90 + priority * 20 + index * 20 / 1000 + external * 35 / 100
        }

        private fun game(mask: Long, index: Int, donor: Boolean): Game {
            val h = (mask and high).countOneBits()
            val m = (mask and middle).countOneBits()
            var odd = 0
            var near = 0
            var last = -100
            var rest = mask
            while (rest != 0L) {
                val n = rest.countTrailingZeroBits() + 1
                odd += n and 1
                if (n - last <= 2) near++
                last = n
                rest = rest and (rest - 1)
            }
            val external = companions.sumOf { LottoBatchCoverage.overlapCost((mask and it).countOneBits()) }
            return Game(mask, index, donor, h, m, rank[cell(h, m)], 3 * abs(odd - 4) - near, external)
        }

        private fun m02682(order: List<Long>, r5: List<Long>, reserved: Set<Long>): List<Long> {
            // M의 유지 후보는 원본 위치 비용 없이 비교한다. 동점이면 R5 순서를 유지한다.
            val selected = r5.sortedBy { game(it, 0, false).mPrice }.take(3).toMutableList()
            val prices = IntArray(order.size) { i ->
                val mask = order[i]
                if (mask in reserved || mask in r5) Int.MAX_VALUE else game(mask, i, false).mPrice
            }
            while (selected.size < LottoLaboratoryPool.FINAL_SIZE) {
                var best = Int.MAX_VALUE
                var winner = 0L
                for (i in order.indices) {
                    var cost = prices[i]
                    if (cost >= best) continue
                    val mask = order[i]
                    for (existing in selected) {
                        val shared = (mask and existing).countOneBits()
                        if (shared > 1) {
                            cost = Int.MAX_VALUE
                            break
                        }
                        cost += shared * 4_000
                    }
                    if (cost < best) {
                        best = cost
                        winner = mask
                    }
                }
                check(winner != 0L) { "실험실 2 M02682 보완 후보가 부족합니다. 선정 수=${selected.size}" }
                selected.add(winner)
            }
            return selected
        }

        private fun gain(old: Game, next: Game, slot: Int, overlapReduction: Int): Int {
            val difference = abs(old.h - next.h) + abs(old.m - next.m) + abs(old.h + old.m - next.h - next.m)
            val shared = (old.mask and next.mask).countOneBits()
            val donorChange = (if (next.donor) 1 else 0) - (if (old.donor) 1 else 0)
            val positionCost = if (next.donor) next.index * 12 else next.index / 3
            return overlapReduction * 7_000 + (old.external - next.external) +
                (old.layout - next.layout) * 250 + (old.priority - next.priority) * 4_000 +
                donorChange * 250 + shared * 150 - difference * 25 - positionCost +
                (if (slot < LottoRoundPortfolio.GAMES_PER_SET) 5_000 else 0)
        }

        fun compress(order: List<Long>, reserved: Set<Long>): LottoLaboratoryPool.Compression {
            val r5 = select(order, reserved)
            val m = m02682(order, r5, reserved)
            val original = r5.map { game(it, 0, it in m) }
            val options = buildList {
                m.forEachIndexed { i, mask -> if (mask !in r5) add(game(mask, i, true)) }
                order.take(192).forEachIndexed { i, mask ->
                    if (mask !in r5 && mask !in m && mask !in reserved) add(game(mask, i, false))
                }
            }
            val games = r5.toMutableList()
            // 실험과 같은 순서로 후보와 교체 위치를 순회하고 동점이면 먼저 찾은 쪽을 쓴다.
            for (step in 1..3) {
                val overlaps = IntArray(games.size) { i -> games.count { (games[i] and it) != 0L } - 1 }
                var best = 4_999
                var slot = -1
                var replacement = 0L
                for (next in options) {
                    for (k in games.indices) {
                        if (games[k] != r5[k]) continue
                        var reuse = 0
                        var compatible = true
                        for (j in games.indices) {
                            if (j == k) continue
                            val shared = (next.mask and games[j]).countOneBits()
                            if (shared > 1) {
                                compatible = false
                                break
                            }
                            reuse += shared
                        }
                        if (!compatible) continue
                        val value = gain(original[k], next, k, overlaps[k] - reuse)
                        if (value > best) {
                            best = value
                            slot = k
                            replacement = next.mask
                        }
                    }
                }
                if (slot < 0) break
                games[slot] = replacement
            }
            return LottoLaboratoryPool.Compression(r5, m, games)
        }
    }

    // 실험에서 동률을 풀 때 쓴 NumPy SeedSequence와 PCG64의 두 번째 45개 값만 재현한다.
    // https://github.com/numpy/numpy/tree/main/numpy/random/src/pcg64
    private val mask128 = BigInteger.ONE.shiftLeft(128).subtract(BigInteger.ONE)
    private val multiplier = BigInteger.valueOf(2549297995355413924L).shiftLeft(64)
        .add(BigInteger.valueOf(4865540595714422341L))

    private fun tieBreakers(historyThroughRound: Int): LongArray {
        val seed = 0x54494533000000L + historyThroughRound
        var constant = 0x43b0d7e5
        fun hash(value: Int): Int {
            val input = value xor constant
            constant *= 0x931e8875L.toInt()
            val mixed = input * constant
            return mixed xor (mixed ushr 16)
        }
        val pool = intArrayOf(hash(seed.toInt()), hash((seed ushr 32).toInt()), hash(0), hash(0))
        for (src in pool.indices) for (dst in pool.indices) {
            if (src == dst) continue
            val mixed = 0xca01f9ddL.toInt() * pool[dst] - 0x4973f715 * hash(pool[src])
            pool[dst] = mixed xor (mixed ushr 16)
        }
        constant = 0x8b51f9ddL.toInt()
        val words = IntArray(8) {
            val input = pool[it % 4] xor constant
            constant *= 0x58f38ded
            val mixed = input * constant
            mixed xor (mixed ushr 16)
        }
        fun wide(start: Int) = intArrayOf(1, 0, 3, 2).fold(BigInteger.ZERO) { value, i ->
            value.shiftLeft(32).add(BigInteger.valueOf(words[start + i].toLong() and 0xffffffffL))
        }
        val increment = wide(4).shiftLeft(1).or(BigInteger.ONE).and(mask128)
        fun step(state: BigInteger) = state.multiply(multiplier).add(increment).and(mask128)
        var state = step(increment.add(wide(0)))
        repeat(45) { state = step(state) }
        return LongArray(45) {
            state = step(state)
            val bits = state.toLong() xor state.shiftRight(64).toLong()
            java.lang.Long.rotateRight(bits, state.shiftRight(122).toInt()) ushr 11
        }
    }
}

internal object LottoLaboratory2162 {
    const val POLICY = "lotto-laboratory-2162-ridge52-reverse-6plus4-v1"
    const val NO_RUN4_POLICY = "lotto-laboratory-2162-ridge52-reverse-6plus4-no-run4-v1"
    const val CASE = 2162
    const val COMPRESSION = "DIRECT-6+4"
    const val HISTORY_SIZE = 468
    const val WINDOW = 52
    private const val SCALE_WINDOW = 312
    private const val FEATURES = 34
    private const val GROUP = LottoLaboratoryPool.FINAL_SIZE
    private const val POOL = 12_000
    private val periods = intArrayOf(4, 8, 16, 32, 52, 104, 156)
    private val pairPeriods = intArrayOf(24, 52, 104, 156)

    // 이력은 최신순이다. offset의 정답은 offset보다 앞선 시점의 입력에 포함하지 않는다.
    private fun centered(history: List<List<Int>>, offset: Int): Array<DoubleArray> {
        val rows = Array(45) { DoubleArray(FEATURES) }
        val lag = IntArray(45) { 157 }
        val last = history[offset]
        for (i in 0 until 156) {
            val draw = history[offset + i]
            for (n in draw) {
                val row = rows[n - 1]
                if (lag[n - 1] == 157) lag[n - 1] = i + 1
                for (j in periods.indices) if (i < periods[j]) row[j]++
            }
            if (i == 0) continue
            val overlap = draw.count(last::contains)
            if (overlap == 0) continue
            for (j in pairPeriods.indices) {
                if (i >= pairPeriods[j]) continue
                val col = periods.size + j * 4
                for (n in history[offset + i - 1]) {
                    rows[n - 1][col] += overlap.toDouble()
                    rows[n - 1][col + 1] += (overlap * overlap).toDouble()
                }
                for (n in draw) {
                    rows[n - 1][col + 2] += overlap.toDouble()
                    if (overlap >= 2) rows[n - 1][col + 3]++
                }
            }
        }
        for ((n, row) in rows.withIndex()) {
            val gap = lag[n]
            row[23] = gap.toDouble()
            row[24] = minOf(15, gap).toDouble()
            row[25] = ln(gap.toDouble())
            row[26] = kotlin.math.abs(gap - 7).toDouble()
            if (gap == 1) row[27] = 1.0
            if (gap == 2) row[28] = 1.0
            if (gap in 4..9) row[29] = 1.0
            if (gap > 14) row[30] = 1.0
            if (gap > 26) row[31] = 1.0
            if (n + 1 in last) row[32] = 1.0
            if (n + 1 in history[offset + 1]) row[33] = 1.0
        }
        for (j in 0 until FEATURES) {
            val average = rows.sumOf { it[j] } / rows.size
            for (row in rows) row[j] -= average
        }
        return rows
    }

    // 312회로 척도를 맞춘 뒤 직전 52회만 회귀에 사용한다. 대각 가산으로 양의 정부호가 된다.
    internal fun scores(history: List<List<Int>>): IntArray {
        require(history.size >= HISTORY_SIZE && history.take(HISTORY_SIZE).all { r ->
            r.size == 6 && r.distinct().size == 6 && r.all { it in 1..45 }
        }) { "실험실 3은 직전 ${HISTORY_SIZE}회의 유효한 본번호가 필요합니다." }
        val scale = DoubleArray(FEATURES)
        val gram = Array(FEATURES) { DoubleArray(FEATURES) }
        val rhs = DoubleArray(FEATURES)
        for (offset in SCALE_WINDOW downTo 1) {
            val rows = centered(history, offset)
            for ((i, row) in rows.withIndex()) {
                for (j in row.indices) scale[j] += row[j] * row[j]
                if (offset > WINDOW) continue
                val target = (if (i + 1 in history[offset - 1]) 1.0 else 0.0) - 6.0 / 45
                for (j in row.indices) {
                    rhs[j] += row[j] * target
                    for (k in 0..j) gram[j][k] += row[j] * row[k]
                }
            }
        }
        for (j in scale.indices) scale[j] = maxOf(1e-7, sqrt(scale[j] / (SCALE_WINDOW * 45)))
        for (j in scale.indices) {
            rhs[j] /= scale[j]
            for (k in 0..j) gram[j][k] /= scale[j] * scale[k]
            gram[j][j] += 8.0 * WINDOW
        }
        for (j in gram.indices) {
            for (k in 0..j) {
                var v = gram[j][k]
                for (p in 0 until k) v -= gram[j][p] * gram[k][p]
                gram[j][k] = if (j == k) sqrt(v) else v / gram[k][k]
            }
            for (k in 0 until j) rhs[j] -= gram[j][k] * rhs[k]
            rhs[j] /= gram[j][j]
        }
        for (j in rhs.indices.reversed()) {
            for (k in j + 1 until FEATURES) rhs[j] -= gram[k][j] * rhs[k]
            rhs[j] /= gram[j][j]
        }
        val current = centered(history, 0)
        val raw = DoubleArray(45) { i -> rhs.indices.sumOf { j -> current[i][j] * rhs[j] / scale[j] } }
        val mean = raw.average()
        val sd = maxOf(1e-8, sqrt(raw.sumOf { (it - mean) * (it - mean) } / raw.size))
        return IntArray(45) { round((raw[it] - mean) / sd * 1e6).toInt() }
    }

    fun hasFourConsecutive(mask: Long): Boolean =
        (mask and (mask ushr 1) and (mask ushr 2) and (mask ushr 3)) != 0L

    private fun swapNumbers(game: Long, pair: Long): Long =
        if ((game and pair).countOneBits() == 1) game xor pair else game

    private fun removeFourConsecutive(games: LongArray, rankedNumbers: Array<Int>): Boolean {
        // 같은 횟수로 등장하는 번호끼리 바꿔야 6+4 배치와 게임 간 겹침이 유지된다.
        var seen = 0L
        var repeated = 0L
        for (game in games) {
            repeated = repeated or (seen and game)
            seen = seen or game
        }
        while (true) {
            val invalid = BooleanArray(games.size) { hasFourConsecutive(games[it]) }
            val target = invalid.indexOfFirst { it }
            if (target < 0) return true
            val targetGame = games[target]
            var bestPair = 0L
            var bestValidChanged = Int.MAX_VALUE
            var bestChanged = Int.MAX_VALUE
            var bestDistance = Int.MAX_VALUE
            for ((fromRank, from) in rankedNumbers.withIndex()) {
                val fromBit = 1L shl from
                if ((targetGame and fromBit) == 0L) continue
                swaps@ for ((toRank, to) in rankedNumbers.withIndex()) {
                    val toBit = 1L shl to
                    if ((targetGame and toBit) != 0L) continue
                    val pair = fromBit or toBit
                    if ((repeated and pair).countOneBits() == 1 || hasFourConsecutive(targetGame xor pair)) continue

                    var validChanged = 0
                    var changed = 0
                    for (i in games.indices) {
                        val replacement = swapNumbers(games[i], pair)
                        if (replacement == games[i]) continue
                        changed++
                        if (!invalid[i]) {
                            if (hasFourConsecutive(replacement)) continue@swaps
                            validChanged++
                        }
                    }
                    val distance = abs(fromRank - toRank)
                    // 동점이면 원래 점수 순위에서 먼저 만난 교환을 유지한다.
                    if (validChanged < bestValidChanged ||
                        (validChanged == bestValidChanged && changed < bestChanged) ||
                        (validChanged == bestValidChanged && changed == bestChanged && distance < bestDistance)
                    ) {
                        bestPair = pair
                        bestValidChanged = validChanged
                        bestChanged = changed
                        bestDistance = distance
                    }
                }
            }
            if (bestPair == 0L) return false
            for (i in games.indices) games[i] = swapNumbers(games[i], bestPair)
        }
    }

    private fun block(scores: IntArray, random: LottoLaboratoryPool.SplitMix64, excludeRuns: Boolean): LongArray? {
        val numbers = Array(45) { it }
        fun shuffle(first: Int, last: Int) {
            for (i in last downTo first + 1) {
                val j = first + random.below(i - first + 1)
                val temp = numbers[i]
                numbers[i] = numbers[j]
                numbers[j] = temp
            }
        }
        shuffle(0, 44)
        numbers.sortBy { scores[it] }
        val rankedNumbers = if (excludeRuns) numbers.copyOf() else null
        shuffle(0, 14)
        shuffle(15, 44)
        val games = LongArray(GROUP)
        var index = 0
        for (i in 0 until 6) for (j in 0 until i) {
            val bit = 1L shl numbers[index++]
            games[i] = games[i] or bit
            games[j] = games[j] or bit
        }
        for (i in games.indices) while (games[i].countOneBits() < 6) {
            games[i] = games[i] or (1L shl numbers[index++])
        }
        if (rankedNumbers != null && games.any(::hasFourConsecutive) &&
            !removeFourConsecutive(games, rankedNumbers)) return null
        return games
    }

    fun generate(history: List<List<Int>>, seed: Long, target: Int,
        variant: LottoLaboratoryPool.Variant): LottoLaboratoryPool.Result {
        require(target > HISTORY_SIZE) { "${target}회 실험실 3의 분석 이력이 부족합니다." }
        val values = scores(history)
        val random = LottoLaboratoryPool.SplitMix64(seed xor 0x63acfb1437cd3177L)
        val pool = LinkedHashSet<Long>(POOL)
        val excludeRuns = variant == LottoLaboratoryPool.Variant.REVERSE_2162_NO_RUN4
        var attempts = 0
        while (pool.size < POOL) {
            attempts += GROUP
            check(attempts <= 20 * POOL) { "${target}회 실험실 3 후보 생성 실패. 시도 ${attempts}게임, 확보 ${pool.size}게임" }
            val batch = block(values, random, excludeRuns) ?: continue
            if (batch.none(pool::contains)) pool.addAll(batch.asList())
        }
        val masks = pool.toList()
        val raw = LottoHedgePool.Result(masks, mapOf(
            "policy" to variant.policy, "case" to CASE, "seed" to seed.toString(), "targetRoundNo" to target,
            "historyCount" to HISTORY_SIZE, "fitWindow" to WINDOW, "attempts" to attempts,
            "random" to "SplitMix64", "blockSize" to GROUP,
        ))
        return LottoLaboratoryPool.Result(raw, masks, variant)
    }

    // 추천 이력과 충돌하면 계산된 6+4의 배치를 유지하도록 다음 묶음으로 이동한다.
    fun select(masks: List<Long>, reserved: Set<Long>, count: Int): List<Int> {
        require(masks.size == POOL && count > 0 && count % GROUP == 0)
        val selected = ArrayList<Int>(count)
        for (start in masks.indices step GROUP) {
            val range = start until start + GROUP
            if (range.any { masks[it] in reserved }) continue
            selected.addAll(range)
            if (selected.size == count) break
        }
        return selected
    }
}
