package com.habittracker.data.lotto

import kotlin.random.Random

internal object LottoLaboratoryPool {
    const val SOURCE_LABEL = "실험실"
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
    const val RETAINED_SIZE = 11_400
    const val POLICY = "lotto-laboratory-case10-compression95998-v1"
    private const val previousPolicy = "lotto-laboratory-case759-compression1329-v1"
    private const val legacyPolicy = "lotto-laboratory-case405-v1"

    fun isPolicy(policy: String?) = policy == POLICY || policy == previousPolicy || policy == legacyPolicy

    data class Result(val raw: LottoHedgePool.Result, val order: List<Long>)
    data class Compression(val initial: List<Long>, val middle: List<Long>, val final: List<Long>)

    fun generate(history: List<List<Int>>, seed: Long): Result {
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
        val raw = fillFromBank(retained, rawDonors)
        val rankingSeed = seed xor 0x5911D7BB3L xor (3 * 0xA8A45D3FL)
        val order = rank(raw) { mask ->
            val hits = historyIndex.hits(mask)
            noise(mask, rankingSeed) + .43 * hits.recent - .18 * hits.middle + .12 * hits.long
        }
        return Result(LottoHedgePool.Result(raw, mapOf(
            "policy" to POLICY, "case" to RAW_CASE, "seed" to seed.toString(), "random" to "kotlin.random.Random",
            "historyCount" to 312, "primaryParent" to PRIMARY_PARENT, "retainedSize" to RETAINED_SIZE,
            "donorParents" to listOf(759, 230, 880),
            "donorSize" to poolSize - RETAINED_SIZE, "attempts" to sampler.attempts, "focusNumbers" to focusNumbers(focus),
            "narrowFocusNumbers" to focusNumbers(narrow),
        )), order)
    }

    fun compress(order: List<Long>, seed: Long, reserved: Set<Long>): Compression {
        val eligible = order.asSequence().filterNot(reserved::contains).take(INITIAL_RANGE).toList()
        check(eligible.size >= INITIAL_SIZE) { "실험실 ${COMPRESSION_CASE}번 압축 후보가 부족합니다." }
        val firstSeed = seed xor (3 * 0xDBF662AL) xor (10 * 0x1D2BA63L) xor (10 * 0x6216DBF3L)
        val initial = List(INITIAL_SIZE) { i ->
            val start = i * eligible.size / INITIAL_SIZE
            val end = (i + 1) * eligible.size / INITIAL_SIZE
            val offset = (mix(firstSeed xor i.toLong()).toULong() % (end - start).toULong()).toInt()
            eligible[start + offset]
        }
        val middleSeed = firstSeed xor (8 * 0x41037BAL)
        val middle = selectBySum(initial, middleSeed)
        return Compression(initial, middle, selectByExposure(middle, middleSeed xor (38 * 0x74FB9263L)))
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
