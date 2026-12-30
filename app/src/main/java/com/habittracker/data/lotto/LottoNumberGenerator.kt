package com.habittracker.data.lotto

import kotlin.math.abs
import kotlin.math.ln
import kotlin.math.max
import kotlin.math.sqrt
import kotlin.random.Random

data class LottoGeneratedTicket(
    val numbers: List<Int>,
    val comment: String? = null,
    val score: LottoAnalysisScore? = null,
    val generationMode: String? = null,
    val generationSeed: Long? = null,
    val featureSnapshotJson: String? = null,
    val generationSnapshot: LottoGenerationSnapshot? = null,
)

data class LottoGenerationSnapshot(
    val history: List<List<Int>>,
    val historyThroughRound: Int,
    val inputDataHash: String,
    val configJson: String,
    val generationVersion: String = LottoNumberGenerator.CURRENT_GENERATION_VERSION,
    val balancedRecentPriorDraws: Double = 32.0,
    val patternModel: LotteryPatternModel = LotteryPatternModel(),
    val middleGapNumbers: Set<Int>? = null,
) {
    val targetRoundNo: Int get() = historyThroughRound + 1
}

data class LottoAnalysisScore(
    val totalScore: Double,
    val dataScore: Double,
    val patternScore: Double,
    val distributionScore: Double,
    val avoidanceScore: Double,
    val validationScore: Double?,
)

internal data class LottoPortfolioPage(val lastOrdinal: Int, val tickets: List<LottoGeneratedTicket>)

internal data class LottoReplaySelection(val top260: List<Long>, val fromTop: List<Long>, val fromFull: List<Long>)
internal data class LottoReplayPool(val masks: List<Long>, val selections: Map<String, LottoReplaySelection>)

enum class LottoGenerationMode(
    val label: String,
    val candidatePoolSize: Int,
    val finalistPoolSize: Int,
) {
    FAST("빠른", 3000, 120),
    BASIC("기본", 6000, 180),
    PRECISE("정밀", 12000, 260),
}

object LottoNumberGenerator {
    // 사용자에게 노출하는 생성기 버전이다. 세부 설정 차이는 저장된 config hash로 구분한다.
    const val CURRENT_GENERATION_VERSION = "2026-08-04-v3"
    const val CURRENT_FEATURE_SNAPSHOT_SCHEMA_VERSION = 5

    private const val maxNumber = 45
    private const val pickCount = 6
    private const val defaultGameCount = 5
    private const val minimumBacktestTrainingDraws = 36
    private const val minimumBacktestSamples = 24
    private const val backtestRandomCandidateCount = 48
    private const val backtestStrategyCandidateCount = 48
    private const val backtestSampleCount = 60
    private const val minimumBacktestWeightTrainingSamples = 12
    private const val minimumBacktestHoldoutSamples = 12
    private const val adaptiveMinimumTrainingDraws = 45
    private const val adaptiveMinimumEvaluationRounds = 240
    private const val adaptiveMinimumOpportunities = 600
    private const val adaptivePriorOpportunities = 900.0
    private const val adaptiveSignificanceZ = 2.40
    private const val adaptiveMaximumLift = 0.08
    private const val adaptiveSegmentCount = 3
    private const val recentTrendWindow = 16
    private const val recentTrendBlendWeight = 0.25
    private const val minimumSumImprovementRate = 0.01
    private val baseAppearanceRate = pickCount.toDouble() / maxNumber
    private val theoreticalSumAverage = pickCount * (maxNumber + 1) / 2.0
    private val gapThresholds = listOf(5, 10, 15)
    private const val historyAnalysisMaximumScore = 27.4
    private const val maximumBacktestWeightAdjustment = 0.10
    private const val previousDrawThreeMatchPenalty = 2.0
    private const val previousDrawFourPlusMatchPenalty = 6.0
    private val random = Random.Default

    fun generateBalanced(history: List<List<Int>>, gameCount: Int = defaultGameCount, mode: LottoGenerationMode = LottoGenerationMode.BASIC,
        seed: Long = random.nextLong(), historyThroughRound: Int = history.size, recentPriorDraws: Double = 32.0,
        patternModel: LotteryPatternModel = LotteryPatternModel(), recordStages: ((Map<String, Any?>) -> Unit)? = null) =
        generateBalancedWithPrior(history, gameCount, mode, seed, historyThroughRound, recentPriorDraws,
            recordStages = recordStages, patternModel = patternModel)

    fun generateBalanced(
        history: List<List<Int>>,
        gameCount: Int = defaultGameCount,
        mode: LottoGenerationMode = LottoGenerationMode.BASIC,
        seed: Long = random.nextLong(),
        historyThroughRound: Int = history.size,
        recentPriorDraws: Double = 32.0,
        patternModel: LotteryPatternModel = LotteryPatternModel(),
        middleGapNumbers: Set<Int>?,
        recordStages: ((Map<String, Any?>) -> Unit)? = null,
    ): List<LottoGeneratedTicket> = generateBalancedWithPrior(
        history, gameCount, mode, seed, historyThroughRound, recentPriorDraws = recentPriorDraws, patternModel = patternModel,
        recordStages = recordStages, middleGapNumbers = middleGapNumbers,
    )

    internal fun generateTracked(history: List<List<Int>>, seed: Long, through: Int, prior: Double,
        patternModel: LotteryPatternModel = LotteryPatternModel(),
        record: (Map<String, Any?>) -> Unit): List<LottoGeneratedTicket> = generateBalancedWithPrior(
        history, 5, LottoGenerationMode.PRECISE, seed, through, prior, true, record, patternModel)

    internal fun generateBalancedForPriorDesign(
        history: List<List<Int>>,
        seed: Long,
        historyThroughRound: Int,
        recentPriorDraws: Double,
    ): List<LottoGeneratedTicket> {
        require(recentPriorDraws == 32.0 || recentPriorDraws == 64.0) {
            "설계용 priorDraws는 32.0 또는 64.0만 사용할 수 있습니다."
        }
        return generateBalancedWithPrior(
            history, 5, LottoGenerationMode.BASIC, seed, historyThroughRound, recentPriorDraws,
            requireFullCandidatePool = true,
        )
    }

    private fun generateBalancedWithPrior(
        history: List<List<Int>>,
        gameCount: Int,
        mode: LottoGenerationMode,
        seed: Long,
        historyThroughRound: Int,
        recentPriorDraws: Double,
        requireFullCandidatePool: Boolean = false,
        recordStages: ((Map<String, Any?>) -> Unit)? = null,
        patternModel: LotteryPatternModel = LotteryPatternModel(),
        middleGapNumbers: Set<Int>? = null,
        portfolioReserved: Set<Long>? = null,
        hedgePool: LottoHedgePool.Result? = null,
        i09: LottoBalancedI09.Result? = null,
    ): List<LottoGeneratedTicket> {
        require(recentPriorDraws == 32.0 || recentPriorDraws == 64.0) { "지원하지 않는 로또 운영 priorDraws입니다." }
        if (history.isEmpty()) return emptyList()
        val randomSource = Random(seed)
        val normalizedHistory = history.map { it.sorted() }
        val trendProfile = buildTrendProfile(
            history = normalizedHistory,
            backtestStrategy = CoverageStrategy.BALANCED,
            historyThroughRound = historyThroughRound,
            includeBacktest = false,
            recentPriorDraws = recentPriorDraws,
            scoreModel = patternModel,
        )
        val lastDraw = normalizedHistory.first()

        return generateRankedTickets(
            gameCount = gameCount,
            generator = { generateRandomCombination(randomSource) },
            validator = ::isValidCandidate,
            scorer = { numbers ->
                scoreCandidate(
                    numbers = numbers,
                    trendProfile = trendProfile,
                    lastDraw = lastDraw,
                    strategy = CoverageStrategy.BALANCED,
                    captureFeatureSnapshot = false,
                )
            },
            commentBuilder = { numbers, score ->
                val overlap = numbers.count(lastDraw::contains)
                "${mode.label} 모드 · 적합 ${formatScore(score.totalScore)} · 데이터 ${formatScore(score.dataScore)} · " +
                    "패턴 ${formatScore(score.patternScore)} · 균형 ${formatScore(score.distributionScore)} · " +
                    "공동당첨회피 ${formatScore(score.avoidanceScore)} · ${weightLabel(CoverageStrategy.BALANCED, patternModel)} · " +
                    "직전겹침 ${overlap}개"
            },
            mode = mode,
            strategy = CoverageStrategy.BALANCED,
            featureBuilder = { numbers -> scoreCandidate(numbers, trendProfile, lastDraw, CoverageStrategy.BALANCED).featureSnapshotJson },
            generationSeed = seed,
            requireFullCandidatePool = requireFullCandidatePool,
            recordStages = recordStages,
            narrowingStrength = if (mode == LottoGenerationMode.PRECISE && recentPriorDraws == 64.0) 0.5 else 1.0,
            patternModel = patternModel,
            middleGapNumbers = middleGapNumbers,
            portfolioReserved = portfolioReserved,
            poolFrequencyRates = trendProfile.numberRates,
            hedgePool = hedgePool,
            i09 = i09,
        )
    }

    fun generateDiversified(history: List<List<Int>>, gameCount: Int = defaultGameCount, mode: LottoGenerationMode = LottoGenerationMode.BASIC,
        seed: Long = random.nextLong(), historyThroughRound: Int = history.size, patternModel: LotteryPatternModel = LotteryPatternModel(),
        recordStages: ((Map<String, Any?>) -> Unit)? = null) =
        generateDiversified(history, gameCount, mode, seed, historyThroughRound, patternModel, null, recordStages)

    fun generateDiversified(
        history: List<List<Int>>,
        gameCount: Int = defaultGameCount,
        mode: LottoGenerationMode = LottoGenerationMode.BASIC,
        seed: Long = random.nextLong(),
        historyThroughRound: Int = history.size,
        patternModel: LotteryPatternModel = LotteryPatternModel(),
        middleGapNumbers: Set<Int>?,
        recordStages: ((Map<String, Any?>) -> Unit)? = null,
    ): List<LottoGeneratedTicket> = diversified(history, gameCount, mode, seed, historyThroughRound, patternModel,
        middleGapNumbers, recordStages, null)

    internal fun generateRoundPortfolio(snapshot: LottoGenerationSnapshot, balanced: Boolean, seed: Long,
        reserved: Set<Long>, companions: List<Long> = emptyList(), record: (Map<String, Any?>) -> Unit): List<LottoGeneratedTicket> {
        val count = LottoBatchCoverage.PORTFOLIO_SIZE
        val config = org.json.JSONObject(snapshot.configJson)
        val poolPolicy = config.optString("frequencyPoolStudy")
        val method = config.optJSONObject("candidateSampling")?.optString("method")
        val i09 = if (balanced && method == LottoBalancedI09.POLICY)
            LottoBalancedI09.generate(snapshot.history, seed) else null
        val laboratory = LottoLaboratoryPool.Variant.forPolicy(method)
            ?.let { LottoLaboratoryPool.generate(snapshot.history, seed, it, snapshot.targetRoundNo, companions) }
        val hedgePool = laboratory?.raw ?: if (poolPolicy == LottoHedgePool.POLICY)
            LottoHedgePool.generate(snapshot.history, seed) else null
        return if (balanced) generateBalancedWithPrior(snapshot.history, count, LottoGenerationMode.PRECISE, seed,
            snapshot.historyThroughRound, snapshot.balancedRecentPriorDraws, true, record, snapshot.patternModel,
            snapshot.middleGapNumbers, reserved, hedgePool, i09)
        else diversified(snapshot.history, count, LottoGenerationMode.PRECISE, seed, snapshot.historyThroughRound,
            snapshot.patternModel, snapshot.middleGapNumbers, record, reserved,
            frequencyTrial = poolPolicy == LottoFrequencyPoolStudy.DIVERSIFIED_TRIAL, hedgePool = hedgePool,
            laboratory = laboratory)
    }

    internal fun extendRoundPortfolio(stage: Map<String, Any?>, snapshot: LottoGenerationSnapshot, seed: Long,
        prior: Set<Long>, reserved: Set<Long>): List<LottoGeneratedTicket> {
        val mode = LottoGenerationMode.PRECISE
        val strategy = CoverageStrategy.valueOf(LottoDesignRecordJson.string(stage.getValue("strategy")))
        val pool = LottoDesignRecordJson.list(stage.getValue("pool")).map { LottoDesignRecordJson.string(it).split(',').map(String::toInt) }
        val masks = pool.map(LottoBatchCoverage::mask)
        val unavailable = prior + reserved
        val order = LottoDesignRecordJson.list(stage.getValue("order")).map(LottoDesignRecordJson::integer)
        val picks = mutableListOf<Int>()
        val i09 = stage["rankingBasis"] == LottoBalancedI09.POLICY
        val method = org.json.JSONObject(snapshot.configJson).optJSONObject("candidateSampling")?.optString("method")
        val variant = LottoLaboratoryPool.Variant.forPolicy(method)
        val direct2162 = variant?.is2162 == true
        if (direct2162) {
            picks += LottoLaboratory2162.select(masks, unavailable, LottoBatchCoverage.PORTFOLIO_SIZE)
        } else if (i09) {
            val ranked = LottoDesignRecordJson.list(stage.getValue("ranked")).map(LottoDesignRecordJson::integer)
            picks += LottoBalancedI09.extend(masks, order, ranked, seed, unavailable)
        } else {
            val bands = if (strategy == CoverageStrategy.BALANCED) order.chunked(mode.finalistPoolSize) else listOf(order)
            for (band in bands) {
                val eligible = band.filter { masks[it] !in unavailable && variant?.excludesQ4Game(masks[it]) != true }
                val count = minOf(eligible.size, LottoBatchCoverage.PORTFOLIO_SIZE - picks.size)
                if (count == 0) continue
                val previous = prior + picks.map(masks::get)
                picks += LottoBatchCoverage.selectByOverlap(eligible.map(masks::get), count, emptySet(), previous).map(eligible::get)
                if (picks.size == LottoBatchCoverage.PORTFOLIO_SIZE) break
            }
        }
        require(picks.isNotEmpty()) { "이번 회차의 원본 후보에서 추천할 수 있는 서로 다른 조합을 모두 확인했습니다." }
        val scores = LottoDesignRecordJson.list(stage.getValue("allScores"))
        val strength = LottoDesignRecordJson.decimal(stage.getValue("narrowingStrength"))
        val history = snapshot.history.map { it.sorted() }
        val profile = buildTrendProfile(history, backtestStrategy = strategy, historyThroughRound = snapshot.historyThroughRound,
            recentPriorDraws = if (strategy == CoverageStrategy.BALANCED) snapshot.balancedRecentPriorDraws else 32.0,
            scoreModel = snapshot.patternModel).let {
            val config = org.json.JSONObject(snapshot.configJson)
            if (strategy == CoverageStrategy.DIVERSIFIED && (LottoFrequencyPoolStudy.comparesWithUniform(config.optString("frequencyPoolStudy")) ||
                    LottoLaboratoryPool.isPolicy(config.optJSONObject("candidateSampling")?.optString("method"))))
                it.withNeutralNumberEvidence() else it
        }
        return picks.map { index ->
            val row = LottoDesignRecordJson.list(scores[index]).map(LottoDesignRecordJson::decimal)
            val numbers = pool[index]
            val base = scoreCandidate(numbers, profile, history.first(), strategy)
            val score = LottoAnalysisScore(row[0], row[1], row[2], row[3], row[4], base.validationScore)
            LottoGeneratedTicket(numbers, if (i09) LottoBalancedI09.LABEL else if (direct2162) LottoLaboratoryPool.THIRD_SOURCE_LABEL else
                "정밀 모드 · 적합 ${formatScore(row[0])} · 데이터 ${formatScore(row[1])} · " +
                "패턴 ${formatScore(row[2])} · 분산 ${formatScore(row[3])} · 공동당첨회피 ${formatScore(row[4])}",
                score, mode.name, seed, selectionFeatures(base.featureSnapshotJson, numbers, row[0], strategy,
                    snapshot.patternModel, snapshot.middleGapNumbers, strength))
        }
    }

    /** 설계 재생은 직전 회차까지의 이력만 받는다. 당첨 등위 대조는 모든 묶음을 고른 뒤 호출부에서 수행한다. */
    internal fun historicalPools(history: List<List<Int>>, throughRound: Int, seed: Long): Map<String, LottoReplayPool> {
        require(history.isNotEmpty() && history.size == throughRound)
        val mode = LottoGenerationMode.PRECISE
        val profile = buildTrendProfile(history, backtestStrategy = CoverageStrategy.BALANCED, historyThroughRound = throughRound)
        val neutralEvidence = profile.numberEvidence.mapValues { 50.0 }
        val gap = MiddleFrequencyGapComparison.lottoNumbers(history, throughRound)
        val random = Random(seed)
        val uniform = linkedSetOf<Long>()
        while (uniform.size < mode.candidatePoolSize) uniform += LottoBatchCoverage.mask(generateRandomCombination(random))
        val frequency = LottoFrequencyPoolStudy.freeze(profile.numberRates, seed)
        val weighted = LottoDesignRecordJson.list(frequency.getValue("masks")).map(LottoDesignRecordJson::longInteger)
        require(weighted.size == mode.candidatePoolSize) { "${throughRound + 1}회 빈도 반영 원본이 불완전합니다." }

        return listOf("uniform" to uniform.toList(), "frequency" to weighted).associate { (source, masks) ->
            val games = masks.map { mask -> (1..maxNumber).filter { n -> (mask and (1L shl (n - 1))) != 0L } }
            val selections = mutableMapOf<String, LottoReplaySelection>()
            for (strategy in CoverageStrategy.entries) {
                val base = profile.copy(scoreWeights = baseScoreWeights(strategy))
                fun select(model: TrendProfile): LottoReplaySelection {
                    val scores = games.map { game ->
                        val score = scoreCandidate(game, model, history.first(), strategy, captureFeatureSnapshot = false).totalScore
                        if (gap == null) score else MiddleFrequencyGapComparison.lottoScore(score, game, gap)
                    }
                    val ordered = games.indices.sortedByDescending { scores[it] }.map(masks::get)
                    val top = ordered.take(mode.finalistPoolSize)
                    fun firstTwenty(pool: List<Long>) =
                        LottoBatchCoverage.selectByOverlap(pool, LottoBatchCoverage.PORTFOLIO_SIZE, emptySet()).map(pool::get)
                    return LottoReplaySelection(top, firstTwenty(top), firstTwenty(ordered))
                }
                // 원본 추출 효과는 같은 순위식으로 비교하고, 운영 기본 점수는 별도 참조로 남긴다.
                selections["${strategy.name}.neutral"] = select(base.copy(numberEvidence = neutralEvidence))
                if (source == "uniform") selections["${strategy.name}.standard"] = select(base)
            }
            source to LottoReplayPool(masks, selections)
        }
    }

    private fun diversified(history: List<List<Int>>, gameCount: Int, mode: LottoGenerationMode, seed: Long,
        historyThroughRound: Int, patternModel: LotteryPatternModel, middleGapNumbers: Set<Int>?,
        recordStages: ((Map<String, Any?>) -> Unit)?, portfolioReserved: Set<Long>?, frequencyTrial: Boolean = false,
        hedgePool: LottoHedgePool.Result? = null, laboratory: LottoLaboratoryPool.Result? = null): List<LottoGeneratedTicket> {
        if (history.isEmpty()) return emptyList()

        val randomSource = Random(seed)
        val normalizedHistory = history.map { it.sorted() }
        val trendProfile = buildTrendProfile(
            history = normalizedHistory,
            backtestStrategy = CoverageStrategy.DIVERSIFIED,
            historyThroughRound = historyThroughRound,
            includeBacktest = false,
            scoreModel = patternModel,
        ).let { if (frequencyTrial || hedgePool != null) it.withNeutralNumberEvidence() else it }
        val lastDraw = normalizedHistory.first()

        return generateRankedTickets(
            gameCount = gameCount,
            generator = { generateRandomCombination(randomSource) },
            validator = ::isValidCandidate,
            scorer = { numbers ->
                scoreCandidate(
                    numbers = numbers,
                    trendProfile = trendProfile,
                    lastDraw = lastDraw,
                    strategy = CoverageStrategy.DIVERSIFIED,
                    captureFeatureSnapshot = false,
                )
            },
            commentBuilder = { numbers, score ->
                val carryCount = numbers.count(lastDraw::contains)
                "${mode.label} 모드 · 적합 ${formatScore(score.totalScore)} · 데이터 ${formatScore(score.dataScore)} · " +
                    "패턴 ${formatScore(score.patternScore)} · 분산 ${formatScore(score.distributionScore)} · " +
                    "공동당첨회피 ${formatScore(score.avoidanceScore)} · ${weightLabel(CoverageStrategy.DIVERSIFIED, patternModel)} · " +
                    "이월 ${carryCount}개"
            },
            mode = mode,
            strategy = CoverageStrategy.DIVERSIFIED,
            featureBuilder = { numbers -> scoreCandidate(numbers, trendProfile, lastDraw, CoverageStrategy.DIVERSIFIED).featureSnapshotJson },
            generationSeed = seed,
            patternModel = patternModel,
            recordStages = recordStages,
            requireFullCandidatePool = recordStages != null,
            middleGapNumbers = middleGapNumbers,
            portfolioReserved = portfolioReserved,
            poolFrequencyRates = trendProfile.numberRates,
            frequencyTrial = frequencyTrial,
            hedgePool = hedgePool,
            laboratory = laboratory,
        )
    }

    fun generateChatGpt(
        history: List<List<Int>>,
        gameCount: Int = defaultGameCount,
        mode: LottoGenerationMode = LottoGenerationMode.BASIC,
    ): List<LottoGeneratedTicket> =
        generateBalanced(history = history, gameCount = gameCount, mode = mode)

    fun generateGemini(
        history: List<List<Int>>,
        gameCount: Int = defaultGameCount,
        mode: LottoGenerationMode = LottoGenerationMode.BASIC,
    ): List<LottoGeneratedTicket> =
        generateDiversified(history = history, gameCount = gameCount, mode = mode)

    fun generateRandomControl(
        gameCount: Int = defaultGameCount,
        seed: Long = random.nextLong(),
    ): List<LottoGeneratedTicket> {
        val randomSource = Random(seed)
        val tickets = linkedSetOf<List<Int>>()
        while (tickets.size < gameCount) {
            tickets += generateRandomCombination(randomSource)
        }
        return tickets.map { numbers ->
            LottoGeneratedTicket(
                numbers = numbers,
                comment = "완전 무작위 대조군",
                generationMode = "CONTROL",
                generationSeed = seed,
            )
        }
    }

    fun configurationSnapshot(recentPriorDraws: Double = 32.0): String {
        require(recentPriorDraws == 32.0 || recentPriorDraws == 64.0)
        return configurationSnapshotWithPrior(recentPriorDraws)
    }

    internal fun configurationSnapshotForPriorDesign(recentPriorDraws: Double): String {
        require(recentPriorDraws == 32.0 || recentPriorDraws == 64.0) {
            "설계용 priorDraws는 32.0 또는 64.0만 사용할 수 있습니다."
        }
        return configurationSnapshotWithPrior(recentPriorDraws)
    }

    private fun configurationSnapshotWithPrior(recentPriorDraws: Double): String =
        """
        {
          "snapshotSchema": 2,
          "generationVersion": "$CURRENT_GENERATION_VERSION",
          "ticketFeatureSnapshotSchema": $CURRENT_FEATURE_SNAPSHOT_SCHEMA_VERSION,
          "numberRange": [1, $maxNumber],
          "pickCount": $pickCount,
          "defaultGameCount": $defaultGameCount,
          "candidateMaxAttemptMultiplier": 20,
          "history": {
            "recentWindow": $recentTrendWindow,
            "recentBlendWeight": $recentTrendBlendWeight,
            "analysisWindow": 180,
            "minimumBacktestTrainingDraws": $minimumBacktestTrainingDraws,
            "minimumBacktestSamples": $minimumBacktestSamples,
            "backtestRandomCandidateCount": $backtestRandomCandidateCount,
            "backtestStrategyCandidateCount": $backtestStrategyCandidateCount,
            "backtestSampleCount": $backtestSampleCount,
            "historyAnalysisMaximumScore": $historyAnalysisMaximumScore,
            "evidenceWindows": [
              {"size": 16, "weight": 0.20, "priorDraws": $recentPriorDraws},
              {"size": 52, "weight": 0.25, "priorDraws": 52.0},
              {"size": 156, "weight": 0.25, "priorDraws": 90.0},
              {"size": "ALL", "weight": 0.30, "priorDraws": 160.0}
            ]
          },
          "modes": {
            "FAST": {"candidatePoolSize": ${LottoGenerationMode.FAST.candidatePoolSize}, "finalistPoolSize": ${LottoGenerationMode.FAST.finalistPoolSize}},
            "BASIC": {"candidatePoolSize": ${LottoGenerationMode.BASIC.candidatePoolSize}, "finalistPoolSize": ${LottoGenerationMode.BASIC.finalistPoolSize}},
            "PRECISE": {"candidatePoolSize": ${LottoGenerationMode.PRECISE.candidatePoolSize}, "finalistPoolSize": ${LottoGenerationMode.PRECISE.finalistPoolSize}}
          },
          "baseFilter": {
            "numberRange": [1, 45],
            "pickCount": 6,
            "duplicatesAllowed": false,
            "statisticalPatterns": "SCORING_ONLY"
          },
          "candidateSampling": {
            "method": "UNIFORM_WITHOUT_REPLACEMENT",
            "historicalEvidenceApplied": "SCORING_ONLY"
          },
          "evidence": {
            "numberRateCenter": 50.0,
            "numberRateScale": 120.0,
            "pairSmoothing": 2.0,
            "pairLogScale": 28.0,
            "transitionPrior": 24.0,
            "transitionLogScale": 18.0,
            "shapeProfiles": ["sortedPosition", "adjacentGapPosition", "consecutivePairCount"]
          },
          "adaptiveValidation": {
            "historyBasis": "MAIN_ONLY",
            "gapThresholds": [5, 10, 15],
            "minimumTrainingDraws": $adaptiveMinimumTrainingDraws,
            "minimumEvaluationRounds": $adaptiveMinimumEvaluationRounds,
            "minimumOpportunities": $adaptiveMinimumOpportunities,
            "priorOpportunities": $adaptivePriorOpportunities,
            "segmentCount": $adaptiveSegmentCount,
            "significanceZ": $adaptiveSignificanceZ,
            "sum": {
              "recentWindow": $recentTrendWindow,
              "fixedAverage": $theoreticalSumAverage,
              "minimumImprovementRate": $minimumSumImprovementRate,
              "inactiveBehavior": "STRUCTURAL_ONLY"
            }
          },
          "scoreComposition": {
            "data": {"number": 0.55, "pair": 0.30, "gap": 0.15},
            "pattern": {
              "history": 0.65,
              "transition": 0.35,
              "transitionShape": 0.90,
              "transitionCarry": 0.10
            },
            "backtest": {"data": 0.60, "pattern": 0.40},
            "backtestStrategyMatched": false,
            "backtestScope": "reduced_diagnostic_48_candidates",
            "backtestEvaluationUse": "weight_selection_diagnostic",
            "backtestIndependentFinalEvaluation": false,
            "implementationId": "lotto-fixed-base-weights-v1",
            "operatingWeightPolicy": "user_approved_strategy_base_weights",
            "operatingBacktestEnabled": false,
            "backtestSeedRule": "fixed_experiment_seed_and_target_round_only",
            "backtestEligibleCandidateBaseline": true,
            "backtestWeightCalibration": {
              "operatingApplicationEnabled": false,
              "scope": "offline_diagnostic_only_not_adoption_evidence",
              "components": ["data", "pattern", "distribution"],
              "minimumSamples": $minimumBacktestSamples,
              "minimumWeightTrainingSamples": $minimumBacktestWeightTrainingSamples,
              "minimumHoldoutSamples": $minimumBacktestHoldoutSamples,
              "maximumAdjustment": $maximumBacktestWeightAdjustment,
              "normalized": true,
              "walkForwardGamesPerGroup": $defaultGameCount,
              "applyRule": "holdout_not_worse_than_base_and_control"
            },
            "avoidanceCenter": 50.0,
            "avoidanceScale": 5.0
          },
          "finalSelection": {
            "overlapPenalties": {"two": 1.5, "three": 5.0, "fourOrMore": 10.0},
            "multipleUsePenaltyMultiplier": 2.4,
            "maximumNumberUsesPerFiveGames": 2,
            "balancedMaximumPairwiseOverlap": 2,
            "diversifiedMaximumPairwiseOverlap": 2,
            "previousDrawOverlap": {
              "twoMatchPenalty": 0.0,
              "threeMatchPenalty": $previousDrawThreeMatchPenalty,
              "fourPlusMatchPenalty": $previousDrawFourPlusMatchPenalty,
              "batchHardLimit": false
            }
          },
          "balanced": {
            "verifiedRecentSumTolerance": 42.0,
            "recentOddTolerance": 2.5,
            "recentLowTolerance": 2.5,
            "maximumPerDecadeBucket": 3,
            "variance": [35.0, 263.0],
            "selectionOverlapWeight": 1.0,
            "repeatedNumberPenalty": 0.7,
            "repeatedPairPenalty": 1.3,
            "newCoverageWeight": 1.0,
            "bucketBonusWeight": 0.45,
            "avoidanceScoreWeight": 0.03,
            "dataWeight": 0.45,
            "patternWeight": 0.35,
            "distributionWeight": 0.20
          },
          "diversified": {
            "minimumHighCount": 0,
            "minimumSpread": 22,
            "minimumDecadeBuckets": 3,
            "maximumSameTailCount": 3,
            "minimumAcValue": 4,
            "distributionScoring": "HISTORY_FIT",
            "selectionOverlapWeight": 1.45,
            "repeatedNumberPenalty": 1.15,
            "repeatedPairPenalty": 2.25,
            "newCoverageWeight": 1.55,
            "bucketBonusWeight": 0.7,
            "avoidanceScoreWeight": 0.05,
            "dataWeight": 0.40,
            "patternWeight": 0.20,
            "distributionWeight": 0.40
          },
          "publicPickAvoidance": {
            "highNumberMinimum": 32,
            "birthdayMaximum": 31,
            "birthdayPenaltyByHighCount": {"zero": 6.0, "one": 2.5},
            "birthdayHeavyPenalty": {"six": 4.0, "five": 1.8},
            "simplePatternPenalty": 3.0,
            "sameTailPenalty": 1.2,
            "roundNumberPenalty": 0.8,
            "highNumberBonus": 1.1,
            "bucketBonus": 0.7,
            "acValueBonus": 0.35
          },
          "randomControl": {
            "gameCount": $defaultGameCount,
            "seedPersisted": true,
            "randomImplementation": "kotlin.random.Random",
            "uniformWithoutReplacementWithinTicket": true,
            "uniqueTicketsWithinRound": true
          }
        }
        """.trimIndent()

    private fun buildTrendProfile(
        history: List<List<Int>>,
        includeBacktest: Boolean = false,
        backtestStrategy: CoverageStrategy,
        historyThroughRound: Int = history.size,
        recentPriorDraws: Double = 32.0,
        scoreModel: LotteryPatternModel = LotteryPatternModel(),
    ): TrendProfile {
        val recentWindow = history.take(minOf(recentTrendWindow, history.size)).ifEmpty { history }
        val longFrequency = buildFrequencyMap(history)
        val longPairFrequency = buildPairFrequencyMap(history)
        val historyAnalysis = buildHistoryAnalysisProfile(history)
        val lastSeenGap = buildLastSeenGap(history)
        val gapValidationProfile = buildGapValidationProfile(history)
        val sumValidationProfile = buildSumValidationProfile(history)
        val backtestProfile = if (includeBacktest) {
            buildBacktestProfile(history, backtestStrategy, historyThroughRound)
        } else {
            BacktestProfile()
        }

        val numberRates = buildNumberRates(history, recentPriorDraws)
        return TrendProfile(
            recentSumAverage = blendRecentTrend(
                recentWindow.map(List<Int>::sum).average(),
                historyAnalysis.sumAverage,
            ),
            recentOddAverage = blendRecentTrend(
                recentWindow.map { draw -> draw.count { it % 2 != 0 } }.average(),
                historyAnalysis.oddAverage,
            ),
            recentLowAverage = blendRecentTrend(
                recentWindow.map { draw -> draw.count { it <= 22 } }.average(),
                historyAnalysis.lowAverage,
            ),
            recentBucketAverage = blendRecentTrend(
                recentWindow.map(::decadeBucketCount).average(),
                historyAnalysis.bucketAverage,
            ),
            numberRates = numberRates,
            numberEvidence = numberRates.mapValues { (_, rate) -> (50.0 + (rate / baseAppearanceRate - 1.0) * 120.0).coerceIn(0.0, 100.0) },
            pairEvidence = buildPairEvidence(history, longFrequency, longPairFrequency),
            currentGaps = lastSeenGap,
            gapEvidence = buildGapEvidence(lastSeenGap, gapValidationProfile),
            gapValidationProfile = gapValidationProfile,
            sumValidationProfile = sumValidationProfile,
            transitionProfile = buildTransitionProfile(history),
            historyAnalysis = historyAnalysis,
            backtestProfile = backtestProfile,
            scoreWeights = effectiveScoreWeights(backtestStrategy, scoreModel),
        )
    }

    private fun generateRandomCombination(randomSource: Random = random): List<Int> {
        val selected = mutableSetOf<Int>()
        while (selected.size < pickCount) {
            selected += randomSource.nextInt(maxNumber) + 1
        }
        return selected.sorted()
    }

    private fun blendRecentTrend(recentAverage: Double, longAverage: Double): Double =
        recentAverage * recentTrendBlendWeight + longAverage * (1.0 - recentTrendBlendWeight)

    private fun isValidCandidate(numbers: List<Int>): Boolean =
        numbers.size == pickCount &&
            numbers.distinct().size == pickCount &&
            numbers.all { it in 1..maxNumber }

    private fun TrendProfile.withNeutralNumberEvidence() = copy(numberEvidence = numberEvidence.mapValues { 50.0 })

    private fun generateRankedTickets(
        gameCount: Int,
        generator: () -> List<Int>,
        validator: (List<Int>) -> Boolean,
        scorer: (List<Int>) -> CandidateScore,
        commentBuilder: (List<Int>, CandidateScore) -> String,
        mode: LottoGenerationMode,
        strategy: CoverageStrategy,
        generationSeed: Long,
        requireFullCandidatePool: Boolean = false,
        featureBuilder: (List<Int>) -> String? = { null },
        recordStages: ((Map<String, Any?>) -> Unit)? = null,
        narrowingStrength: Double = 1.0,
        patternModel: LotteryPatternModel = LotteryPatternModel(),
        middleGapNumbers: Set<Int>? = null,
        portfolioReserved: Set<Long>? = null,
        poolFrequencyRates: Map<Int, Double>? = null,
        frequencyTrial: Boolean = false,
        hedgePool: LottoHedgePool.Result? = null,
        laboratory: LottoLaboratoryPool.Result? = null,
        i09: LottoBalancedI09.Result? = null,
    ): List<LottoGeneratedTicket> {
        val portfolio = portfolioReserved != null
        require(!portfolio || gameCount == LottoBatchCoverage.PORTFOLIO_SIZE)
        require(middleGapNumbers == null || (mode == LottoGenerationMode.PRECISE && (gameCount == 5 || portfolio) && recordStages != null))
        val candidates = linkedSetOf<List<Int>>()
        val maxAttempts = mode.candidatePoolSize * 20
        var attempt = 0

        while (laboratory == null && i09 == null && candidates.size < mode.candidatePoolSize && attempt < maxAttempts) {
            val candidate = generator().sorted()
            if (validator(candidate)) {
                candidates += candidate
            }
            attempt++
        }

        require(laboratory != null || i09 != null || (!requireFullCandidatePool && middleGapNumbers == null) || candidates.size == mode.candidatePoolSize) {
            "설계용 후보 생성 실패: 시드=$generationSeed, 후보 수=${candidates.size}, 필요=${mode.candidatePoolSize}"
        }
        val rawMasks = i09?.masks ?: hedgePool?.masks
        val frequencyPool = if (portfolio && recordStages != null && rawMasks == null)
            LottoFrequencyPoolStudy.freeze(requireNotNull(poolFrequencyRates), generationSeed) else null
        val pool = if (rawMasks != null) {
            require(portfolio && rawMasks.size == mode.candidatePoolSize)
            rawMasks.map { mask -> (1..maxNumber).filter { n -> (mask and (1L shl (n - 1))) != 0L } }
        } else if (frequencyTrial) {
            require(strategy == CoverageStrategy.DIVERSIFIED && portfolio && mode == LottoGenerationMode.PRECISE)
            val masks = LottoDesignRecordJson.list(requireNotNull(frequencyPool).getValue("masks"))
            require(masks.size == mode.candidatePoolSize) { "분산형 빈도 반영 후보 부족: 시드=$generationSeed, 후보 수=${masks.size}" }
            masks.map { raw ->
                val mask = LottoDesignRecordJson.longInteger(raw)
                (1..maxNumber).filter { n -> (mask and (1L shl (n - 1))) != 0L }
            }
        } else candidates.toList()
        fun baselineScore(numbers: List<Int>): ScoredCandidate {
            val base = scorer(numbers)
            return ScoredCandidate(numbers, base.copy(totalScore = (base.totalScore +
                patternModel.adjustment(numbers.joinToString(","), lotto = true)).coerceIn(0.0, 100.0)))
        }
        val baselineScores = pool.map(::baselineScore)
        val allScored = if (middleGapNumbers.isNullOrEmpty()) baselineScores else baselineScores.map { candidate ->
            val adjusted = MiddleFrequencyGapComparison.lottoScore(candidate.score.totalScore, candidate.numbers, middleGapNumbers)
            if (adjusted == candidate.score.totalScore) candidate else candidate.copy(score = candidate.score.copy(totalScore = adjusted))
        }
        val ordered = i09?.order?.map(allScored::get) ?: allScored.sortedByDescending { it.score.totalScore }
        val scored = i09?.ranked?.map(allScored::get) ?: ordered.take(mode.finalistPoolSize)

        val selectionTrace = recordStages?.let { mutableMapOf<List<Int>, Map<String, Any?>>() }
        val effectiveStrength = if (strategy.name in patternModel.reducedFinalDiversity)
            narrowingStrength * (1.0 - maximumBacktestWeightAdjustment) else narrowingStrength
        fun selectPortfolio(ranking: List<ScoredCandidate>, restrictToTop: Boolean = strategy == CoverageStrategy.BALANCED): List<ScoredCandidate> {
            val eligible = if (restrictToTop) ranking.take(mode.finalistPoolSize) else ranking
            return LottoBatchCoverage.selectByOverlap(eligible.map { LottoBatchCoverage.mask(it.numbers) },
                gameCount, requireNotNull(portfolioReserved)).map(eligible::get)
        }
        val compression = laboratory?.let {
            LottoLaboratoryPool.compress(it.order, generationSeed, requireNotNull(portfolioReserved), it.variant, it.q01241)
        }
        val (previous, coverage, selected) = when {
            i09 != null -> BatchSelection(emptyList(), null, LottoBalancedI09.compress(
                i09.masks, i09.ranked, generationSeed, requireNotNull(portfolioReserved)).map(allScored::get))
            laboratory?.variant?.is2162 == true -> {
                val indices = LottoLaboratory2162.select(laboratory.order, requireNotNull(portfolioReserved), gameCount)
                require(indices.size == gameCount) { "실험실 3의 중복 없는 추천 묶음이 부족합니다." }
                BatchSelection(emptyList(), null, indices.map(allScored::get))
            }
            compression != null -> {
                val rankedByMask = ordered.associateBy { LottoBatchCoverage.mask(it.numbers) }
                val first = compression.final.map(rankedByMask::getValue)
                val other = ordered.filterNot {
                    val mask = LottoBatchCoverage.mask(it.numbers)
                    mask in compression.final || laboratory?.variant?.excludesQ4Game(mask) == true
                }
                val rest = LottoBatchCoverage.selectByOverlap(other.map { LottoBatchCoverage.mask(it.numbers) },
                    gameCount - first.size, requireNotNull(portfolioReserved), compression.final).map(other::get)
                BatchSelection(emptyList(), null, first + rest)
            }
            portfolio -> BatchSelection(emptyList(), null, selectPortfolio(ordered))
            else -> selectBatch(scored, gameCount, mode, strategy, effectiveStrength, selectionTrace)
        }
        val changed = coverage != null && coverage.selectedWins > coverage.previousWins
        require(recordStages == null || selected.size == gameCount) { "단계 평가의 전체 게임 수를 확보하지 못했습니다." }
        if (recordStages != null) {
            val ids = pool.withIndex().associate { it.value to it.index }
            val rawComparison = if (laboratory != null || i09 != null) null else if (frequencyTrial || hedgePool != null) {
                val rankedUniform = candidates.map { numbers ->
                    val base = baselineScore(numbers).score.totalScore
                    val total = middleGapNumbers?.let { MiddleFrequencyGapComparison.lottoScore(base, numbers, it) } ?: base
                    LottoBatchCoverage.mask(numbers) to total
                }
                val orderedMasks = rankedUniform.sortedByDescending { it.second }.map { it.first }
                val eligible = if (strategy == CoverageStrategy.BALANCED) orderedMasks.take(mode.finalistPoolSize) else orderedMasks
                val firstFive = LottoBatchCoverage.selectByOverlap(eligible, LottoRoundPortfolio.GAMES_PER_SET,
                    requireNotNull(portfolioReserved)).map(eligible::get)
                val recipe = hedgePool?.let { mapOf("policy" to LottoHedgePool.POLICY, "seed" to generationSeed.toString(),
                    "rawPoolGeneration" to it.metadata) } ?: (requireNotNull(frequencyPool) + ("policy" to LottoFrequencyPoolStudy.DIVERSIFIED_TRIAL))
                recipe + mapOf(
                    "masks" to rankedUniform.map { it.first }, "attempts" to attempt,
                    "uniformFirstFive" to firstFive,
                    (if (hedgePool != null) "recommendedFirstFive" else "frequencyFirstFive") to
                        selected.take(LottoRoundPortfolio.GAMES_PER_SET).map { LottoBatchCoverage.mask(it.numbers) })
            } else frequencyPool
            val rangeStudy = if (portfolioReserved != null && i09 == null) {
                val eligibleTop = scored.count { LottoBatchCoverage.mask(it.numbers) !in portfolioReserved }
                val balanced = strategy == CoverageStrategy.BALANCED
                val top = when {
                    balanced -> selected
                    eligibleTop < gameCount -> emptyList()
                    else -> selectPortfolio(ordered, restrictToTop = true)
                }
                val full = if (balanced) selectPortfolio(ordered, restrictToTop = false) else selected
                LottoSelectionRangeStudy(top.map { ids.getValue(it.numbers) }, full.map { ids.getValue(it.numbers) }, eligibleTop)
            } else null
            val gapBatches = middleGapNumbers?.let {
                val baseline = if (allScored === baselineScores) selected else {
                    val ranking = baselineScores.sortedByDescending { candidate -> candidate.score.totalScore }
                    if (portfolio) selectPortfolio(ranking) else selectBatch(ranking.take(mode.finalistPoolSize),
                        gameCount, mode, strategy, effectiveStrength).selected
                }
                baseline.chunked(5).zip(selected.chunked(5)) { before, after ->
                    MiddleFrequencyGapComparison.freezeBatch(before.map { it.numbers }, after.map { it.numbers })
                }
            }
            recordStages(mapOf("pool" to pool.map { it.joinToString(",") },
                "mode" to mode.name, "strategy" to strategy.name, "narrowingStrength" to effectiveStrength,
                "rankingWeights" to effectiveScoreWeights(strategy, patternModel).let {
                    listOf(it.data, it.pattern, it.distribution, strategy.avoidanceScoreWeight)
                },
                "batchCoverage" to coverage?.let { mapOf("policy" to LottoBatchCoverage.POLICY,
                    "total" to LottoBatchCoverage.TOTAL, "before" to it.previousWins, "after" to it.selectedWins,
                    "previousSelected" to previous.map { game -> ids.getValue(game.numbers) }) },
                "selectionTrace" to if (changed) emptyMap<String, Any?>() else selectionTrace.orEmpty().mapKeys { ids.getValue(it.key).toString() },
                "ranked" to scored.map { ids.getValue(it.numbers) }, "scores" to scored.map { it.score.totalScore },
                "allScores" to allScored.mapIndexed { index, candidate -> candidate.score.let { score ->
                    listOf(score.totalScore, score.dataScore, score.patternScore, score.distributionScore,
                        score.avoidanceScore, score.previousDrawOverlapPenalty,
                        patternModel.adjustment(candidate.numbers.joinToString(","), lotto = true)).let {
                            if (middleGapNumbers == null) it else it + (score.totalScore - baselineScores[index].score.totalScore)
                        } } },
                "scoreColumns" to listOfNotNull("종합", "데이터", "패턴", "분산", "공동당첨 회피", "직전 중복 감점", "반복 패턴 보정",
                    middleGapNumbers?.let { "중간 빈도 가점" }),
                "order" to ordered.map { ids.getValue(it.numbers) },
                "selectionReasons" to scored.associate { candidate ->
                    ids.getValue(candidate.numbers).toString() to if (candidate in selected) "SELECTED"
                    else if (portfolio) "PORTFOLIO_OVERLAP"
                    else if (changed) "EXACT_BATCH_COVERAGE"
                    else requireNotNull(selectionTrace?.get(candidate.numbers)).getValue("reason")
                },
                "selected" to selected.map { ids.getValue(it.numbers) },
                "attempts" to (i09?.attempts ?: hedgePool?.metadata?.getValue("attempts")
                    ?: if (frequencyTrial) requireNotNull(frequencyPool).getValue("attempts") else attempt)) +
                (gapBatches?.let { mapOf("gapBatch" to it.first()) } ?: emptyMap()) +
                (rawComparison?.let { mapOf("frequencyPoolStudy" to it) } ?: emptyMap()) +
                (compression?.let {
                    val byMask = pool.mapIndexed { index, numbers -> LottoBatchCoverage.mask(numbers) to index }.toMap()
                    val steps = buildMap<String, Any> {
                        if (laboratory?.variant?.is2162 == true) {
                            put("case", LottoLaboratory2162.COMPRESSION)
                        } else if (laboratory?.variant?.r5Compression != null) {
                            put("case", requireNotNull(laboratory.variant.r5Compression))
                            if (laboratory.variant.isQ01241) {
                                put("r5", it.initial.map(byMask::getValue))
                                put("m02682", it.middle.map(byMask::getValue))
                            }
                        } else {
                            put("case", LottoLaboratoryPool.COMPRESSION_CASE)
                            put("initial", it.initial.map(byMask::getValue))
                            put("middle", it.middle.map(byMask::getValue))
                            if (laboratory?.variant == LottoLaboratoryPool.Variant.C5) put("initialMethod", "C5")
                        }
                        put("final", it.final.map(byMask::getValue))
                    }
                    mapOf("rawPoolGeneration" to requireNotNull(hedgePool).metadata, "laboratoryCompression" to steps)
                } ?: emptyMap()) +
                (if (i09 != null) mapOf(
                    "rankingBasis" to LottoBalancedI09.POLICY,
                    "rankingReason" to "I09-03 상위 1,560개 중 구간별 1개 선정에서 제외",
                    "rawPoolGeneration" to mapOf("policy" to LottoBalancedI09.POLICY, "seed" to generationSeed.toString(),
                        "attempts" to i09.attempts)
                ) else if (portfolio) mapOf(
                    "selectionRangeStudy" to requireNotNull(rangeStudy).json(),
                    "shortlistVariants" to shortlistVariants(allScored, scored.map { ids.getValue(it.numbers) }.toSet(),
                        strategy, patternModel, middleGapNumbers)
                ) else emptyMap()) +
                (if (portfolio) mapOf("portfolioPolicy" to LottoBatchCoverage.PORTFOLIO_POLICY,
                    "firstFour" to LottoRoundPortfolio.firstFour(selected.map { it.numbers }, generationSeed),
                    "reservedIndices" to pool.indices.filter { LottoBatchCoverage.mask(pool[it]) in portfolioReserved.orEmpty() },
                    "otherGapBatches" to gapBatches.orEmpty().drop(1)) else emptyMap()))
        }
        return selected.mapIndexed { index, candidate ->
            LottoGeneratedTicket(
                numbers = candidate.numbers,
                comment = when {
                    i09 != null -> LottoBalancedI09.LABEL
                    laboratory?.variant?.is2162 == true -> LottoLaboratoryPool.THIRD_SOURCE_LABEL
                    laboratory?.variant?.r5Compression != null && index < LottoLaboratoryPool.FINAL_SIZE ->
                        "실험실 2 · R5-${laboratory.variant.r5Compression}"
                    else -> commentBuilder(candidate.numbers, candidate.score)
                },
                score = candidate.score.toAnalysisScore(),
                generationMode = mode.name,
                generationSeed = generationSeed,
                featureSnapshotJson = selectionFeatures(candidate.score.featureSnapshotJson ?: featureBuilder(candidate.numbers),
                    candidate.numbers, candidate.score.totalScore, strategy, patternModel, middleGapNumbers, effectiveStrength),
            )
        }
    }

    // 후보 번호를 다시 저장하지 않고 같은 풀의 상위 260개에서 교체된 인덱스만 고정한다.
    private fun shortlistVariants(pool: List<ScoredCandidate>, ranked: Set<Int>, strategy: CoverageStrategy,
        model: LotteryPatternModel, gap: Set<Int>?): Map<String, Any?> {
        val adjustment = pool.map { model.adjustment(it.numbers.joinToString(","), lotto = true) }
        val gapPoints = pool.map { candidate -> gap?.let { candidate.numbers.count(it::contains) } ?: 0 }
        return LotteryPatternModel.scoreComponents.filter { it != model.reducedScoreComponents[strategy.name] }.associateWith { key ->
            val weights = effectiveScoreWeights(strategy, model.copy(reducedScoreComponents = model.reducedScoreComponents + (strategy.name to key)))
            val totals = DoubleArray(pool.size) { i ->
                val score = pool[i].score
                val base = weightedTotal(score.dataScore, score.patternScore, score.distributionScore, score.avoidanceScore,
                    score.previousDrawOverlapPenalty, strategy, weights)
                ((base + adjustment[i]).coerceIn(0.0, 100.0) + gapPoints[i]).coerceAtMost(100.0)
            }
            val alternative = pool.indices.sortedByDescending { totals[it] }.take(ranked.size).toSet()
            mapOf("weights" to listOf(weights.data, weights.pattern, weights.distribution, strategy.avoidanceScoreWeight),
                "entered" to (alternative - ranked).toList(), "removed" to (ranked - alternative).toList())
        }
    }

    private fun selectionFeatures(original: String?, numbers: List<Int>, total: Double, strategy: CoverageStrategy,
        model: LotteryPatternModel, gap: Set<Int>?, strength: Double): String? {
        if (model.throughRound == 0 && gap == null) return original
        return org.json.JSONObject(original ?: "{}").apply {
            if (strategy.name in model.reducedScoreComponents) {
                optJSONObject("scoreCalibration")?.put("operatingWeightPolicy", LotteryPatternModel.SCORE_POLICY)
                    ?.put("learnedWeightsApplied", true)
            }
            put("patternModel", org.json.JSONObject(model.json()))
            put("selectionDiversityStrength", strength)
            put("patternAdjustment", model.adjustment(numbers.joinToString(","), lotto = true))
            gap?.let {
                put("gapBatchPolicy", MiddleFrequencyGapComparison.LOTTO_BATCH_POLICY)
                put("middleGapMatches", numbers.count(it::contains))
            }
            put("adjustedTotalScore", total)
        }.toString()
    }

    private data class BatchSelection(val previous: List<ScoredCandidate>, val coverage: LottoBatchCoverage.Selection?,
        val selected: List<ScoredCandidate>)

    private fun selectBatch(ranked: List<ScoredCandidate>, gameCount: Int, mode: LottoGenerationMode,
        strategy: CoverageStrategy, strength: Double, trace: MutableMap<List<Int>, Map<String, Any?>>? = null): BatchSelection {
        val previous = pickDiverseTopGames(ranked, gameCount, strategy, strength, trace)
        val coverage = if (mode == LottoGenerationMode.PRECISE && gameCount == 5 && previous.size == 5)
            LottoBatchCoverage.select(ranked.map { LottoBatchCoverage.mask(it.numbers) }, previous.map(ranked::indexOf),
                strategy.maximumPairwiseOverlap ?: pickCount) else null
        return BatchSelection(previous, coverage, coverage?.indices?.map(ranked::get) ?: previous)
    }

    internal fun freezeGapBatchFromStage(stage: Map<String, Any?>, pool: List<String>, rows: List<List<Any?>>,
        afterIndices: List<Int>, scores: DoubleArray): Map<String, Any?> {
        val selected = selectTrackedFinalists(stage, pool, rows, afterIndices, scores)
        val before = LottoDesignRecordJson.list(stage.getValue("selected")).map {
            pool[LottoDesignRecordJson.integer(it)].split(',').map(String::toInt)
        }
        return MiddleFrequencyGapComparison.freezeBatch(before, selected.map { pool[it].split(',').map(String::toInt) })
    }

    internal fun selectTrackedFinalists(stage: Map<String, Any?>, pool: List<String>, rows: List<List<Any?>>,
        indices: List<Int>, scores: DoubleArray): List<Int> {
        val ranked = indices.map { index ->
            val row = rows[index].map(LottoDesignRecordJson::decimal)
            ScoredCandidate(pool[index].split(',').map(String::toInt),
                CandidateScore(scores[index], row[1], row[2], row[3], row[4], row[5], null, null))
        }
        val strategy = CoverageStrategy.valueOf(LottoDesignRecordJson.string(stage.getValue("strategy")))
        val strength = LottoDesignRecordJson.decimal(stage.getValue("narrowingStrength"))
        val selected = selectBatch(ranked, 5, LottoGenerationMode.PRECISE, strategy, strength).selected
        require(selected.size == 5) { "로또 비교 최종 5게임을 확보하지 못했습니다." }
        return selected.map { indices[ranked.indexOf(it)] }
    }

    private fun pickDiverseTopGames(
        candidates: List<ScoredCandidate>,
        gameCount: Int,
        strategy: CoverageStrategy,
        narrowingStrength: Double = 1.0,
        trace: MutableMap<List<Int>, Map<String, Any?>>? = null,
    ): List<ScoredCandidate> {
        if (candidates.isEmpty()) return emptyList()

        val selected = mutableListOf<ScoredCandidate>()
        val remaining = candidates.toMutableList()

        selected += remaining.removeFirst()
        if (gameCount == 1 && trace != null) {
            for (candidate in remaining) trace[candidate.numbers] = mapOf("reason" to "TOTAL_SCORE",
                "step" to 1, "baseGap" to candidate.score.totalScore - selected.first().score.totalScore)
        }

        while (selected.size < gameCount && remaining.isNotEmpty()) {
            val pairwiseSelectable = strategy.maximumPairwiseOverlap?.let { maximumOverlap ->
                remaining.filter { candidate ->
                    selected.all { picked ->
                        candidate.numbers.intersect(picked.numbers.toSet()).size <= maximumOverlap
                    }
                }
            } ?: remaining
            val maximumNumberUses = maxOf(2, (gameCount * pickCount + maxNumber - 1) / maxNumber)
            val numberUsage = selected.flatMap { it.numbers }.groupingBy { it }.eachCount()
            val usageSelectable = pairwiseSelectable.filter { candidate ->
                candidate.numbers.all { number -> (numberUsage[number] ?: 0) < maximumNumberUses }
            }
            val selectable = usageSelectable
            if (trace != null) {
                val pairwise = pairwiseSelectable.toHashSet()
                val eligible = selectable.toHashSet()
                for (candidate in remaining) {
                    if (candidate in eligible || trace[candidate.numbers]?.containsKey("blockedAt") == true) continue
                    trace[candidate.numbers] = trace[candidate.numbers].orEmpty() + mapOf(
                        "blockedAt" to selected.size + 1,
                        "reason" to if (candidate in pairwise) "NUMBER_REUSE" else "PAIR_OVERLAP")
                }
            }
            if (selectable.isEmpty()) break

            val coverage = selected.flatMap { it.numbers }.toSet()
            val selectedPairs = selected.flatMap { drawPairs(it.numbers) }.toSet()
            val adjustedScores = trace?.let { mutableMapOf<List<Int>, Double>() }
            fun selectionScore(candidate: ScoredCandidate): Double {
                val overlapPenalty = selected.sumOf { picked ->
                    val overlap = candidate.numbers.intersect(picked.numbers.toSet()).size
                    when {
                        overlap >= 4 -> 10.0
                        overlap == 3 -> 5.0
                        overlap == 2 -> 1.5
                        else -> 0.0
                    }
                } * strategy.selectionOverlapWeight
                val repeatedNumberPenalty = candidate.numbers.sumOf { number ->
                    when (numberUsage[number] ?: 0) {
                        0 -> 0.0
                        1 -> strategy.repeatedNumberPenalty
                        else -> strategy.repeatedNumberPenalty * 2.4
                    }
                }
                val repeatedPairPenalty = drawPairs(candidate.numbers).count { it in selectedPairs } * strategy.repeatedPairPenalty
                val newCoverage = candidate.numbers.count { it !in coverage } * strategy.newCoverageWeight
                val spacingBonus = decadeBucketCount(candidate.numbers) * strategy.bucketBonusWeight
                return candidate.score.totalScore +
                    narrowingStrength * (newCoverage - overlapPenalty - repeatedNumberPenalty - repeatedPairPenalty + spacingBonus)
            }
            val next = selectable.maxByOrNull { candidate ->
                selectionScore(candidate).also { adjustedScores?.put(candidate.numbers, it) }
            } ?: break
            if (trace != null && adjustedScores != null && selectable.size > 1) {
                val winningScore = adjustedScores.getValue(next.numbers)
                for (other in selectable) {
                    if (other == next) continue
                    val rawGap = other.score.totalScore - next.score.totalScore
                    val adjustedGap = adjustedScores.getValue(other.numbers) - winningScore
                    trace[other.numbers] = mapOf("step" to selected.size + 1, "reason" to "DIVERSITY_ADJUSTED_SCORE",
                        "comparedWith" to next.numbers,
                        "baseGap" to rawGap, "diversityGap" to adjustedGap - rawGap, "adjustedGap" to adjustedGap)
                }
            }
            selected += next
            remaining.remove(next)
        }

        return selected.take(gameCount)
    }

    private fun scoreCandidate(
        numbers: List<Int>,
        trendProfile: TrendProfile,
        lastDraw: List<Int>,
        strategy: CoverageStrategy,
        captureFeatureSnapshot: Boolean = true,
    ): CandidateScore {
        val pairs = drawPairs(numbers)
        val numberScore = numbers.map { trendProfile.numberEvidence.getValue(it) }.average()
        val pairScore = pairs.map { trendProfile.pairEvidence.getValue(it) }.average()
        val gapScore = numbers.map { trendProfile.gapEvidence.getValue(it) }.average()
        val dataScore = (numberScore * 0.55 + pairScore * 0.30 + gapScore * 0.15).coerceIn(0.0, 100.0)
        val historyPatternScore =
            (scoreHistoryAnalysisCandidate(numbers, trendProfile.historyAnalysis) / historyAnalysisMaximumScore * 100.0)
                .coerceIn(0.0, 100.0)
        val transitionScore = scoreTransitionPattern(numbers, lastDraw, trendProfile.transitionProfile)
        val patternScore = (historyPatternScore * 0.65 + transitionScore * 0.35).coerceIn(0.0, 100.0)
        val distributionScore = scoreDistribution(numbers, trendProfile, strategy)
        val avoidanceScore = (50.0 + publicPickAvoidanceScore(numbers) * 5.0).coerceIn(0.0, 100.0)
        val previousDrawOverlapPenalty = previousDrawOverlapPenalty(numbers.count(lastDraw::contains))
        val totalScore = weightedTotal(dataScore, patternScore, distributionScore, avoidanceScore,
            previousDrawOverlapPenalty, strategy, trendProfile.scoreWeights)
        val featureSnapshotJson = if (captureFeatureSnapshot) {
            buildFeatureSnapshotJson(
                numbers = numbers,
                lastDraw = lastDraw,
                trendProfile = trendProfile,
                numberScore = numberScore,
                pairScore = pairScore,
                gapScore = gapScore,
                historyPatternScore = historyPatternScore,
                transitionScore = transitionScore,
            )
        } else {
            null
        }

        return CandidateScore(
            totalScore = totalScore,
            dataScore = dataScore,
            patternScore = patternScore,
            distributionScore = distributionScore,
            avoidanceScore = avoidanceScore,
            previousDrawOverlapPenalty = previousDrawOverlapPenalty,
            validationScore = trendProfile.backtestProfile.averagePercentile.takeIf {
                trendProfile.backtestProfile.sampleCount > 0
            },
            featureSnapshotJson = featureSnapshotJson,
        )
    }

    private fun weightedTotal(data: Double, pattern: Double, distribution: Double, avoidance: Double, penalty: Double,
        strategy: CoverageStrategy, weights: ScoreWeights): Double =
        (data * weights.data + pattern * weights.pattern + distribution * weights.distribution - penalty +
            (avoidance - 50.0) * strategy.avoidanceScoreWeight).coerceIn(0.0, 100.0)

    private fun previousDrawOverlapPenalty(overlapCount: Int): Double = when {
        overlapCount >= 4 -> previousDrawFourPlusMatchPenalty
        overlapCount == 3 -> previousDrawThreeMatchPenalty
        else -> 0.0
    }

    private fun buildFeatureSnapshotJson(
        numbers: List<Int>,
        lastDraw: List<Int>,
        trendProfile: TrendProfile,
        numberScore: Double,
        pairScore: Double,
        gapScore: Double,
        historyPatternScore: Double,
        transitionScore: Double,
    ): String {
        val candidateGaps = numbers.map { number -> trendProfile.currentGaps.getValue(number) }
        val candidateVariance = numberVariance(numbers)
        val maximumDecadeBucketCount = decadeBucketCounts(numbers).values.maxOrNull() ?: 0
        val maximumTailCount = numbers.groupingBy { number -> number % 10 }.eachCount().values.maxOrNull() ?: 0
        val gapEvidenceJson = gapThresholds.joinToString(separator = ",") { threshold ->
            val evidence = trendProfile.gapValidationProfile.evidenceByThreshold[threshold]
            "\"$threshold\":" + if (evidence == null) {
                "null"
            } else {
                buildString {
                    append("{")
                    append("\"roundCount\":").append(evidence.roundCount).append(",")
                    append("\"opportunityCount\":").append(evidence.opportunityCount).append(",")
                    append("\"actualHitCount\":").append(evidence.actualHitCount).append(",")
                    append("\"expectedHitCount\":").append(evidence.expectedHitCount.toJsonNumber()).append(",")
                    append("\"observedRate\":").append(evidence.observedRate.toJsonNumber()).append(",")
                    append("\"smoothedLift\":").append(evidence.smoothedLift.toJsonNumber()).append(",")
                    append("\"zScore\":").append(evidence.zScore.toJsonNumber()).append(",")
                    append("\"stableDirection\":").append(evidence.stableDirection).append(",")
                    append("\"applied\":").append(evidence.applied).append(",")
                    append("\"appliedLift\":").append(evidence.appliedLift.toJsonNumber())
                    append("}")
                }
            }
        }
        val sumValidation = trendProfile.sumValidationProfile

        return buildString {
            append("{")
            append("\"schemaVersion\":").append(CURRENT_FEATURE_SNAPSHOT_SCHEMA_VERSION).append(",")
            append("\"historyBasis\":\"MAIN_ONLY\",")
            append("\"candidate\":{")
            append("\"sum\":").append(numbers.sum()).append(",")
            append("\"oddCount\":").append(numbers.count { it % 2 != 0 }).append(",")
            append("\"lowCount\":").append(numbers.count { it <= 22 }).append(",")
            append("\"highCount\":").append(numbers.count { it >= 32 }).append(",")
            append("\"spread\":").append(numbers.last() - numbers.first()).append(",")
            append("\"variance\":").append(candidateVariance.toJsonNumber()).append(",")
            append("\"decadeBucketCount\":").append(decadeBucketCount(numbers)).append(",")
            append("\"maximumDecadeBucketCount\":").append(maximumDecadeBucketCount).append(",")
            append("\"maximumTailCount\":").append(maximumTailCount).append(",")
            append("\"consecutivePairCount\":").append(consecutivePairCount(numbers)).append(",")
            append("\"acValue\":").append(acValue(numbers)).append(",")
            val carryCount = numbers.count(lastDraw::contains)
            append("\"carryCount\":").append(carryCount).append(",")
            append("\"carryPenalty\":").append(previousDrawOverlapPenalty(carryCount).toJsonNumber()).append(",")
            append("\"recentSumAverage\":").append(trendProfile.recentSumAverage.toJsonNumber()).append(",")
            append("\"recentSumDeviation\":")
                .append(abs(numbers.sum() - trendProfile.recentSumAverage).toJsonNumber()).append(",")
            append("\"gap5Count\":").append(candidateGaps.count { it >= 5 }).append(",")
            append("\"gap10Count\":").append(candidateGaps.count { it >= 10 }).append(",")
            append("\"gap15Count\":").append(candidateGaps.count { it >= 15 })
            append("},")
            append("\"componentScores\":{")
            append("\"number\":").append(numberScore.toJsonNumber()).append(",")
            append("\"pair\":").append(pairScore.toJsonNumber()).append(",")
            append("\"gap\":").append(gapScore.toJsonNumber()).append(",")
            append("\"historyPattern\":").append(historyPatternScore.toJsonNumber()).append(",")
            append("\"transition\":").append(transitionScore.toJsonNumber())
            append("},")
            append("\"gapValidation\":{").append(gapEvidenceJson).append("},")
            append("\"sumValidation\":{")
            append("\"sampleCount\":").append(sumValidation.sampleCount).append(",")
            append("\"recentMeanAbsoluteError\":")
                .append(sumValidation.recentMeanAbsoluteError.toJsonNumber()).append(",")
            append("\"fixedMeanAbsoluteError\":")
                .append(sumValidation.fixedMeanAbsoluteError.toJsonNumber()).append(",")
            append("\"improvementRate\":").append(sumValidation.improvementRate.toJsonNumber()).append(",")
            append("\"stableImprovement\":").append(sumValidation.stableImprovement).append(",")
            append("\"applied\":").append(sumValidation.applied)
            append("},")
            append("\"scoreCalibration\":{")
            append("\"operatingWeightPolicy\":\"user_approved_strategy_base_weights\",")
            append("\"diagnosticPerformed\":").append(trendProfile.backtestProfile.simulationSampleCount > 0).append(",")
            append("\"dataWeight\":").append(trendProfile.scoreWeights.data.toJsonNumber()).append(",")
            append("\"patternWeight\":").append(trendProfile.scoreWeights.pattern.toJsonNumber()).append(",")
            append("\"distributionWeight\":").append(trendProfile.scoreWeights.distribution.toJsonNumber()).append(",")
            append("\"walkForwardSamples\":").append(trendProfile.backtestProfile.simulationSampleCount).append(",")
            append("\"strategyAverageMatchCount\":")
                .append(trendProfile.backtestProfile.strategyAverageMatchCount
                    .takeIf { trendProfile.backtestProfile.simulationSampleCount > 0 }?.toJsonNumber() ?: "null").append(",")
            append("\"controlAverageMatchCount\":")
                .append(trendProfile.backtestProfile.controlAverageMatchCount
                    .takeIf { trendProfile.backtestProfile.simulationSampleCount > 0 }?.toJsonNumber() ?: "null").append(",")
            append("\"averageMatchDifference\":")
                .append(trendProfile.backtestProfile.averageMatchDifference
                    .takeIf { trendProfile.backtestProfile.simulationSampleCount > 0 }?.toJsonNumber() ?: "null").append(",")
            append("\"learnedWeightsApplied\":false")
            append("}")
            append("}")
        }
    }

    private fun Double.toJsonNumber(): String = if (isFinite()) toString() else "null"

    private fun baseScoreWeights(strategy: CoverageStrategy): ScoreWeights =
        ScoreWeights(
            data = strategy.dataWeight,
            pattern = strategy.patternWeight,
            distribution = strategy.distributionWeight,
        )

    private fun effectiveScoreWeights(strategy: CoverageStrategy, model: LotteryPatternModel): ScoreWeights {
        val component = model.reducedScoreComponents[strategy.name] ?: return baseScoreWeights(strategy)
        val base = listOf(strategy.dataWeight, strategy.patternWeight, strategy.distributionWeight)
        val adjusted = base.mapIndexed { index, weight ->
            if (LotteryPatternModel.scoreComponents[index] == component) weight * (1.0 - maximumBacktestWeightAdjustment) else weight
        }
        val sum = adjusted.sum()
        return ScoreWeights(adjusted[0] / sum, adjusted[1] / sum, adjusted[2] / sum)
    }

    private fun weightLabel(strategy: CoverageStrategy, model: LotteryPatternModel): String =
        if (strategy.name in model.reducedScoreComponents || strategy.name in model.reducedFinalDiversity) "시험 적용 가중치" else "승인 기본 가중치"

    internal fun rankingWeights(strategyName: String, model: LotteryPatternModel = LotteryPatternModel()): List<Double> = CoverageStrategy.valueOf(strategyName).let {
        val weights = effectiveScoreWeights(it, model)
        listOf(weights.data, weights.pattern, weights.distribution, it.avoidanceScoreWeight)
    }

    private fun proposeBacktestScoreWeights(
        strategy: CoverageStrategy,
        backtestProfile: BacktestProfile,
    ): ScoreWeights {
        val baseWeights = baseScoreWeights(strategy)
        if (backtestProfile.sampleCount < minimumBacktestWeightTrainingSamples) return baseWeights

        val reliability =
            (backtestProfile.sampleCount - minimumBacktestWeightTrainingSamples + 1).toDouble() /
                (backtestSampleCount - minimumBacktestHoldoutSamples - minimumBacktestWeightTrainingSamples + 1).toDouble()

        fun adjustment(percentile: Double): Double =
            1.0 + ((percentile - 50.0) / 50.0) * maximumBacktestWeightAdjustment * reliability.coerceIn(0.0, 1.0)

        val adjustedData = baseWeights.data * adjustment(backtestProfile.dataAveragePercentile)
        val adjustedPattern = baseWeights.pattern * adjustment(backtestProfile.patternAveragePercentile)
        val adjustedDistribution =
            baseWeights.distribution * adjustment(backtestProfile.distributionAveragePercentile)
        val total = adjustedData + adjustedPattern + adjustedDistribution
        if (total <= 0.0) return baseWeights

        return ScoreWeights(
            data = adjustedData / total,
            pattern = adjustedPattern / total,
            distribution = adjustedDistribution / total,
        )
    }

    private fun buildFrequencyMap(history: List<List<Int>>): Map<Int, Int> {
        val frequency = (1..maxNumber).associateWith { 0 }.toMutableMap()
        history.flatten().forEach { number ->
            frequency[number] = frequency.getValue(number) + 1
        }
        return frequency
    }

    private fun buildPairFrequencyMap(history: List<List<Int>>): Map<Pair<Int, Int>, Int> {
        val frequency = mutableMapOf<Pair<Int, Int>, Int>()
        for (first in 1 until maxNumber) {
            for (second in first + 1..maxNumber) {
                frequency[first to second] = 0
            }
        }
        history.forEach { draw ->
            drawPairs(draw).forEach { pair ->
                frequency[pair] = frequency.getValue(pair) + 1
            }
        }
        return frequency
    }

    private fun buildNumberRates(
        history: List<List<Int>>,
        recentPriorDraws: Double = 32.0,
    ): Map<Int, Double> {
        val windows = listOf(
            EvidenceWindow(size = 16, weight = 0.20, priorDraws = recentPriorDraws),
            EvidenceWindow(size = 52, weight = 0.25, priorDraws = 52.0),
            EvidenceWindow(size = 156, weight = 0.25, priorDraws = 90.0),
            EvidenceWindow(size = history.size, weight = 0.30, priorDraws = 160.0),
        )

        return (1..maxNumber).associateWith { number ->
            windows.sumOf { window ->
                val draws = history.take(minOf(window.size, history.size))
                val occurrenceCount = draws.count { number in it }
                val smoothedRate =
                    (occurrenceCount + window.priorDraws * baseAppearanceRate) /
                        (draws.size + window.priorDraws)
                smoothedRate * window.weight
            }
        }
    }

    private fun buildPairEvidence(
        history: List<List<Int>>,
        numberFrequency: Map<Int, Int>,
        pairFrequency: Map<Pair<Int, Int>, Int>,
    ): Map<Pair<Int, Int>, Double> {
        if (history.isEmpty()) return pairFrequency.mapValues { 50.0 }
        val withinDrawCorrection =
            maxNumber.toDouble() * (pickCount - 1) / (pickCount * (maxNumber - 1))

        return pairFrequency.mapValues { (pair, observedCount) ->
            val expectedCount =
                numberFrequency.getValue(pair.first).toDouble() *
                    numberFrequency.getValue(pair.second) /
                    history.size * withinDrawCorrection
            val smoothedLift = (observedCount + 2.0) / (expectedCount + 2.0)
            (50.0 + ln(smoothedLift) * 28.0).coerceIn(0.0, 100.0)
        }
    }

    private fun buildGapEvidence(
        currentGaps: Map<Int, Int>,
        validationProfile: GapValidationProfile,
    ): Map<Int, Double> = (1..maxNumber).associateWith { number ->
        val evidence = validationProfile.evidenceForGap(currentGaps.getValue(number))
        val appliedLift = evidence?.appliedLift ?: 0.0
        (50.0 + appliedLift * 100.0).coerceIn(0.0, 100.0)
    }

    private fun buildGapValidationProfile(history: List<List<Int>>): GapValidationProfile {
        // 특정 미출현 구간의 우연한 단기 상승을 예측력으로 오인하지 않도록 시간 구간별 방향까지 확인한다.
        val chronologicalHistory = history.asReversed()
        val evaluationRoundCount = chronologicalHistory.size - adaptiveMinimumTrainingDraws
        if (evaluationRoundCount <= 0) return GapValidationProfile()

        val currentGaps = (1..maxNumber).associateWith { 0 }.toMutableMap()
        val seenNumbers = mutableSetOf<Int>()
        val totals = gapThresholds.associateWith { GapEvidenceAccumulator() }
        val segments = gapThresholds.associateWith {
            List(adaptiveSegmentCount) { GapEvidenceAccumulator() }
        }

        chronologicalHistory.forEachIndexed { index, draw ->
            if (index >= adaptiveMinimumTrainingDraws) {
                val segmentIndex = (
                    (index - adaptiveMinimumTrainingDraws) * adaptiveSegmentCount /
                        evaluationRoundCount
                    ).coerceIn(0, adaptiveSegmentCount - 1)
                val winningNumbers = draw.toSet()
                gapThresholds.forEach { threshold ->
                    val candidateCount = seenNumbers.count { number -> currentGaps.getValue(number) >= threshold }
                    val hitCount = winningNumbers.count { number ->
                        number in seenNumbers && currentGaps.getValue(number) >= threshold
                    }
                    totals.getValue(threshold).record(candidateCount, hitCount)
                    segments.getValue(threshold)[segmentIndex].record(candidateCount, hitCount)
                }
            }

            for (number in 1..maxNumber) {
                if (number in draw) {
                    currentGaps[number] = 0
                    seenNumbers += number
                } else if (number in seenNumbers) {
                    currentGaps[number] = currentGaps.getValue(number) + 1
                }
            }
        }

        return GapValidationProfile(
            evidenceByThreshold = gapThresholds.associateWith { threshold ->
                totals.getValue(threshold).toEvidence(
                    threshold = threshold,
                    segmentAccumulators = segments.getValue(threshold),
                )
            },
        )
    }

    private fun buildSumValidationProfile(history: List<List<Int>>): SumValidationProfile {
        // 최근 합 평균은 고정 이론 평균보다 지속적으로 오차가 작을 때만 분포 점수에 사용한다.
        val chronologicalHistory = history.asReversed()
        val evaluationRoundCount = chronologicalHistory.size - recentTrendWindow
        if (evaluationRoundCount <= 0) return SumValidationProfile()

        var recentAbsoluteErrorTotal = 0.0
        var fixedAbsoluteErrorTotal = 0.0
        val segmentRecentErrors = DoubleArray(adaptiveSegmentCount)
        val segmentFixedErrors = DoubleArray(adaptiveSegmentCount)
        val segmentSamples = IntArray(adaptiveSegmentCount)

        for (targetIndex in recentTrendWindow until chronologicalHistory.size) {
            val recentAverage = chronologicalHistory
                .subList(targetIndex - recentTrendWindow, targetIndex)
                .map(List<Int>::sum)
                .average()
            val actualSum = chronologicalHistory[targetIndex].sum().toDouble()
            val recentError = abs(actualSum - recentAverage)
            val fixedError = abs(actualSum - theoreticalSumAverage)
            val segmentIndex = (
                (targetIndex - recentTrendWindow) * adaptiveSegmentCount /
                    evaluationRoundCount
                ).coerceIn(0, adaptiveSegmentCount - 1)

            recentAbsoluteErrorTotal += recentError
            fixedAbsoluteErrorTotal += fixedError
            segmentRecentErrors[segmentIndex] += recentError
            segmentFixedErrors[segmentIndex] += fixedError
            segmentSamples[segmentIndex]++
        }

        val recentMeanAbsoluteError = recentAbsoluteErrorTotal / evaluationRoundCount
        val fixedMeanAbsoluteError = fixedAbsoluteErrorTotal / evaluationRoundCount
        val improvementRate = if (fixedMeanAbsoluteError > 0.0) {
            (fixedMeanAbsoluteError - recentMeanAbsoluteError) / fixedMeanAbsoluteError
        } else {
            0.0
        }
        val stableImprovement = segmentSamples.indices.all { index ->
            segmentSamples[index] > 0 &&
                segmentRecentErrors[index] / segmentSamples[index] <
                segmentFixedErrors[index] / segmentSamples[index]
        }

        return SumValidationProfile(
            sampleCount = evaluationRoundCount,
            recentMeanAbsoluteError = recentMeanAbsoluteError,
            fixedMeanAbsoluteError = fixedMeanAbsoluteError,
            improvementRate = improvementRate,
            stableImprovement = stableImprovement,
            applied = evaluationRoundCount >= adaptiveMinimumEvaluationRounds &&
                improvementRate >= minimumSumImprovementRate &&
                stableImprovement,
        )
    }

    private fun buildTransitionProfile(history: List<List<Int>>): TransitionProfile {
        if (history.size < 2) return TransitionProfile()
        val observations = (0 until history.lastIndex).map { targetIndex ->
            val target = history[targetIndex]
            val previous = history[targetIndex + 1]
            TransitionRecord(
                previousShape = drawShape(previous),
                targetPattern = drawPattern(target, previous),
            )
        }
        val currentShape = drawShape(history.first())
        val conditional = observations.filter { it.previousShape == currentShape }.map(TransitionRecord::targetPattern)
        val all = observations.map(TransitionRecord::targetPattern)
        return TransitionProfile(
            conditionalSampleCount = conditional.size,
            totalSampleCount = all.size,
            conditional = buildPatternCounts(conditional),
            all = buildPatternCounts(all),
        )
    }

    private fun buildPatternCounts(patterns: List<DrawPattern>): PatternCounts = PatternCounts(
        sumBuckets = patterns.groupingBy(DrawPattern::sumBucket).eachCount(),
        oddCounts = patterns.groupingBy(DrawPattern::oddCount).eachCount(),
        lowCounts = patterns.groupingBy(DrawPattern::lowCount).eachCount(),
        bucketCounts = patterns.groupingBy(DrawPattern::bucketCount).eachCount(),
        carryCounts = patterns.groupingBy(DrawPattern::carryCount).eachCount(),
    )

    private fun drawShape(numbers: List<Int>): DrawShape = DrawShape(
        sumBand = when {
            numbers.sum() < 120 -> 0
            numbers.sum() < 160 -> 1
            else -> 2
        },
        oddBand = when (numbers.count { it % 2 != 0 }) {
            in 0..2 -> 0
            3 -> 1
            else -> 2
        },
    )

    private fun drawPattern(numbers: List<Int>, previousDraw: List<Int>): DrawPattern = DrawPattern(
        sumBucket = numbers.sum() / 10,
        oddCount = numbers.count { it % 2 != 0 },
        lowCount = numbers.count { it <= 22 },
        bucketCount = decadeBucketCount(numbers),
        carryCount = numbers.count(previousDraw::contains),
    )

    private fun buildHistoryAnalysisProfile(history: List<List<Int>>): HistoryAnalysisProfile {
        val analysisWindow = history.take(minOf(180, history.size)).ifEmpty { history }.map(List<Int>::sorted)
        return HistoryAnalysisProfile(
            drawCount = analysisWindow.size,
            sumAverage = analysisWindow.map(List<Int>::sum).average(),
            spreadAverage = analysisWindow.map { draw -> draw.last() - draw.first() }.average(),
            varianceAverage = analysisWindow.map(::numberVariance).average(),
            acAverage = analysisWindow.map(::acValue).average(),
            oddAverage = analysisWindow.map { draw -> draw.count { it % 2 != 0 } }.average(),
            lowAverage = analysisWindow.map { draw -> draw.count { it <= 22 } }.average(),
            highAverage = analysisWindow.map { draw -> draw.count { it >= 32 } }.average(),
            bucketAverage = analysisWindow.map(::decadeBucketCount).average(),
            sumBuckets = analysisWindow.groupingBy { draw -> draw.sum() / 10 }.eachCount(),
            spreadBuckets = analysisWindow.groupingBy { draw -> (draw.last() - draw.first()) / 5 }.eachCount(),
            acBuckets = analysisWindow.groupingBy { draw -> acValue(draw) }.eachCount(),
            positionBuckets = (0 until pickCount).map { position ->
                analysisWindow.groupingBy { draw -> draw[position] }.eachCount()
            },
            adjacentGapBuckets = (0 until pickCount - 1).map { position ->
                analysisWindow.groupingBy { draw -> draw[position + 1] - draw[position] }.eachCount()
            },
            consecutivePairBuckets = analysisWindow.groupingBy(::consecutivePairCount).eachCount(),
        )
    }

    private fun buildBacktestProfile(
        history: List<List<Int>>,
        strategy: CoverageStrategy,
        historyThroughRound: Int,
    ): BacktestProfile {
        val roundEvidence = mutableListOf<BacktestRoundEvidence>()
        val maxSamples = minOf(backtestSampleCount, history.size - minimumBacktestTrainingDraws)
        if (maxSamples <= 0) return BacktestProfile()

        for (targetIndex in 0 until maxSamples) {
            val trainingHistory = history.drop(targetIndex + 1)
            if (trainingHistory.size < minimumBacktestTrainingDraws) continue
            val trainingProfile = buildTrendProfile(
                history = trainingHistory,
                includeBacktest = false,
                backtestStrategy = strategy,
            )
            val lastTrainingDraw = trainingHistory.first()
            val actualNumbers = history[targetIndex]
            val baselineSeed = 0x1F123BB5 xor ((historyThroughRound - targetIndex) * 10_007)
            val baselineRandom = Random(seed = baselineSeed)
            val randomScores = mutableListOf<CandidateScore>()
            var randomAttempt = 0
            val maximumRandomAttempts = backtestRandomCandidateCount * 200
            while (randomScores.size < backtestRandomCandidateCount && randomAttempt < maximumRandomAttempts) {
                randomAttempt++
                val randomNumbers = generateRandomCombination(baselineRandom)
                val randomEligible = isValidCandidate(randomNumbers)
                if (!randomEligible) continue
                randomScores += scoreCandidate(
                    numbers = randomNumbers,
                    trendProfile = trainingProfile,
                    lastDraw = lastTrainingDraw,
                    strategy = strategy,
                    captureFeatureSnapshot = false,
                )
            }
            if (randomScores.isEmpty()) continue

            val actualEligible = isValidCandidate(actualNumbers)
            val actualCandidateScore = actualNumbers.takeIf { actualEligible }?.let { numbers ->
                scoreCandidate(
                    numbers = numbers,
                    trendProfile = trainingProfile,
                    lastDraw = lastTrainingDraw,
                    strategy = strategy,
                    captureFeatureSnapshot = false,
                )
            }
            val strategyCandidates = generateBacktestStrategyCandidates(
                trainingHistory = trainingHistory,
                trainingProfile = trainingProfile,
                lastTrainingDraw = lastTrainingDraw,
                strategy = strategy,
                randomSource = Random(seed = baselineSeed xor ((strategy.ordinal + 1) * 0x1F123BB5)),
            )
            val controlTickets = generateBacktestControlTickets(
                randomSource = Random(seed = baselineSeed xor 0x5F3759DF),
            )
            roundEvidence += BacktestRoundEvidence(
                actualNumbers = actualNumbers,
                totalPercentile = actualCandidateScore?.let { score ->
                    scorePercentile(
                        actualScore = score.dataScore * 0.60 + score.patternScore * 0.40,
                        baselineScores = randomScores.map { it.dataScore * 0.60 + it.patternScore * 0.40 },
                    )
                } ?: 0.0,
                dataPercentile = actualCandidateScore?.let { score ->
                    scorePercentile(score.dataScore, randomScores.map(CandidateScore::dataScore))
                } ?: 0.0,
                patternPercentile = actualCandidateScore?.let { score ->
                    scorePercentile(score.patternScore, randomScores.map(CandidateScore::patternScore))
                } ?: 0.0,
                distributionPercentile = actualCandidateScore?.let { score ->
                    scorePercentile(score.distributionScore, randomScores.map(CandidateScore::distributionScore))
                } ?: 0.0,
                strategyCandidates = strategyCandidates,
                controlTickets = controlTickets,
            )
        }

        if (roundEvidence.size < minimumBacktestSamples) {
            return BacktestProfile(sampleCount = roundEvidence.size)
        }

        val holdoutCount = maxOf(minimumBacktestHoldoutSamples, roundEvidence.size / 3)
            .coerceAtMost(roundEvidence.size - minimumBacktestWeightTrainingSamples)
        val holdoutEvidence = roundEvidence.take(holdoutCount)
        val weightTrainingEvidence = roundEvidence.drop(holdoutCount)
        val weightTrainingProfile = buildBacktestPercentileProfile(weightTrainingEvidence)
        val baseWeights = baseScoreWeights(strategy)
        val proposedWeights = proposeBacktestScoreWeights(strategy, weightTrainingProfile)
        val baseEvaluation = evaluateBacktestWeights(holdoutEvidence, strategy, baseWeights)
        val proposedEvaluation = evaluateBacktestWeights(holdoutEvidence, strategy, proposedWeights)
        val learnedWeights = proposedWeights.takeIf {
            proposedWeights != baseWeights &&
                proposedEvaluation.sampleCount >= minimumBacktestHoldoutSamples &&
                proposedEvaluation.strategyAverageMatchCount >= baseEvaluation.strategyAverageMatchCount &&
                proposedEvaluation.strategyAverageMatchCount >= proposedEvaluation.controlAverageMatchCount
        }
        val selectedEvaluation = if (learnedWeights != null) proposedEvaluation else baseEvaluation
        val percentileProfile = buildBacktestPercentileProfile(roundEvidence)

        return percentileProfile.copy(
            simulationSampleCount = selectedEvaluation.sampleCount,
            strategyAverageMatchCount = selectedEvaluation.strategyAverageMatchCount,
            controlAverageMatchCount = selectedEvaluation.controlAverageMatchCount,
            averageMatchDifference =
                selectedEvaluation.strategyAverageMatchCount - selectedEvaluation.controlAverageMatchCount,
            learnedScoreWeights = learnedWeights,
        )
    }

    private fun generateBacktestStrategyCandidates(
        trainingHistory: List<List<Int>>,
        trainingProfile: TrendProfile,
        lastTrainingDraw: List<Int>,
        strategy: CoverageStrategy,
        randomSource: Random,
    ): List<ScoredCandidate> {
        val candidates = linkedSetOf<List<Int>>()
        val maximumAttempts = backtestStrategyCandidateCount * 200
        var attempt = 0
        while (candidates.size < backtestStrategyCandidateCount && attempt < maximumAttempts) {
            attempt++
            val numbers = generateRandomCombination(randomSource)
            val eligible = isValidCandidate(numbers)
            if (eligible) candidates += numbers
        }
        return candidates.map { numbers ->
            ScoredCandidate(
                numbers = numbers,
                score = scoreCandidate(
                    numbers = numbers,
                    trendProfile = trainingProfile,
                    lastDraw = lastTrainingDraw,
                    strategy = strategy,
                    captureFeatureSnapshot = false,
                ),
            )
        }
    }

    private fun generateBacktestControlTickets(randomSource: Random): List<List<Int>> {
        val tickets = linkedSetOf<List<Int>>()
        while (tickets.size < defaultGameCount) {
            tickets += generateRandomCombination(randomSource)
        }
        return tickets.toList()
    }

    private fun buildBacktestPercentileProfile(evidence: List<BacktestRoundEvidence>): BacktestProfile {
        if (evidence.isEmpty()) return BacktestProfile()
        return BacktestProfile(
            sampleCount = evidence.size,
            averagePercentile = evidence.map(BacktestRoundEvidence::totalPercentile).average(),
            aboveRandomRate = evidence.count { it.totalPercentile > 50.0 }.toDouble() / evidence.size * 100.0,
            dataAveragePercentile = evidence.map(BacktestRoundEvidence::dataPercentile).average(),
            patternAveragePercentile = evidence.map(BacktestRoundEvidence::patternPercentile).average(),
            distributionAveragePercentile = evidence.map(BacktestRoundEvidence::distributionPercentile).average(),
        )
    }

    private fun evaluateBacktestWeights(
        evidence: List<BacktestRoundEvidence>,
        strategy: CoverageStrategy,
        weights: ScoreWeights,
    ): BacktestEvaluation {
        val roundResults = evidence.mapNotNull { round ->
            val reweightedCandidates = round.strategyCandidates
                .map { candidate ->
                    candidate.copy(
                        score = candidate.score.copy(
                            totalScore = (
                                candidate.score.dataScore * weights.data +
                                    candidate.score.patternScore * weights.pattern +
                                    candidate.score.distributionScore * weights.distribution -
                                    candidate.score.previousDrawOverlapPenalty +
                                    (candidate.score.avoidanceScore - 50.0) * strategy.avoidanceScoreWeight
                                ).coerceIn(0.0, 100.0),
                        ),
                    )
                }
                .sortedByDescending { candidate -> candidate.score.totalScore }
            val strategyTickets = pickDiverseTopGames(
                candidates = reweightedCandidates,
                gameCount = defaultGameCount,
                strategy = strategy,
            )
            if (strategyTickets.size < defaultGameCount || round.controlTickets.size < defaultGameCount) {
                return@mapNotNull null
            }
            val strategyAverage = strategyTickets
                .map { ticket -> ticket.numbers.count(round.actualNumbers::contains) }
                .average()
            val controlAverage = round.controlTickets
                .map { numbers -> numbers.count(round.actualNumbers::contains) }
                .average()
            strategyAverage to controlAverage
        }
        if (roundResults.isEmpty()) return BacktestEvaluation()
        return BacktestEvaluation(
            sampleCount = roundResults.size,
            strategyAverageMatchCount = roundResults.map { result -> result.first }.average(),
            controlAverageMatchCount = roundResults.map { result -> result.second }.average(),
        )
    }

    private fun scorePercentile(actualScore: Double, baselineScores: List<Double>): Double =
        baselineScores.count { it <= actualScore }.toDouble() / baselineScores.size * 100.0

    private fun buildLastSeenGap(history: List<List<Int>>): Map<Int, Int> {
        return (1..maxNumber).associateWith { number ->
            history.indexOfFirst { draw -> number in draw }.takeIf { it >= 0 } ?: history.size
        }
    }

    private fun scoreHistoryAnalysisCandidate(numbers: List<Int>, profile: HistoryAnalysisProfile): Double {
        if (profile.drawCount == 0) return 0.0
        val sum = numbers.sum()
        val spread = numbers.last() - numbers.first()
        val variance = numberVariance(numbers)
        val ac = acValue(numbers)
        val oddCount = numbers.count { it % 2 != 0 }
        val lowCount = numbers.count { it <= 22 }
        val highCount = numbers.count { it >= 32 }
        val bucketCount = decadeBucketCount(numbers)

        val shapeScore =
            max(0.0, 4.0 - abs(sum - profile.sumAverage) / 14.0) +
                max(0.0, 3.0 - abs(spread - profile.spreadAverage) * 0.18) +
                max(0.0, 3.0 - abs(variance - profile.varianceAverage) / 42.0) +
                max(0.0, 2.5 - abs(ac - profile.acAverage) * 0.45) +
                max(0.0, 2.0 - abs(oddCount - profile.oddAverage) * 0.55) +
                max(0.0, 2.0 - abs(lowCount - profile.lowAverage) * 0.5) +
                max(0.0, 2.0 - abs(highCount - profile.highAverage) * 0.55) +
                max(0.0, 1.8 - abs(bucketCount - profile.bucketAverage) * 0.65)
        val bucketScore =
            patternBucketScore(profile.sumBuckets, sum / 10) * 2.0 +
                patternBucketScore(profile.spreadBuckets, spread / 5) * 1.4 +
                patternBucketScore(profile.acBuckets, ac) * 1.2 +
                positionalPatternScore(numbers, profile.positionBuckets) * 1.0 +
                positionalPatternScore(adjacentGaps(numbers), profile.adjacentGapBuckets) * 0.8 +
                patternBucketScore(profile.consecutivePairBuckets, consecutivePairCount(numbers)) * 0.7

        return shapeScore + bucketScore
    }

    private fun positionalPatternScore(
        values: List<Int>,
        buckets: List<Map<Int, Int>>,
    ): Double {
        if (values.size != buckets.size || values.isEmpty()) return 0.0
        return values.indices.map { index ->
            patternBucketScore(buckets[index], values[index])
        }.average()
    }

    private fun patternBucketScore(buckets: Map<Int, Int>, bucket: Int): Double {
        val maxCount = buckets.values.maxOrNull()?.takeIf { it > 0 } ?: return 0.0
        val weightedCount =
            buckets.getOrDefault(bucket, 0).toDouble() +
                buckets.getOrDefault(bucket - 1, 0) * 0.45 +
                buckets.getOrDefault(bucket + 1, 0) * 0.45
        return weightedCount / (maxCount * 1.9)
    }

    private fun validationLabel(profile: BacktestProfile): String {
        if (profile.sampleCount < minimumBacktestSamples) return "표본부족"
        val level = when {
            profile.averagePercentile >= 55.0 -> "기준상회"
            profile.averagePercentile >= 47.0 -> "기준유사"
            else -> "기준미달"
        }
        val calibration = if (profile.learnedScoreWeights != null) "보정적용" else "기본유지"
        return "축소 선택 진단 · 독립 최종 평가 아님 · $level ${formatScore(profile.averagePercentile)} · " +
            "모의 ${formatScore(profile.strategyAverageMatchCount)}/무작위 ${formatScore(profile.controlAverageMatchCount)} · " +
            calibration
    }

    private fun formatScore(score: Double): String = "%.1f".format(score)

    private fun scoreTransitionPattern(
        numbers: List<Int>,
        lastDraw: List<Int>,
        profile: TransitionProfile,
    ): Double {
        if (profile.totalSampleCount == 0 || profile.conditionalSampleCount == 0) return 50.0
        val pattern = drawPattern(numbers, lastDraw)
        val shapeScores = listOf(
            transitionLiftScore(profile.conditional.sumBuckets, profile.all.sumBuckets, pattern.sumBucket, profile),
            transitionLiftScore(profile.conditional.oddCounts, profile.all.oddCounts, pattern.oddCount, profile),
            transitionLiftScore(profile.conditional.lowCounts, profile.all.lowCounts, pattern.lowCount, profile),
            transitionLiftScore(profile.conditional.bucketCounts, profile.all.bucketCounts, pattern.bucketCount, profile),
        )
        val carryScore =
            transitionLiftScore(profile.conditional.carryCounts, profile.all.carryCounts, pattern.carryCount, profile)
        val transitionScore = shapeScores.average() * 0.90 + carryScore * 0.10
        val reliability = profile.conditionalSampleCount.toDouble() / (profile.conditionalSampleCount + 24.0)
        return (50.0 + (transitionScore - 50.0) * reliability).coerceIn(0.0, 100.0)
    }

    private fun transitionLiftScore(
        conditionalCounts: Map<Int, Int>,
        allCounts: Map<Int, Int>,
        value: Int,
        profile: TransitionProfile,
    ): Double {
        val categoryCount = maxOf(conditionalCounts.keys.size, allCounts.keys.size, 1) + 1
        val conditionalRate =
            (conditionalCounts.getOrDefault(value, 0) + 1.0) /
                (profile.conditionalSampleCount + categoryCount)
        val overallRate =
            (allCounts.getOrDefault(value, 0) + 1.0) /
                (profile.totalSampleCount + categoryCount)
        return (50.0 + ln(conditionalRate / overallRate) * 18.0).coerceIn(0.0, 100.0)
    }

    private fun scoreDistribution(
        numbers: List<Int>,
        trendProfile: TrendProfile,
        strategy: CoverageStrategy,
    ): Double {
        val spread = numbers.last() - numbers.first()
        val variance = numberVariance(numbers)
        val oddCount = numbers.count { it % 2 != 0 }
        val lowCount = numbers.count { it <= 22 }
        val bucketCount = decadeBucketCount(numbers)

        return when (strategy) {
            CoverageStrategy.BALANCED -> {
                val profile = trendProfile.historyAnalysis
                val verifiedRecentSumScore = if (trendProfile.sumValidationProfile.applied) {
                    fitScore(numbers.sum().toDouble(), trendProfile.recentSumAverage, 52.0)
                } else {
                    50.0
                }
                listOf(
                    verifiedRecentSumScore,
                    fitScore(spread.toDouble(), profile.spreadAverage, 18.0),
                    fitScore(variance, profile.varianceAverage, 95.0),
                    fitScore(oddCount.toDouble(), trendProfile.recentOddAverage, 3.0),
                    fitScore(lowCount.toDouble(), trendProfile.recentLowAverage, 3.0),
                    fitScore(bucketCount.toDouble(), trendProfile.recentBucketAverage, 2.0),
                    (50.0 + lowMiddleHighBalanceScore(numbers) * 15.0).coerceIn(0.0, 100.0),
                ).average()
            }
            CoverageStrategy.DIVERSIFIED -> {
                val tailDuplicates = numbers.groupBy { it % 10 }.values.maxOfOrNull(List<Int>::size) ?: 1
                val profile = trendProfile.historyAnalysis
                listOf(
                    fitScore(spread.toDouble(), profile.spreadAverage, 20.0),
                    fitScore(variance, profile.varianceAverage, 120.0),
                    fitScore(bucketCount.toDouble(), profile.bucketAverage, 2.0),
                    fitScore(acValue(numbers).toDouble(), profile.acAverage, 5.0),
                    fitScore(numbers.count { it >= 32 }.toDouble(), profile.highAverage, 3.0),
                    fitScore(tailDuplicates.toDouble(), 1.9, 3.0),
                ).average()
            }
        }
    }

    private fun fitScore(value: Double, target: Double, tolerance: Double): Double =
        (100.0 - abs(value - target) / tolerance * 100.0).coerceIn(0.0, 100.0)

    private fun publicPickAvoidanceScore(numbers: List<Int>): Double {
        val highNumberCount = numbers.count { it >= 32 }
        val birthdayHeavyCount = numbers.count { it <= 31 }
        val birthdayPenalty = when (highNumberCount) {
            0 -> 6.0
            1 -> 2.5
            else -> 0.0
        }
        val birthdayHeavyPenalty = when {
            birthdayHeavyCount >= 6 -> 4.0
            birthdayHeavyCount == 5 -> 1.8
            else -> 0.0
        }
        val simplePatternPenalty =
            if (maxConsecutiveRun(numbers) >= 3 || numbers.zipWithNext().map { it.second - it.first }.distinct().size <= 2) 3.0 else 0.0
        val sameTailPenalty = maxOf(0, (numbers.groupBy { it % 10 }.values.maxOfOrNull(List<Int>::size) ?: 1) - 2) * 1.2
        val roundNumberPenalty = maxOf(0, numbers.count { it % 5 == 0 } - 2) * 0.8
        val spreadBonus = highNumberCount * 1.1 + decadeBucketCount(numbers) * 0.7 + acValue(numbers) * 0.35

        return spreadBonus - birthdayPenalty - birthdayHeavyPenalty - simplePatternPenalty - sameTailPenalty - roundNumberPenalty
    }

    private fun acValue(numbers: List<Int>): Int {
        val diffs = mutableSetOf<Int>()
        for (i in numbers.indices) {
            for (j in i + 1 until numbers.size) {
                diffs += abs(numbers[i] - numbers[j])
            }
        }
        return diffs.size - (numbers.size - 1)
    }

    private fun maxConsecutiveRun(numbers: List<Int>): Int {
        if (numbers.isEmpty()) return 0
        var longest = 1
        var current = 1

        for (index in 1 until numbers.size) {
            if (numbers[index] == numbers[index - 1] + 1) {
                current++
                longest = max(longest, current)
            } else {
                current = 1
            }
        }
        return longest
    }

    private fun adjacentGaps(numbers: List<Int>): List<Int> =
        numbers.sorted().zipWithNext { first, second -> second - first }

    private fun consecutivePairCount(numbers: List<Int>): Int =
        adjacentGaps(numbers).count { gap -> gap == 1 }

    private fun lowMiddleHighBalanceScore(numbers: List<Int>): Double {
        val lowCount = numbers.count { it <= 15 }
        val middleCount = numbers.count { it in 16..30 }
        val highCount = numbers.count { it >= 31 }
        val counts = listOf(lowCount, middleCount, highCount)
        return 3.0 - ((counts.maxOrNull() ?: 0) - (counts.minOrNull() ?: 0)) * 0.8
    }

    private fun numberVariance(numbers: List<Int>): Double {
        val average = numbers.average()
        return numbers.sumOf { number ->
            val diff = number - average
            diff * diff
        } / numbers.size
    }

    private fun drawPairs(numbers: List<Int>): List<Pair<Int, Int>> {
        val sorted = numbers.sorted()
        val pairs = mutableListOf<Pair<Int, Int>>()
        for (firstIndex in sorted.indices) {
            for (secondIndex in firstIndex + 1 until sorted.size) {
                pairs += sorted[firstIndex] to sorted[secondIndex]
            }
        }
        return pairs
    }

    private fun decadeBucketCount(numbers: List<Int>): Int =
        numbers.map { (it - 1) / 10 }.distinct().size

    private fun decadeBucketCounts(numbers: List<Int>): Map<Int, Int> =
        numbers.groupingBy { (it - 1) / 10 }.eachCount()

    private data class TrendProfile(
        val recentSumAverage: Double,
        val recentOddAverage: Double,
        val recentLowAverage: Double,
        val recentBucketAverage: Double,
        val numberRates: Map<Int, Double>,
        val numberEvidence: Map<Int, Double>,
        val pairEvidence: Map<Pair<Int, Int>, Double>,
        val currentGaps: Map<Int, Int>,
        val gapEvidence: Map<Int, Double>,
        val gapValidationProfile: GapValidationProfile,
        val sumValidationProfile: SumValidationProfile,
        val transitionProfile: TransitionProfile,
        val historyAnalysis: HistoryAnalysisProfile,
        val backtestProfile: BacktestProfile,
        val scoreWeights: ScoreWeights,
    )

    private data class EvidenceWindow(
        val size: Int,
        val weight: Double,
        val priorDraws: Double,
    )

    private data class DrawShape(
        val sumBand: Int,
        val oddBand: Int,
    )

    private data class DrawPattern(
        val sumBucket: Int,
        val oddCount: Int,
        val lowCount: Int,
        val bucketCount: Int,
        val carryCount: Int,
    )

    private data class TransitionRecord(
        val previousShape: DrawShape,
        val targetPattern: DrawPattern,
    )

    private data class PatternCounts(
        val sumBuckets: Map<Int, Int> = emptyMap(),
        val oddCounts: Map<Int, Int> = emptyMap(),
        val lowCounts: Map<Int, Int> = emptyMap(),
        val bucketCounts: Map<Int, Int> = emptyMap(),
        val carryCounts: Map<Int, Int> = emptyMap(),
    )

    private data class TransitionProfile(
        val conditionalSampleCount: Int = 0,
        val totalSampleCount: Int = 0,
        val conditional: PatternCounts = PatternCounts(),
        val all: PatternCounts = PatternCounts(),
    )

    private data class HistoryAnalysisProfile(
        val drawCount: Int,
        val sumAverage: Double,
        val spreadAverage: Double,
        val varianceAverage: Double,
        val acAverage: Double,
        val oddAverage: Double,
        val lowAverage: Double,
        val highAverage: Double,
        val bucketAverage: Double,
        val sumBuckets: Map<Int, Int>,
        val spreadBuckets: Map<Int, Int>,
        val acBuckets: Map<Int, Int>,
        val positionBuckets: List<Map<Int, Int>>,
        val adjacentGapBuckets: List<Map<Int, Int>>,
        val consecutivePairBuckets: Map<Int, Int>,
    )

    private data class BacktestProfile(
        val sampleCount: Int = 0,
        val averagePercentile: Double = 50.0,
        val aboveRandomRate: Double = 0.0,
        val dataAveragePercentile: Double = 50.0,
        val patternAveragePercentile: Double = 50.0,
        val distributionAveragePercentile: Double = 50.0,
        val simulationSampleCount: Int = 0,
        val strategyAverageMatchCount: Double = 0.0,
        val controlAverageMatchCount: Double = 0.0,
        val averageMatchDifference: Double = 0.0,
        val learnedScoreWeights: ScoreWeights? = null,
    )

    private data class BacktestRoundEvidence(
        val actualNumbers: List<Int>,
        val totalPercentile: Double,
        val dataPercentile: Double,
        val patternPercentile: Double,
        val distributionPercentile: Double,
        val strategyCandidates: List<ScoredCandidate>,
        val controlTickets: List<List<Int>>,
    )

    private data class BacktestEvaluation(
        val sampleCount: Int = 0,
        val strategyAverageMatchCount: Double = 0.0,
        val controlAverageMatchCount: Double = 0.0,
    )

    private data class GapValidationProfile(
        val evidenceByThreshold: Map<Int, GapThresholdEvidence> = emptyMap(),
    ) {
        fun evidenceForGap(gap: Int): GapThresholdEvidence? =
            evidenceByThreshold.entries
                .sortedByDescending { entry -> entry.key }
                .firstOrNull { (threshold, evidence) -> gap >= threshold && evidence.applied }
                ?.value
    }

    private data class GapThresholdEvidence(
        val threshold: Int,
        val roundCount: Int,
        val opportunityCount: Int,
        val actualHitCount: Int,
        val expectedHitCount: Double,
        val observedRate: Double,
        val smoothedLift: Double,
        val zScore: Double,
        val stableDirection: Boolean,
        val applied: Boolean,
    ) {
        val appliedLift: Double
            get() = if (applied) {
                smoothedLift.coerceIn(
                    -LottoNumberGenerator.adaptiveMaximumLift,
                    LottoNumberGenerator.adaptiveMaximumLift,
                )
            } else {
                0.0
            }
    }

    private class GapEvidenceAccumulator {
        var roundCount: Int = 0
            private set
        var opportunityCount: Int = 0
            private set
        var actualHitCount: Int = 0
            private set
        var expectedHitCount: Double = 0.0
            private set
        var varianceTotal: Double = 0.0
            private set

        fun record(candidateCount: Int, hitCount: Int) {
            roundCount++
            opportunityCount += candidateCount
            actualHitCount += hitCount
            expectedHitCount += candidateCount * LottoNumberGenerator.baseAppearanceRate
            val candidateRate = candidateCount.toDouble() / LottoNumberGenerator.maxNumber
            varianceTotal +=
                LottoNumberGenerator.pickCount * candidateRate * (1.0 - candidateRate) *
                    (LottoNumberGenerator.maxNumber - LottoNumberGenerator.pickCount).toDouble() /
                    (LottoNumberGenerator.maxNumber - 1)
        }

        fun toEvidence(
            threshold: Int,
            segmentAccumulators: List<GapEvidenceAccumulator>,
        ): GapThresholdEvidence {
            val observedRate = if (opportunityCount > 0) {
                actualHitCount.toDouble() / opportunityCount
            } else {
                LottoNumberGenerator.baseAppearanceRate
            }
            val smoothedRate =
                (actualHitCount +
                    LottoNumberGenerator.adaptivePriorOpportunities * LottoNumberGenerator.baseAppearanceRate) /
                    (opportunityCount + LottoNumberGenerator.adaptivePriorOpportunities)
            val smoothedLift = smoothedRate / LottoNumberGenerator.baseAppearanceRate - 1.0
            val zScore = if (varianceTotal > 0.0) {
                (actualHitCount - expectedHitCount) / sqrt(varianceTotal)
            } else {
                0.0
            }
            val direction = zScore.compareTo(0.0)
            val stableDirection = direction != 0 && segmentAccumulators.all { segment ->
                segment.opportunityCount > 0 &&
                    (segment.actualHitCount - segment.expectedHitCount).compareTo(0.0) == direction
            }
            val applied = roundCount >= LottoNumberGenerator.adaptiveMinimumEvaluationRounds &&
                opportunityCount >= LottoNumberGenerator.adaptiveMinimumOpportunities &&
                abs(zScore) >= LottoNumberGenerator.adaptiveSignificanceZ &&
                stableDirection

            return GapThresholdEvidence(
                threshold = threshold,
                roundCount = roundCount,
                opportunityCount = opportunityCount,
                actualHitCount = actualHitCount,
                expectedHitCount = expectedHitCount,
                observedRate = observedRate,
                smoothedLift = smoothedLift,
                zScore = zScore,
                stableDirection = stableDirection,
                applied = applied,
            )
        }
    }

    private data class SumValidationProfile(
        val sampleCount: Int = 0,
        val recentMeanAbsoluteError: Double = 0.0,
        val fixedMeanAbsoluteError: Double = 0.0,
        val improvementRate: Double = 0.0,
        val stableImprovement: Boolean = false,
        val applied: Boolean = false,
    )

    private data class ScoreWeights(
        val data: Double,
        val pattern: Double,
        val distribution: Double,
    )

    private data class CandidateScore(
        val totalScore: Double,
        val dataScore: Double,
        val patternScore: Double,
        val distributionScore: Double,
        val avoidanceScore: Double,
        val previousDrawOverlapPenalty: Double,
        val validationScore: Double?,
        val featureSnapshotJson: String?,
    ) {
        fun toAnalysisScore(): LottoAnalysisScore = LottoAnalysisScore(
            totalScore = totalScore,
            dataScore = dataScore,
            patternScore = patternScore,
            distributionScore = distributionScore,
            avoidanceScore = avoidanceScore,
            validationScore = validationScore,
        )
    }

    private data class ScoredCandidate(
        val numbers: List<Int>,
        val score: CandidateScore,
    )

    private enum class CoverageStrategy(
        val selectionOverlapWeight: Double,
        val repeatedNumberPenalty: Double,
        val repeatedPairPenalty: Double,
        val newCoverageWeight: Double,
        val bucketBonusWeight: Double,
        val avoidanceScoreWeight: Double,
        val maximumPairwiseOverlap: Int?,
        val dataWeight: Double,
        val patternWeight: Double,
        val distributionWeight: Double,
    ) {
        BALANCED(
            selectionOverlapWeight = 1.0,
            repeatedNumberPenalty = 0.7,
            repeatedPairPenalty = 1.3,
            newCoverageWeight = 1.0,
            bucketBonusWeight = 0.45,
            avoidanceScoreWeight = 0.03,
            maximumPairwiseOverlap = 2,
            dataWeight = 0.45,
            patternWeight = 0.35,
            distributionWeight = 0.20,
        ),
        DIVERSIFIED(
            selectionOverlapWeight = 1.45,
            repeatedNumberPenalty = 1.15,
            repeatedPairPenalty = 2.25,
            newCoverageWeight = 1.55,
            bucketBonusWeight = 0.7,
            avoidanceScoreWeight = 0.05,
            maximumPairwiseOverlap = 2,
            dataWeight = 0.40,
            patternWeight = 0.20,
            distributionWeight = 0.40,
        ),
    }
}
