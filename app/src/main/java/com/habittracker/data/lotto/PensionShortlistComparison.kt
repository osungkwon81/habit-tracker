package com.habittracker.data.lotto

import com.habittracker.ui.lotto.PensionLotteryGenerationType
import com.habittracker.ui.lotto.PensionBatchComparisonMode
import com.habittracker.ui.lotto.generatePensionComparisonBatch
import com.habittracker.ui.lotto.pensionComparisonFrequencyWeights
import kotlin.random.Random

internal object PensionShortlistComparison {
    const val POLICY = "pension-last-digit-on-off-uniform50-v1"
    const val REUSE_POLICY = "pension-fresh-vs-reused-shortlist-four-v1"
    const val SPREAD_POLICY = "pension-two-digit-spread-shortlist-four-v1"
    private const val COVERAGE_POLICY = "pension-two-digit-stage-coverage-v1"
    val batchArms = mapOf("fresh" to "매번 생성", "reuse" to "50개 재사용")
    private val arms = listOf("frequency", "withoutFrequency", "uniform")

    // 같은 끝 두 자리가 count개 있을 때 250개 중 50개를 뽑아 하나도 남기지 않을 확률.
    private val missAt50 = DoubleArray(251).apply {
        this[0] = 1.0
        for (count in 1..250) this[count] = this[count - 1] * (201 - count).coerceAtLeast(0) / (251 - count)
    }

    internal class SuffixCoverage {
        private val generated = sortedSetOf<String>()
        private val ranked = sortedSetOf<String>()
        private val missedByAll = DoubleArray(100) { 1.0 }
        private var pools = 0

        fun observe(pool: List<String>, shortlist: List<String>) {
            require(pool.size == 250 && shortlist.size == 50)
            val counts = IntArray(100)
            for (number in pool) {
                val suffix = number.takeLast(2)
                generated += suffix
                counts[suffix.toInt()]++
            }
            shortlist.mapTo(ranked) { it.takeLast(2) }
            for (suffix in counts.indices) missedByAll[suffix] *= missAt50[counts[suffix]]
            pools++
        }

        fun snapshot(expectedPools: Int): Map<String, Any?> {
            require(pools == expectedPools && generated.containsAll(ranked))
            return mapOf("generated" to generated.toList(), "ranked" to ranked.toList(),
                "uniformExpectedRanked" to missedByAll.sumOf { 1.0 - it })
        }
    }

    fun spreadSeats(ordered: List<Int>, representatives: List<Int>, suffix: (Int) -> Int): List<Int> {
        val counts = IntArray(100)
        val protected = representatives.toSet()
        for (i in representatives) counts[suffix(i)]++
        val others = ordered.filterNot { it in protected }
        val levels = IntArray(ordered.size)
        for (i in others) levels[i] = counts[suffix(i)]++
        // 같은 끝 두 자리의 첫 후보를 두 번째 후보보다 먼저 채우고, 동률에서는 기존 점수 순서를 지킨다.
        val selected = others.sortedBy { levels[it] }.take(50 - representatives.size).toSet()
        return representatives + others.filter { it in selected }
    }

    fun shortlist(pool: List<String>, scores: DoubleArray, usedSuffixes: Set<String>, spreadSuffixes: Boolean = false): List<Int> {
        val ordered = pool.indices.sortedByDescending { scores[it] }
        val representatives = ordered.distinctBy { pool[it].last() }
        val seats = if (spreadSuffixes) spreadSeats(ordered, representatives) { pool[it].takeLast(2).toInt() }
            else (representatives + ordered).distinct().take(50)
        val ranked = seats.sortedByDescending { scores[it] }
        fun available(i: Int) = pool[i].takeLast(2) !in usedSuffixes
        if (ranked.any(::available)) return ranked
        return (ranked - ranked.last { it !in representatives } + ordered.first(::available)).sortedByDescending { scores[it] }
    }

    private fun stages(frozen: Map<String, Any?>, role: String): List<Map<String, Any?>> {
        require(role in listOf("baseline", "candidate"))
        val models = LottoDesignRecordJson.objectValue(frozen.getValue("models"))
        val model = LottoDesignRecordJson.objectValue(models.getValue(role))
        return LottoDesignRecordJson.list(model.getValue("stages")).map(LottoDesignRecordJson::objectValue).also {
            require(it.map { s -> s["type"] } == PensionLotteryGenerationType.entries.map { type -> type.name })
        }
    }

    private fun pool(pools: Map<String, Any?>, stage: Map<String, Any?>): List<String> {
        val ref = LottoDesignRecordJson.string(stage.getValue("poolRef"))
        val numbers = LottoDesignRecordJson.list(pools.getValue(ref)).map(LottoDesignRecordJson::string)
        require(numbers.size == 250 && numbers.distinct().size == 250 && LottoDesignRecordJson.hash(numbers) == ref)
        return numbers
    }

    private fun shortlistIndices(raw: Any?, pool: List<String>): List<Int> =
        LottoDesignRecordJson.list(raw).map(LottoDesignRecordJson::integer).also { ids ->
            require(ids.size == 50 && ids.toSet().size == 50 && ids.all { it in pool.indices }) {
                "연금 압축 목록에 원본 250개를 참조하는 서로 다른 후보 50개가 필요합니다."
            }
        }

    fun freezeBatches(frozen: Map<String, Any?>, input: LotteryResearchInput, round: Int, role: String,
        checkActive: () -> Unit): Map<String, Any?> {
        require(input.product == LotteryProduct.PENSION_720 && input.rounds().maxOrNull() == round - 1 && frozen["preDraw"] == true)
        val models = LottoDesignRecordJson.objectValue(frozen.getValue("models"))
        val seed = LottoDesignRecordJson.string(LottoDesignRecordJson.objectValue(models.getValue(role)).getValue("seed")).toLong()
        val stages = stages(frozen, role)
        val pools = LottoDesignRecordJson.objectValue(frozen.getValue("pools"))
        val fresh = mutableListOf<String>()
        val freshCoverage = SuffixCoverage()
        val reuseCoverage = SuffixCoverage()
        val ranked = stages.map { stage ->
            val numbers = pool(pools, stage)
            val ids = shortlistIndices(stage.getValue("ranked"), numbers)
            val selected = LottoDesignRecordJson.integer(LottoDesignRecordJson.list(stage.getValue("selected")).single())
            require(selected in ids)
            fresh += numbers[selected]
            ids.map(numbers::get).also { freshCoverage.observe(numbers, it) }
        }
        val reuse = generatePensionComparisonBatch(input.pension.sortedByDescending { it.roundNo }, seed,
            if (role == "baseline") 1.0 else 0.5, LotteryPatternModel.from(frozen.getValue("operatingModel")),
            checkActive, PensionBatchComparisonMode.REUSE_SHORTLIST, reuseCoverage::observe)
        require(reuse.shortlists.size == 2 && reuse.shortlists[0] == ranked[0] && reuse.games.first() == fresh.first()) {
            "${round}회 두 방식의 첫 출현형 후보 또는 선택 번호가 일치하지 않습니다."
        }
        if (fresh.take(2) == reuse.games.take(2)) require(reuse.shortlists[1] == ranked[2] && fresh[2] == reuse.games[2])
        require(reuse.games.take(2).all { it in reuse.shortlists[0] } && reuse.games.drop(2).all { it in reuse.shortlists[1] })
        return mapOf("policy" to REUSE_POLICY, "round" to round, "inputHash" to frozen.getValue("inputHash"),
            "referenceRole" to role, "seed" to seed.toString(), "freshPoolRefs" to stages.map { it.getValue("poolRef") },
            "patternModelHash" to LottoDesignRecordJson.hash(frozen.getValue("operatingModel")),
            "reuseShortlistHashes" to reuse.shortlists.map { LottoDesignRecordJson.hash(it) },
            "suffixCoverage" to mapOf("policy" to COVERAGE_POLICY, "fresh" to freshCoverage.snapshot(4),
                "reuse" to reuseCoverage.snapshot(2)),
            "games" to mapOf("fresh" to fourGames(fresh), "reuse" to fourGames(reuse.games)))
    }

    fun checkBatchSource(registration: Map<String, Any?>, frozen: Map<String, Any?>) {
        val role = LottoDesignRecordJson.string(registration.getValue("referenceRole"))
        val models = LottoDesignRecordJson.objectValue(frozen.getValue("models"))
        require(registration["seed"] == LottoDesignRecordJson.objectValue(models.getValue(role)).getValue("seed") &&
            registration["freshPoolRefs"] == stages(frozen, role).map { it.getValue("poolRef") } &&
            registration["patternModelHash"] == LottoDesignRecordJson.hash(frozen.getValue("operatingModel"))) {
            "${registration["round"]}회 연금 4번호 비교의 후보 또는 설정이 원본 기록과 다릅니다."
        }
    }

    fun freezeSpread(frozen: Map<String, Any?>, input: LotteryResearchInput, round: Int, role: String,
        checkActive: () -> Unit): Map<String, Any?> {
        require(frozen["preDraw"] == true && input.product == LotteryProduct.PENSION_720 && input.rounds().maxOrNull() == round - 1)
        val model = LottoDesignRecordJson.objectValue(LottoDesignRecordJson.objectValue(frozen.getValue("models")).getValue(role))
        val seed = LottoDesignRecordJson.string(model.getValue("seed")).toLong()
        val stages = stages(frozen, role)
        val pools = LottoDesignRecordJson.objectValue(frozen.getValue("pools"))
        val existing = mutableListOf<String>()
        val spreadPoolRefs = mutableListOf<String>()
        val spread = generatePensionComparisonBatch(input.pension.sortedByDescending { it.roundNo }, seed,
            if (role == "baseline") 1.0 else 0.5, LotteryPatternModel.from(frozen.getValue("operatingModel")),
            checkActive, PensionBatchComparisonMode.SPREAD_SUFFIXES) { original, _ -> spreadPoolRefs += LottoDesignRecordJson.hash(original) }
        val pairs = stages.mapIndexed { index, stage ->
            checkActive()
            val numbers = pool(pools, stage)
            val baseline = shortlistIndices(stage.getValue("ranked"), numbers)
            val selected = LottoDesignRecordJson.integer(LottoDesignRecordJson.list(stage.getValue("selected")).single())
            require(selected in baseline)
            val rows = LottoDesignRecordJson.list(stage.getValue("allScores"))
            require(rows.size == numbers.size)
            val scores = DoubleArray(rows.size) { LottoDesignRecordJson.decimal(LottoDesignRecordJson.list(rows[it]).first()) }
            val prior = LottoDesignRecordJson.objectValue(stage.getValue("suffixComparison"))
            val used = LottoDesignRecordJson.list(prior.getValue("priorSuffixes")).map(LottoDesignRecordJson::string).toSet()
            val fixed = shortlist(numbers, scores, used, spreadSuffixes = true).map(numbers::get)
            val sequential = spread.shortlists[index]
            require(sequential.size == 50 && sequential.distinct().size == 50 && spread.games[index] in sequential)
            // 앞선 선택이 같을 때는 순차 생성도 같은 250개와 같은 압축 결과를 재현해야 한다.
            if (existing == spread.games.take(index)) require(spreadPoolRefs[index] == stage["poolRef"] && sequential == fixed) {
                "${round}회 ${stage["type"]}의 비교 후보가 동일한 입력에서 재현되지 않았습니다."
            }
            existing += numbers[selected]
            mapOf("type" to stage.getValue("type"), "existing" to baseline.map(numbers::get),
                "fixedSpread" to fixed, "spread" to sequential, "spreadPoolRef" to spreadPoolRefs[index])
        }
        return mapOf("policy" to SPREAD_POLICY, "round" to round, "inputHash" to frozen.getValue("inputHash"),
            "referenceRole" to role, "seed" to seed.toString(), "freshPoolRefs" to stages.map { it.getValue("poolRef") },
            "patternModelHash" to LottoDesignRecordJson.hash(frozen.getValue("operatingModel")), "pairs" to pairs,
            "games" to mapOf("existing" to fourGames(existing), "spread" to fourGames(spread.games)))
    }

    fun evaluateSpread(registration: Map<String, Any?>, target: String): Map<String, Any?> {
        require(registration["policy"] == SPREAD_POLICY && target.length == 6 && target.all { it in '0'..'9' })
        val suffix = target.takeLast(2)
        val games = LottoDesignRecordJson.objectValue(registration.getValue("games"))
        val existing = fourGames(games.getValue("existing"))
        val spread = fourGames(games.getValue("spread"))
        val pairs = LottoDesignRecordJson.list(registration.getValue("pairs")).map(LottoDesignRecordJson::objectValue)
        require(pairs.map { it["type"] } == PensionLotteryGenerationType.entries.map { it.name })
        val byType = pairs.mapIndexed { index, pair ->
            fun retained(key: String, selected: String? = null): Boolean {
                val numbers = LottoDesignRecordJson.list(pair.getValue(key)).map(LottoDesignRecordJson::string)
                require(numbers.size == 50 && numbers.toSet().size == 50 &&
                    numbers.all { it.length == 6 && it.all { c -> c in '0'..'9' } } && (selected == null || selected in numbers))
                return numbers.any { it.endsWith(suffix) }
            }
            mapOf("type" to pair.getValue("type"), "existing" to retained("existing", existing[index]),
                "fixedSpread" to retained("fixedSpread"), "spread" to retained("spread", spread[index]))
        }
        val hits = mapOf("existing50" to byType.any { it["existing"] == true }, "fixedSpread50" to byType.any { it["fixedSpread"] == true },
            "spread50" to byType.any { it["spread"] == true }, "existing4" to existing.any { it.endsWith(suffix) },
            "spread4" to spread.any { it.endsWith(suffix) })
        return mapOf("policy" to SPREAD_POLICY, "registrationHash" to LottoDesignRecordJson.hash(registration), "hits" to hits, "byType" to byType)
    }

    fun spreadDescription(result: Map<String, Any?>): String? {
        result["pensionSpreadError"]?.let { return "연금 끝 두 자리 중복 완화 비교 보류 · $it" }
        val comparison = result["pensionSpreadResult"]?.let(LottoDesignRecordJson::objectValue) ?: return null
        val hits = LottoDesignRecordJson.objectValue(comparison.getValue("hits"))
        fun mark(key: String) = if (hits.getValue(key) == true) "적중" else "미적중"
        return "끝 두 자리 중복 완화 · 기존 / 중복 완화\n같은 후보의 50개 · ${mark("existing50")} / ${mark("fixedSpread50")}" +
            "\n순차 생성의 50개 · ${mark("existing50")} / ${mark("spread50")}" +
            "\n최종 4번호 일반 6등 이상 · ${mark("existing4")} / ${mark("spread4")}"
    }

    private fun fourGames(raw: Any?): List<String> = LottoDesignRecordJson.list(raw).map(LottoDesignRecordJson::string).also { games ->
        require(games.size == 4 && games.all { n -> n.length == 6 && n.all { it in '0'..'9' } } &&
            games.distinctBy { it.takeLast(2) }.size == 4) { "서로 다른 끝 두 자리를 가진 연금 4번호가 필요합니다." }
    }

    fun batchHits(registration: Map<String, Any?>, target: String): Map<String, Boolean> {
        require(registration["policy"] == REUSE_POLICY && target.length == 6 && target.all { it in '0'..'9' })
        val games = LottoDesignRecordJson.objectValue(registration.getValue("games"))
        return batchArms.keys.associateWith { arm -> fourGames(games.getValue(arm)).any { it.endsWith(target.takeLast(2)) } }
    }

    private enum class SuffixOutcome(val label: String) {
        ABSENT("원본 없음"), SHORTLIST_LOSS("50개 압축 탈락"), FINAL_LOSS("최종 선택 탈락"), HIT("적중")
    }

    fun assessCoverage(registration: Map<String, Any?>, target: String): Map<String, Any?>? {
        val coverage = registration["suffixCoverage"]?.let(LottoDesignRecordJson::objectValue) ?: return null
        require(registration["policy"] == REUSE_POLICY && coverage["policy"] == COVERAGE_POLICY)
        require(target.length == 6 && target.all { it in '0'..'9' })
        val games = LottoDesignRecordJson.objectValue(registration.getValue("games"))
        val suffix = target.takeLast(2)
        return mapOf("policy" to COVERAGE_POLICY, "referenceRole" to registration.getValue("referenceRole"),
            "patternModelHash" to registration.getValue("patternModelHash")) + batchArms.keys.associateWith { arm ->
            val saved = LottoDesignRecordJson.objectValue(coverage.getValue(arm))
            fun suffixes(key: String) = LottoDesignRecordJson.list(saved.getValue(key)).map(LottoDesignRecordJson::string).also {
                require(it == it.distinct().sorted() && it.all { s -> s.length == 2 && s.all { c -> c in '0'..'9' } })
            }.toSet()
            val generated = suffixes("generated")
            val ranked = suffixes("ranked")
            val selected = fourGames(games.getValue(arm)).map { it.takeLast(2) }
            val expected = LottoDesignRecordJson.decimal(saved.getValue("uniformExpectedRanked"))
            require(generated.containsAll(ranked) && ranked.containsAll(selected) && expected in 0.0..generated.size.toDouble())
            val outcome = when {
                suffix in selected -> SuffixOutcome.HIT
                suffix in ranked -> SuffixOutcome.FINAL_LOSS
                suffix in generated -> SuffixOutcome.SHORTLIST_LOSS
                else -> SuffixOutcome.ABSENT
            }
            mapOf("generated" to generated.size, "ranked" to ranked.size, "uniformExpectedRanked" to expected,
                "outcome" to outcome.name)
        }
    }

    fun coverageSummary(byRound: Map<Int, Map<String, Any?>>): Map<String, Any?>? {
        if (byRound.isEmpty()) return null
        require(byRound.values.all { it["policy"] == COVERAGE_POLICY })
        return mapOf("policy" to COVERAGE_POLICY, "rounds" to byRound.keys.sorted()) + batchArms.keys.associateWith { arm ->
            val rows = byRound.values.map { LottoDesignRecordJson.objectValue(it.getValue(arm)) }
            val outcomes = rows.groupingBy { SuffixOutcome.valueOf(LottoDesignRecordJson.string(it.getValue("outcome"))) }.eachCount()
            fun mean(key: String) = rows.map { LottoDesignRecordJson.decimal(it.getValue(key)) }.average()
            mapOf("meanGenerated" to mean("generated"), "meanRanked" to mean("ranked"),
                "meanUniformRanked" to mean("uniformExpectedRanked"),
                "outcomes" to SuffixOutcome.entries.associate { it.name to outcomes.getOrDefault(it, 0) })
        }
    }

    fun coverageDescription(summary: Map<String, Any?>): String = buildString {
        val rounds = LottoDesignRecordJson.list(summary.getValue("rounds")).size
        append("당첨 끝 두 자리 추적 ${rounds}회 · 원본 없음 / 50개 압축 탈락 / 최종 선택 탈락 / 적중")
        for ((arm, label) in batchArms) {
            val row = LottoDesignRecordJson.objectValue(summary.getValue(arm))
            val counts = LottoDesignRecordJson.objectValue(row.getValue("outcomes"))
            append("\n$label · " + SuffixOutcome.entries.joinToString("/") { counts.getValue(it.name).toString() })
            append(String.format(java.util.Locale.KOREA, "회 · 끝 두 자리 평균 %.1f종 → %.1f종 (무작위 압축 기대 %.1f종)",
                row.getValue("meanGenerated"), row.getValue("meanRanked"), row.getValue("meanUniformRanked")))
        }
    }

    fun batchDescription(result: Map<String, Any?>): String? {
        result["pensionReuseError"]?.let { return "연금 4번호 재사용 비교 보류 · $it" }
        val comparison = result["pensionReuseResult"]?.let(LottoDesignRecordJson::objectValue) ?: return null
        val hits = LottoDesignRecordJson.objectValue(comparison.getValue("hits"))
        val coverage = comparison["suffixCoverage"]?.let(LottoDesignRecordJson::objectValue)
        return "최종 4번호 일반 6등 이상 · " + batchArms.entries.joinToString(" / ") { (key, label) ->
            val stage = coverage?.get(key)?.let(LottoDesignRecordJson::objectValue)
            val reason = stage?.get("outcome")?.let { SuffixOutcome.valueOf(LottoDesignRecordJson.string(it)).label }
            "$label ${reason ?: if (hits.getValue(key) == true) "적중" else "미적중"}"
        }
    }

    fun freeze(frozen: Map<String, Any?>, input: LotteryResearchInput, round: Int, role: String): Map<String, Any?> {
        require(input.product == LotteryProduct.PENSION_720 && input.rounds().maxOrNull() == round - 1)
        val pools = LottoDesignRecordJson.objectValue(frozen.getValue("pools"))
        val model = LotteryPatternModel.from(frozen.getValue("operatingModel"))
        val weights by lazy { pensionComparisonFrequencyWeights(input.pension, if (role == "baseline") 1.0 else 0.5) }
        val pairs = stages(frozen, role).map { stage ->
            val type = PensionLotteryGenerationType.valueOf(LottoDesignRecordJson.string(stage["type"]))
            val numbers = pool(pools, stage)
            val rows = LottoDesignRecordJson.list(stage.getValue("allScores")).map(LottoDesignRecordJson::list)
            require(rows.size == numbers.size)
            val adjustment = DoubleArray(numbers.size) { LottoDesignRecordJson.decimal(rows[it][2]) }
            val suffix = LottoDesignRecordJson.objectValue(stage.getValue("suffixComparison"))
            val used = LottoDesignRecordJson.list(suffix.getValue("priorSuffixes")).map(LottoDesignRecordJson::string).toSet()
            val frequency = when (stage.getValue("rankingBasis")) {
                "LAST_DIGIT" -> shortlistIndices(stage.getValue("ranked"), numbers)
                "HISTORICAL_TOTAL" -> {
                    val digitWeights = weights.getValue(type.pattern)
                    val scores = DoubleArray(numbers.size) { digitWeights[numbers[it].last().digitToInt()].toDouble() }
                    if (model.weights.isNotEmpty()) {
                        val maximum = scores.max().coerceAtLeast(1.0)
                        for (i in scores.indices) scores[i] = scores[i] / maximum * 100.0 + adjustment[i]
                    }
                    shortlist(numbers, scores, used)
                }
                else -> error("${round}회 ${type.label}의 끝자리 비교 기준을 확인할 수 없습니다.")
            }
            val seed = LottoDesignRecordJson.hash(listOf(POLICY, round, type.name)).take(15).toLong(16)
            mapOf("type" to type.name, "poolRef" to stage.getValue("poolRef"), "uniformSeed" to seed.toString(),
                "frequency" to frequency, "withoutFrequency" to shortlist(numbers, adjustment, used),
                "uniform" to numbers.indices.shuffled(Random(seed)).take(50))
        }
        return mapOf("policy" to POLICY, "round" to round, "inputHash" to frozen.getValue("inputHash"),
            "referenceRole" to role, "pairs" to pairs)
    }

    fun evaluate(registration: Map<String, Any?>, frozen: Map<String, Any?>, target: String): Map<String, Any?> {
        val role = LottoDesignRecordJson.string(registration.getValue("referenceRole"))
        val stages = stages(frozen, role)
        val pairs = LottoDesignRecordJson.list(registration.getValue("pairs")).map(LottoDesignRecordJson::objectValue)
        require(pairs.size == stages.size && target.length == 6 && target.all { it in '0'..'9' })
        val pools = LottoDesignRecordJson.objectValue(frozen.getValue("pools"))
        val results = stages.zip(pairs).map { (stage, pair) ->
            require(pair["type"] == stage["type"] && pair["poolRef"] == stage["poolRef"])
            val numbers = pool(pools, stage)
            val matches = numbers.map { it.commonSuffixWith(target).length }
            fun grades(ids: List<Int>) = (3..5).associate { grade -> grade.toString() to ids.count { matches[it] == 8 - grade } }
            pair.filterKeys { it == "type" || it == "poolRef" } + ("pool" to grades(numbers.indices.toList())) +
                arms.associateWith { arm ->
                    grades(shortlistIndices(pair.getValue(arm), numbers))
                }
        }
        return mapOf("policy" to POLICY, "referenceRole" to role, "registrationHash" to LottoDesignRecordJson.hash(registration),
            "pairs" to results)
    }

    fun description(result: Map<String, Any?>): String? {
        result["pensionShortlistError"]?.let { return "연금 끝 한 자리 빈도 비교 보류 · $it" }
        val comparison = result["pensionShortlistResult"]?.let(LottoDesignRecordJson::objectValue) ?: return null
        val pairs = LottoDesignRecordJson.list(comparison.getValue("pairs")).map(LottoDesignRecordJson::objectValue)
        return buildString {
            append("${result["round"]}회 연금 일반 3~5등 후보 수 · 빈도 사용 / 제거 / 무작위 (각 50개)")
            for (pair in pairs) {
                val type = PensionLotteryGenerationType.valueOf(LottoDesignRecordJson.string(pair.getValue("type")))
                fun total(key: String) = LottoDesignRecordJson.objectValue(pair.getValue(key)).values.sumOf(LottoDesignRecordJson::integer)
                append("\n${type.label} · 원본 ${total("pool")}개 → ")
                append(arms.joinToString(" / ") { total(it).toString() })
            }
        }
    }
}
