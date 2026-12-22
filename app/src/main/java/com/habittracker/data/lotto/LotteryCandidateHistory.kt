package com.habittracker.data.lotto

import com.habittracker.ui.lotto.PensionLotteryGenerationType
import com.habittracker.ui.lotto.PENSION_CASE3019875_SOURCE
import com.habittracker.ui.lotto.PENSION_CASE3019875_REPLACEMENT
import com.habittracker.ui.lotto.PENSION_CASE3019875_PIPELINE
import com.habittracker.ui.lotto.PensionPairMethod

internal const val CANDIDATE_RECORD_READ_ERROR = "기록 읽기 오류"
internal const val CANDIDATE_DRAW_PENDING = "추첨 결과 대기"
internal const val LOTTO_LABORATORY_HISTORY_KEY = "LABORATORY"
internal const val LOTTO_SECOND_LABORATORY_HISTORY_KEY = "LABORATORY_2"
internal const val LOTTO_THIRD_LABORATORY_HISTORY_KEY = "LABORATORY_3"
internal val lottoCandidateStrategyLabels = mapOf("BALANCED" to "균형형", "DIVERSIFIED" to "분산형")
private val laboratoryKeys = mapOf(LottoLaboratoryPool.SOURCE_LABEL to LOTTO_LABORATORY_HISTORY_KEY,
    LottoLaboratoryPool.SECOND_SOURCE_LABEL to LOTTO_SECOND_LABORATORY_HISTORY_KEY,
    LottoLaboratoryPool.THIRD_SOURCE_LABEL to LOTTO_THIRD_LABORATORY_HISTORY_KEY)
internal val lottoCandidateHistoryLabels = lottoCandidateStrategyLabels + laboratoryKeys.entries.associate { it.value to it.key }

internal fun candidateGradeLabel(key: String) = when (key) {
    "1_AND_2" -> "1·2등"
    "1_OR_2" -> "1·2등 미확정"
    "2_OR_3" -> "2·3등 미확정"
    "BONUS" -> "보너스"
    else -> "${key}등"
}

internal data class CandidateGradeCount(val generated: Int, val ranked: Int)
internal data class PensionCandidateSetHit(val number: String, val grades: List<String>, val ranked: Boolean)
internal data class PensionPoolStages(
    val label: String, val completedAt: String?, val grades: Map<String, CandidateGradeCount>?,
    val issuedCount: Int?, val issuedGrades: Map<String, Int>?,
)
internal data class CandidatePoolResult(
    val direct: Boolean, val grades: Map<String, CandidateGradeCount>, val generatedHits: Int, val rankedHits: Int,
    val pensionSets: List<PensionCandidateSetHit> = emptyList(),
    val lottoStrategy: String? = null,
    val rangeStudy: LottoSelectionRangeStudy? = null,
    val frequencyPool: LottoFrequencyPoolResult? = null,
    val pensionStages: PensionPoolStages? = null,
)
internal data class CandidateRoundTotals(
    val poolCount: Int, val direct: Boolean, val grades: Map<String, CandidateGradeCount>?,
    val generatedHits: Int, val rankedHits: Int,
)

internal fun List<CandidatePoolResult>.roundTotals(): CandidateRoundTotals? {
    if (isEmpty()) return null
    val grades = mutableMapOf<String, CandidateGradeCount>()
    fun add(grade: String, generated: Int, ranked: Int) {
        val previous = grades[grade]
        grades[grade] = CandidateGradeCount((previous?.generated ?: 0) + generated, (previous?.ranked ?: 0) + ranked)
    }
    val generatedSets = mutableSetOf<String>()
    val rankedSets = mutableSetOf<String>()
    for (pool in this) {
        for ((grade, count) in pool.grades) add(grade, count.generated, count.ranked)
        for (hit in pool.pensionSets) {
            val generated = if (generatedSets.add(hit.number)) 1 else 0
            val ranked = if (hit.ranked && rankedSets.add(hit.number)) 1 else 0
            for (grade in hit.grades) add(grade, generated, ranked)
        }
    }
    return CandidateRoundTotals(size, first().direct, grades, sumOf { it.generatedHits }, sumOf { it.rankedHits })
}

internal data class CandidateRoundResult(
    val round: Int, val totals: CandidateRoundTotals?, val notes: List<String>, val bonusKnown: Boolean,
    val middleGapReport: String? = null,
    val lottoBatches: List<LottoGapBatchComparison> = emptyList(),
    val recommendation: CandidateTicketResult? = null,
    val pensionRankedWinners: Map<String, List<String>>? = null,
    val slotStudies: Map<LastSlotStudy, LastSlotComparison> = emptyMap(),
    // 추첨 전 확인한 전략은 키를 보존하고 당첨 집계는 비워 둔다.
    val lottoPools: Map<String, CandidateRoundTotals?> = emptyMap(),
    val lottoRecommendations: Map<String, CandidateTicketResult> = emptyMap(),
    val lottoRangeStudies: Map<String, LottoSelectionRangeStudy> = emptyMap(),
    val lottoFrequencyPools: Map<String, LottoFrequencyPoolResult> = emptyMap(),
    val pensionPurchases: CandidateTicketResult? = null,
    val pensionPools: List<PensionPoolStages> = emptyList(),
) {
    val generatedMean: Double? = totals?.run { generatedHits.toDouble() / poolCount }
    val rankedMean: Double? = totals?.run { rankedHits.toDouble() / poolCount }
}
internal enum class LastSlotStudy(val title: String, val policy: String, stem: String, val labels: List<String>) {
    NEXT_SHORTLIST("같은 원본의 압축 비교", "actual-last-slot-next-shortlist-v1", "next-shortlist-slot",
        listOf("기존 선택", "기존 압축 후보", "다음 압축 후보")),
    OTHER_SOURCE("다른 전략·유형 비교", "actual-last-slot-other-source-v1", "last-slot",
        listOf("기존 선택", "같은 묶음", "다른 묶음"));

    val suffix = ".$stem.gz"
    val proofSuffix = ".$stem.confirmed.gz"
}

internal data class LastSlotComparison(val source: String, val otherSource: String, val choices: List<String>,
    val matches: List<Int>?, val shortlistHits: List<Int>? = null) {
    init {
        require(choices.size == 3 && choices.distinct().size == 3)
        require(matches == null || matches.size == 3 && matches.all { it in 0..6 })
        require(shortlistHits == null || shortlistHits.size == 2 && shortlistHits.all { it >= 0 })
    }

    fun hitMask(pension: Boolean): Int? = matches?.foldIndexed(0) { i, mask, count ->
        if (count >= (if (pension) 3 else 4)) mask or (1 shl i) else mask
    }

    fun json() = mapOf("source" to source, "otherSource" to otherSource, "choices" to choices,
        "matches" to matches, "shortlistHits" to shortlistHits)

    companion object {
        fun from(raw: Map<String, Any?>) = with(LottoDesignRecordJson) {
            LastSlotComparison(string(raw.getValue("source")), string(raw.getValue("otherSource")),
                list(raw.getValue("choices")).map(::string), raw["matches"]?.let { list(it).map(::integer) },
                raw["shortlistHits"]?.let { list(it).map(::integer) })
        }
    }
}

internal data class CandidateHistoryPage(val rows: List<CandidateRoundResult>, val hasOlder: Boolean,
    val lastSlotCounts: Map<LastSlotStudy, Map<Int, Int>> = emptyMap())

internal data class CandidateTicketResult(
    val count: Int,
    val winningGrades: Map<String, Int>,
    val awaitingDraw: Boolean,
    val awaitingBonus: Boolean = false,
    val pensionNumbers: Set<String> = emptySet(),
    val hiddenCount: Int = 0,
)

internal data class LottoGapBatchArm(val wins: Int, val grades: List<String?>?)
internal data class LottoGapBatchComparison(val strategy: String, val generatedAt: String?,
    val before: LottoGapBatchArm, val after: LottoGapBatchArm, val plannedFirstFive: Boolean = false)

internal fun lottoGapBatches(record: Map<String, Any?>, direct: Boolean, evaluated: Boolean,
    draw: com.habittracker.data.local.entity.LottoDrawEntity?): List<LottoGapBatchComparison> {
    if (record["preDraw"] != true) return emptyList()
    val stages = if (direct) {
        val model = LottoDesignRecordJson.objectValue(LottoDesignRecordJson.objectValue(record.getValue("models")).getValue("user"))
        LottoDesignRecordJson.list(model.getValue("stages"))
    } else {
        val study = record[if (evaluated) "middleGapResult" else "middleGapStudy"]?.let(LottoDesignRecordJson::objectValue)
        study?.get("pairs")?.let(LottoDesignRecordJson::list).orEmpty()
    }
    return stages.mapNotNull { raw ->
        val stage = LottoDesignRecordJson.objectValue(raw)
        val frozen = stage["gapBatch"] ?: return@mapNotNull null
        val batch = if (!evaluated && draw != null) MiddleFrequencyGapComparison.assessBatch(frozen, draw)
            else LottoDesignRecordJson.objectValue(frozen)
        require(batch["policy"] == MiddleFrequencyGapComparison.LOTTO_BATCH_POLICY &&
            LottoDesignRecordJson.integer(batch["total"]) == LottoBatchCoverage.TOTAL)
        fun arm(key: String): LottoGapBatchArm {
            val saved = LottoDesignRecordJson.objectValue(batch.getValue(key))
            val wins = LottoDesignRecordJson.integer(saved.getValue("wins"))
            val grades = saved["grades"]?.let { LottoDesignRecordJson.list(it).map { grade -> grade?.let(LottoDesignRecordJson::string) } }
            require(wins in 0..LottoBatchCoverage.TOTAL && (grades == null || grades.size == 5))
            return LottoGapBatchArm(wins, grades)
        }
        val time = if (direct) LottoDesignRecordJson.string(record[if (evaluated) "generatedAt" else "startedAt"]) else null
        val laboratory = if (direct) laboratoryKeys[record["source"] as? String] else null
        val strategy = laboratory ?: LottoDesignRecordJson.string(stage.getValue(if (direct) "strategy" else "group"))
        LottoGapBatchComparison(strategy, time, arm("before"), arm("after"),
            stage["portfolioPolicy"] == LottoBatchCoverage.PORTFOLIO_POLICY)
    }
}

internal fun candidatePoolResults(record: Map<String, Any?>, input: LotteryResearchInput, round: Int,
    evaluated: Boolean, isPensionRoundPool: Boolean = false, issuedPensionNumbers: Set<String>? = null): List<CandidatePoolResult> {
    val lotto = input.lotto.singleOrNull { it.roundNo == round }
    val pension = input.pension.singleOrNull { it.roundNo == round }
    val mainNumbers = lotto?.numbers()?.map(Int::toString)?.toSet().orEmpty()
    val isLotto = input.product == LotteryProduct.LOTTO_645
    val expectedPool = if (isLotto) 12000 else 250
    val expectedRanked = if (isLotto) 260 else 50
    val result = mutableListOf<CandidatePoolResult>()
    for ((role, rawModel) in LottoDesignRecordJson.objectValue(record.getValue("models"))) {
        if (role != "user" && role != "baseline") continue
        val stages = LottoDesignRecordJson.list(LottoDesignRecordJson.objectValue(rawModel).getValue("stages"))
        val threshold = if (lotto != null) 3 else 2
        for (rawStage in stages) {
            val stage = LottoDesignRecordJson.objectValue(rawStage)
            val laboratory = if (role == "user") laboratoryKeys[record["source"] as? String] else null
            val strategy = when {
                !isLotto -> null
                laboratory != null -> laboratory
                else -> (stage["strategy"] as? String)?.takeIf(lottoCandidateStrategyLabels::containsKey)
                    ?: lottoCandidateStrategyLabels.entries.find { role == "user" && it.value == record["source"] }?.key
            }
            var rangeStudy = stage["selectionRangeStudy"]?.let {
                require(role == "user" && strategy != null)
                LottoSelectionRangeStudy.from(it).also { study -> require((study.matches != null) == evaluated) }
            }
            val frequencyPool = stage["frequencyPoolStudy"]?.let {
                require(role == "user" && strategy != null)
                if (evaluated) LottoFrequencyPoolResult.from(it) else LottoFrequencyPoolStudy.result(it, lotto)
            }
            var generatedHits = 0
            var rankedHits = 0
            val pensionSets = mutableListOf<PensionCandidateSetHit>()
            var issued: Set<String>? = null
            val grades = if (evaluated) {
                fun size(key: String) = LottoDesignRecordJson.integer(LottoDesignRecordJson.objectValue(stage.getValue(key)).getValue("count"))
                if (size("generated") != expectedPool || size("ranked") != expectedRanked) continue
                fun hits(key: String): Int {
                    val metric = LottoDesignRecordJson.objectValue(stage.getValue(key))
                    val counts = LottoDesignRecordJson.list(metric.getValue("matchCounts")).map(LottoDesignRecordJson::integer)
                    require(counts.size == 7 && counts.all { it >= 0 } && counts.sum() == size(key))
                    return counts.drop(threshold).sum()
                }
                generatedHits = hits("generated")
                rankedHits = hits("ranked")
                val prizes = LottoDesignRecordJson.objectValue(stage.getValue("prizes"))
                val rankedGrades = prizes["rankedGradeCounts"]?.let(LottoDesignRecordJson::objectValue)
                LottoDesignRecordJson.objectValue(prizes.getValue("gradeStages")).mapValues { (grade, raw) ->
                    val phases = LottoDesignRecordJson.objectValue(raw)
                    fun count(key: String) = phases[key]?.let(LottoDesignRecordJson::integer) ?: 0
                    val kept = count("FINAL_SELECTION") + count("SELECTED")
                    val ahead = if (rankedGrades == null) kept else rankedGrades[grade]?.let(LottoDesignRecordJson::integer) ?: 0
                    CandidateGradeCount(kept + count("RANKING"), ahead)
                }
            } else {
                val rawPool = stage["pool"] ?: LottoDesignRecordJson.objectValue(record.getValue("pools"))
                    .getValue(LottoDesignRecordJson.string(stage.getValue("poolRef")))
                val pool = LottoDesignRecordJson.list(rawPool)
                val ranked = LottoDesignRecordJson.list(stage.getValue("ranked")).map(LottoDesignRecordJson::integer)
                val source = record["source"] as? String
                val method = PensionPairMethod.fromSource(source)
                val paired = method != null
                val replacement = source == PENSION_CASE3019875_REPLACEMENT || (method != null && source == method.replacementSource)
                if (!isLotto && role == "user" && (source == PENSION_CASE3019875_SOURCE || replacement || paired)) {
                    val basis = method?.pipeline ?: PENSION_CASE3019875_PIPELINE
                    val expected = if (replacement) 1 else if (paired) 2 else 4
                    require(isPensionRoundPool && stage["rankingBasis"] == basis &&
                        pool.size == expected && ranked == pool.indices.toList() &&
                        LottoDesignRecordJson.list(stage.getValue("selected")).map(LottoDesignRecordJson::integer) == ranked) {
                        "${round}회 $source 발급 기록이 올바르지 않습니다."
                    }
                } else if (pool.size != expectedPool || ranked.size != expectedRanked) continue
                val kept = ranked.toSet()
                require(kept.size == ranked.size && kept.all { it in pool.indices }) { "${round}회 압축 후보의 참조가 잘못되었습니다." }
                if (isLotto && lotto == null) {
                    result += CandidatePoolResult(role == "user", emptyMap(), 0, 0, lottoStrategy = strategy,
                        rangeStudy = rangeStudy, frequencyPool = frequencyPool)
                    continue
                }
                if (!isLotto && role == "user") {
                    issued = if (isPensionRoundPool) issuedPensionNumbers else stage["selected"]?.let { raw ->
                        LottoDesignRecordJson.list(raw).map { LottoDesignRecordJson.string(pool[LottoDesignRecordJson.integer(it)]) }.toSet()
                    }
                    issued?.let { numbers ->
                        require(kept.mapTo(mutableSetOf()) { LottoDesignRecordJson.string(pool[it]) }.containsAll(numbers)) {
                            "${round}회 최종 발급 번호가 압축 후보에 없습니다."
                        }
                    }
                }
                if (lotto != null) rangeStudy = rangeStudy?.assess(lotto) { LottoDesignRecordJson.string(pool[it]) }
                val counts = mutableMapOf<String, CandidateGradeCount>()
                if (lotto != null || pension != null) for ((i, rawNumber) in pool.withIndex()) {
                    val number = LottoDesignRecordJson.string(rawNumber)
                    val matches = if (lotto != null) number.split(',').count(mainNumbers::contains) else {
                        val target = requireNotNull(pension).winningNumber
                        require(number.length == 6)
                        (5 downTo 0).takeWhile { number[it] == target[it] }.size
                    }
                    if (matches >= threshold) {
                        generatedHits++
                        if (i in kept) rankedHits++
                    }
                    if (pension != null) {
                        if (matches > 0 || pension.bonusNumber == number) {
                            val setGrades = buildList {
                                if (matches == 6) add("1_AND_2")
                                else if (matches > 0) add((8 - matches).toString())
                                if (pension.bonusNumber == number) add("BONUS")
                            }
                            pensionSets += PensionCandidateSetHit(number, setGrades, i in kept)
                        }
                        continue
                    }
                    for (grade in regularCandidateGrades(matches, number, lotto, null, false, null)) {
                        val previous = counts[grade]
                        counts[grade] = CandidateGradeCount((previous?.generated ?: 0) + 1, (previous?.ranked ?: 0) + if (i in kept) 1 else 0)
                    }
                }
                counts
            }
            val resultPool = CandidatePoolResult(role == "user", grades, generatedHits, rankedHits, pensionSets, strategy, rangeStudy, frequencyPool)
            if (isLotto) {
                result += resultPool
                continue
            }
            val typeLabel = PensionLotteryGenerationType.entries.firstOrNull { it.name == stage["type"] }?.label
                ?: record["source"] as? String ?: "후보 묶음"
            val label = if (role == "user") typeLabel else "연구용 · $typeLabel"
            val poolGrades = if (pension != null) listOf(resultPool).roundTotals()?.grades else null
            val finalGrades = issued?.takeIf { pension != null }?.let { numbers ->
                pensionSets.asSequence().filter { it.number in numbers }.distinctBy { it.number }
                    .flatMap { it.grades.asSequence() }.groupingBy { it }.eachCount()
            }
            result += resultPool.copy(pensionStages = PensionPoolStages(label, record["completedAt"] as? String,
                poolGrades, issued?.size, finalGrades))
        }
    }
    return result
}
