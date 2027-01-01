package com.habittracker.data.repository

import android.content.Context
import android.util.Log
import androidx.room.withTransaction
import com.habittracker.data.TaskColorPalette
import com.habittracker.data.card.CardHistorySeedData
import com.habittracker.data.local.HabitDao
import com.habittracker.data.local.HabitTrackerDatabase
import com.habittracker.data.local.HabitTrackerDatabaseProtector
import com.habittracker.data.local.ValueType
import com.habittracker.data.local.entity.DailyDiaryEntity
import com.habittracker.data.local.entity.DailyRecordEntity
import com.habittracker.data.local.entity.DailyRecordItemEntity
import com.habittracker.data.local.entity.CardHistoryEntity
import com.habittracker.data.local.entity.LottoDrawEntity
import com.habittracker.data.local.entity.LottoGenerationConfigEntity
import com.habittracker.data.local.entity.LottoPurchaseEntity
import com.habittracker.data.local.entity.LottoTicketEntity
import com.habittracker.data.local.entity.LottoWinningEntity
import com.habittracker.data.local.entity.LottoWinningStatEntity
import com.habittracker.data.local.entity.LottoWinningStatRoundEntity
import com.habittracker.data.local.entity.KisApiConfigEntity
import com.habittracker.data.local.entity.MemoNoteEntity
import com.habittracker.data.local.entity.PlantEntity
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import kotlinx.coroutines.flow.first
import com.habittracker.data.local.entity.PensionLotteryGeneratedNumberEntity
import com.habittracker.data.local.entity.StockAutomationEventEntity
import com.habittracker.data.local.entity.StockAssetSnapshotEntity
import com.habittracker.data.local.entity.StockExitRuleEntity
import com.habittracker.data.local.entity.StockOrderEntity
import com.habittracker.data.local.entity.StockSafetyConfigEntity
import com.habittracker.data.local.entity.StockSellAllocationEntity
import com.habittracker.data.local.entity.StockTargetAllocationEntity
import com.habittracker.data.local.entity.TaskItemMasterEntity
import com.habittracker.data.local.entity.VocabularyWordEntity
import com.habittracker.data.local.model.DiarySearchRow
import com.habittracker.data.local.model.DiarySummaryRow
import com.habittracker.data.local.model.DailyTaskStatRow
import com.habittracker.data.local.model.LottoPeriodStatRow
import com.habittracker.data.local.model.MonthlyStatRow
import com.habittracker.data.local.model.RecordDetailRow
import com.habittracker.data.local.model.RecordSummaryRow
import com.habittracker.data.lotto.LottoSeedData
import com.habittracker.data.lotto.LotteryCandidateRoundStore
import com.habittracker.data.lotto.LottoQrImportResult
import com.habittracker.data.lotto.LottoGeneratedTicket
import com.habittracker.data.lotto.LottoBatchCoverage
import com.habittracker.data.lotto.LottoBalancedI09
import com.habittracker.data.lotto.LottoGenerationMode
import com.habittracker.data.lotto.LottoPortfolioPage
import com.habittracker.data.lotto.LottoRoundPortfolio
import com.habittracker.data.lotto.LottoSelectionRangeStudy
import com.habittracker.data.lotto.LottoHedgePool
import com.habittracker.data.lotto.LottoLaboratoryPool
import com.habittracker.data.lotto.LottoLaboratoryR5
import com.habittracker.data.lotto.LottoLaboratory2162
import com.habittracker.data.lotto.PensionFirstFourIssuance
import com.habittracker.data.lotto.PensionFirstFourPlan
import com.habittracker.data.lotto.PensionLaboratory
import com.habittracker.ui.lotto.PENSION_CASE3019875_SOURCE
import com.habittracker.ui.lotto.PENSION_CASE3019875_REPLACEMENT
import com.habittracker.ui.lotto.usesCase3019875
import com.habittracker.ui.lotto.PENSION_FOUR_DIGITS_PIPELINE
import com.habittracker.ui.lotto.PENSION_CASE18487575_PIPELINE
import com.habittracker.ui.lotto.pairMethod
import com.habittracker.ui.lotto.PENSION_CASE6170005370782_PIPELINE
import com.habittracker.data.lotto.LottoGenerationSnapshot
import com.habittracker.data.lotto.LottoControlComparison
import com.habittracker.data.lotto.LottoNumberGenerator
import com.habittracker.data.lotto.LottoPerformanceAnalyzer
import com.habittracker.data.lotto.LottoPerformanceSample
import com.habittracker.data.lotto.LottoPurchasedTicketResult
import com.habittracker.data.lotto.LottoQrPurchase
import com.habittracker.data.lotto.LottoScorePerformance
import com.habittracker.data.lotto.DhlotteryDrawClient
import com.habittracker.data.lotto.LotteryDrawSyncScheduler
import com.habittracker.data.lotto.LotteryDrawSyncStore
import com.habittracker.data.lotto.LotteryOfficialSyncResult
import com.habittracker.data.lotto.LotteryProduct
import com.habittracker.data.lotto.LotterySyncStatus
import com.habittracker.data.lotto.OfficialLottoDraw
import com.habittracker.data.lotto.OfficialPensionLotteryDraw
import com.habittracker.data.lotto.PensionLotteryPurchasedNumberResult
import com.habittracker.data.lotto.calculatePensionLotteryPrizeHits
import com.habittracker.data.lotto.PensionLotteryPrizeRank
import com.habittracker.data.lotto.pensionLotteryMatchingSuffixLength
import com.habittracker.data.lotto.lotteryEvaluationDeadline
import com.habittracker.data.lotto.lotteryEvaluationNow
import com.habittracker.data.lotto.pensionGenerationInputHash
import com.habittracker.ui.lotto.PensionLotteryGeneratedNumber
import com.habittracker.ui.lotto.PensionLotteryGenerationSnapshot
import com.habittracker.ui.lotto.PensionLotteryGenerationType
import com.habittracker.data.security.AndroidKeystoreStringCipher
import com.habittracker.data.stock.KisApiConfig
import com.habittracker.data.stock.KisBalanceStock
import com.habittracker.data.stock.KisCashOrderDraft
import com.habittracker.data.stock.KisCurrentPrice
import com.habittracker.data.stock.KisDomesticStockClient
import com.habittracker.data.stock.KisEnvironment
import com.habittracker.data.stock.KisMarketCapStock
import com.habittracker.data.stock.KisOrderExecution
import com.habittracker.data.stock.KisOrderSide
import com.habittracker.data.stock.KisQuoteUnitPolicy
import com.habittracker.data.stock.KisStockMarket
import com.habittracker.data.stock.StockAutomationCycleResult
import com.habittracker.data.stock.StockAutomationNotice
import com.habittracker.data.stock.StockBroker
import com.habittracker.data.stock.StockBulkSellFailure
import com.habittracker.data.stock.StockBulkSellResult
import com.habittracker.data.stock.StockBuyLotRow
import com.habittracker.data.stock.StockExitRuleType
import com.habittracker.data.stock.StockJournalAnalysis
import com.habittracker.data.stock.StockOrderSource
import com.habittracker.data.stock.StockOrderAvailability
import com.habittracker.data.stock.StockOrderReconciliationResult
import com.habittracker.data.stock.StockOrderStatus
import com.habittracker.data.stock.StockPriceInstruction
import com.habittracker.data.stock.StockReviewDraft
import com.habittracker.data.stock.StockReviewBasis
import com.habittracker.data.stock.ReviewQuote
import com.habittracker.data.stock.ReviewQuoteKey
import com.habittracker.data.stock.publicReviewQuote
import com.habittracker.data.stock.inReviewSession
import com.habittracker.data.stock.StockRebalanceLine
import com.habittracker.data.stock.StockRealtimeMonitoringSnapshot
import com.habittracker.data.stock.StockRealtimePosition
import com.habittracker.data.stock.StockRealtimeTickResult
import com.habittracker.data.stock.StockRuleAction
import com.habittracker.data.stock.StockRuleAccount
import com.habittracker.data.stock.STOCK_CRASH_GUARD_BLOCK_PREFIX
import com.habittracker.data.stock.isCrashGuardOrderBlock
import com.habittracker.data.stock.isFixedPriceRule
import com.habittracker.data.stock.isPriceBuy
import com.habittracker.data.stock.priceCondition
import com.habittracker.data.stock.reviewNow
import com.habittracker.data.stock.stockAccountKey
import com.habittracker.data.stock.stockNameKey
import com.habittracker.data.stock.toReviewRule
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.NonCancellable
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.security.MessageDigest
import java.net.SocketTimeoutException
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.DayOfWeek
import java.time.LocalTime
import java.time.ZoneId
import java.time.ZonedDateTime
import java.time.temporal.ChronoUnit
import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.roundToLong
import kotlin.math.sqrt

internal const val PENSION_SET_PRICE = 5_000

/**
 * ViewModel과 로컬 DB·외부 주식 API 사이의 데이터 경계를 담당한다.
 * 화면은 DAO나 네트워크 구현을 직접 호출하지 않고 이 Repository가 제공하는 유스케이스를 사용한다.
 */
class HabitRepository(
    context: Context,
    private val database: HabitTrackerDatabase,
    private val databaseProtector: HabitTrackerDatabaseProtector,
    private val habitDao: HabitDao,
) {
    val lottoExperiments = com.habittracker.data.lotto.LottoExperimentStore(context)
    val householdPrices = com.habittracker.data.HouseholdPrices(context, database, databaseProtector)
    internal val pensionExperiments = com.habittracker.data.lotto.PensionExperimentStore(context)
    private val lotteryContext = context.applicationContext
    internal val pensionLaboratory = PensionLaboratory(lotteryContext, database, ::requestLotteryRecordBackup)
    internal val adaptiveSettings = com.habittracker.data.lotto.LotteryAdaptiveSettings(lotteryContext)
    internal val patternEvolution = com.habittracker.data.lotto.LotteryPatternEvolution(lotteryContext)
    private val candidateArchive = com.habittracker.data.lotto.LotteryCandidateArchive(lotteryContext)
    private val candidateRoundStores = LotteryProduct.entries.associateWith { product ->
        LotteryCandidateRoundStore(product, database, candidateArchive, ::requestLotteryRecordBackup)
    }
    internal val autoImprovement = com.habittracker.data.lotto.LotteryAutoImprovement(lotteryContext, this)

    internal suspend fun getCandidateHistoryPage(product: LotteryProduct, beforeRound: Int?) =
        candidateRoundStores.getValue(product).page(beforeRound)

    internal suspend fun migrateCandidateHistory() {
        for (store in candidateRoundStores.values) store.migrateLatestPools()
    }

    internal suspend fun getLotteryResearchInput(product: LotteryProduct) = when (product) {
        LotteryProduct.LOTTO_645 -> com.habittracker.data.lotto.LotteryResearchInput(product, lotto = habitDao.getAllLottoDrawsDesc())
        LotteryProduct.PENSION_720 -> com.habittracker.data.lotto.LotteryResearchInput(product, pension = habitDao.getAllPensionLotteryDraws())
    }

    private fun enqueueLotteryImprovement(product: LotteryProduct) {
        try { com.habittracker.data.lotto.LotteryAutoImprovementWorker.enqueueUserEvaluation(lotteryContext, product) }
        catch (error: Exception) { Log.e("LotteryCandidates", "product=$product phase=user-evaluation-schedule failed", error) }
        try { com.habittracker.data.lotto.LotteryAutoImprovementWorker.enqueueIfEnabled(lotteryContext, product) }
        catch (error: Exception) { Log.e("LotteryAutoImprovement", "product=$product phase=schedule failed", error) }
    }

    internal suspend fun recordUserCandidates(product: LotteryProduct, throughRound: Int, inputHash: String,
        configJson: String, source: String, seed: Long, startedAt: LocalDateTime,
        stages: List<Map<String, Any?>>, lottoHistorySize: Int? = null, portfolio: Map<String, Any?>? = null): String {
        val current = getLotteryResearchInput(product)
        val through = current.through(throughRound)
        val input = if (product == LotteryProduct.LOTTO_645 && lottoHistorySize != null)
            through.copy(lotto = through.lotto.sortedByDescending { it.roundNo }.take(lottoHistorySize)) else through
        val actualHash = if (product == LotteryProduct.LOTTO_645) {
            val raw = input.lotto.sortedByDescending { it.roundNo }.joinToString("|") {
                "${it.roundNo}:${it.numbers().joinToString(",")}:${it.bonusNumber}"
            }
            java.security.MessageDigest.getInstance("SHA-256").digest(raw.toByteArray(Charsets.UTF_8))
                .joinToString("") { "%02x".format(it) }
        } else com.habittracker.data.lotto.pensionGenerationInputHash(input.pension)
        require(input.rounds().maxOrNull() == throughRound && actualHash == inputHash) {
            "${throughRound + 1}회차 후보 생성 중 분석 입력이 변경되었습니다. 다시 생성해 주세요."
        }
        val id = candidateArchive.recordUserGeneration(input, inputHash, configJson, source, seed, startedAt, stages,
            resultAlreadyKnown = current.rounds().any { it > throughRound }, portfolio = portfolio)
        requestLotteryRecordBackup()
        if (current.rounds().any { it > throughRound }) {
            try { com.habittracker.data.lotto.LotteryAutoImprovementWorker.enqueueUserEvaluation(lotteryContext, product) }
            catch (error: Exception) { Log.e("LotteryCandidates", "product=$product run=$id phase=user-evaluation-schedule failed; evaluate on refresh", error) }
        }
        return id
    }

    internal suspend fun regeneratePensionNumber(
        snapshot: PensionLotteryGenerationSnapshot, target: PensionLotteryGeneratedNumber, excluded: Set<String>,
        pick: (Long, Set<String>, List<String>) -> String,
    ): PensionFirstFourIssuance = candidateArchive.regeneratePensionNumber(snapshot, target, excluded, inputIsCurrent = {
        val draws = habitDao.getAllPensionLotteryDraws()
        draws.firstOrNull()?.roundNo == snapshot.analysisThroughRound && pensionGenerationInputHash(draws) == snapshot.inputDataHash
    }, pick = pick, record = { seed, started, stage ->
        recordUserCandidates(LotteryProduct.PENSION_720, snapshot.analysisThroughRound, snapshot.inputDataHash,
            snapshot.configJson, snapshot.pairMethod?.replacementSource ?: PENSION_CASE3019875_REPLACEMENT,
            seed, started, listOf(stage))
    }).also { requestLotteryRecordBackup() }

    internal suspend fun generateFirstPensionSets(snapshot: PensionLotteryGenerationSnapshot, excluded: Set<String>,
        alreadyStarted: Boolean, occupiedSlots: Set<Int>, createStage: (PensionLotteryGenerationSnapshot, PensionLotteryGenerationType, Long, String?) -> Map<String, Any?>,
        plan: (List<String>, List<String>, Long) -> PensionFirstFourPlan,
    ): List<PensionFirstFourIssuance> = candidateArchive.nextPensionFirstFour(snapshot, excluded, alreadyStarted, occupiedSlots, inputIsCurrent = {
        val draws = habitDao.getAllPensionLotteryDraws()
        draws.firstOrNull()?.roundNo == snapshot.analysisThroughRound && pensionGenerationInputHash(draws) == snapshot.inputDataHash
    }, create = { frozen, type, seed, first ->
        val started = lotteryEvaluationNow()
        val stage = withContext(Dispatchers.Default) { createStage(frozen, type, seed, first) }
        val method = frozen.pairMethod
        val source = when {
            method != null -> method.sources[(seed % 32L).toInt() / 2]
            frozen.usesCase3019875 -> PENSION_CASE3019875_SOURCE
            else -> type.label
        }
        recordUserCandidates(LotteryProduct.PENSION_720, frozen.analysisThroughRound, frozen.inputDataHash,
            frozen.configJson, source, seed, started, listOf(stage))
    }, plan = plan).also { requestLotteryRecordBackup() }

    internal suspend fun nextLottoPortfolioPage(source: String): LottoPortfolioPage =
        requireNotNull(accessLottoPortfolio(source, prepareRound = null))

    internal suspend fun prepareLottoPortfolioPlan(source: String, targetRoundNo: Int) {
        accessLottoPortfolio(source, prepareRound = targetRoundNo)
    }

    private suspend fun accessLottoPortfolio(source: String, prepareRound: Int?): LottoPortfolioPage? = withContext(Dispatchers.IO) {
        require(source in activeLottoSources) { "지원하지 않는 번호 생성 방식입니다." }
        val balanced = source == "균형형"
        val laboratory = LottoLaboratoryPool.Variant.forSource(source)
        val initial = getLottoGenerationSnapshot(balanced, LottoGenerationMode.PRECISE)
        if (prepareRound != null) require(initial.targetRoundNo == prepareRound &&
            lotteryEvaluationNow().isBefore(lotteryEvaluationDeadline(LotteryProduct.LOTTO_645, prepareRound))) {
            "${prepareRound}회 추첨 전 후보를 준비할 수 없습니다. 현재 대상은 ${initial.targetRoundNo}회입니다."
        }
        val i09 = balanced && initial.targetRoundNo >= LottoBalancedI09.FIRST_ROUND
        val snapshot = initial.copy(middleGapNumbers = if (i09) null else initial.middleGapNumbers,
            configJson = JSONObject(initial.configJson)
            .put("fiveGameSelection", LottoBatchCoverage.PORTFOLIO_POLICY)
            .put("selectionPoolSize", if (balanced) 260 else 12_000)
            .put("portfolioSize", LottoBatchCoverage.PORTFOLIO_SIZE)
            .apply {
                if (!i09) {
                    put("shortlistStudy", LottoRoundPortfolio.SHORTLIST_POLICY)
                    put("selectionRangeStudy", LottoSelectionRangeStudy.POLICY)
                }
                if (i09) {
                    remove("gapBatchPolicy")
                    remove("middleGapScoring")
                    remove("middleGapNumbers")
                    put("candidateSampling", LottoBalancedI09.settings())
                    getJSONObject("baseFilter").put("statisticalPatterns", "G6_PACKET_SCORE")
                } else if (laboratory?.is2162 == true) {
                    put("candidateSampling", JSONObject().put("method", laboratory.policy)
                        .put("case", LottoLaboratory2162.CASE)
                        .put("historyWindow", LottoLaboratory2162.HISTORY_SIZE)
                        .put("fitWindow", LottoLaboratory2162.WINDOW)
                        .put("compressionCase", LottoLaboratory2162.COMPRESSION)
                        .put("finalSize", LottoLaboratoryPool.FINAL_SIZE))
                    getJSONObject("baseFilter").put("statisticalPatterns", "LABORATORY_2162_REVERSE_6_PLUS_4")
                } else if (laboratory?.r5Compression != null) {
                    put("candidateSampling", JSONObject().put("method", laboratory.policy)
                        .put("case", "R5").put("templateSha256", LottoLaboratoryR5.TEMPLATE_SHA256)
                        .put("historyWindow", LottoLaboratoryR5.HISTORY_SIZE)
                        .put("compressionCase", laboratory.r5Compression)
                        .put("finalSize", LottoLaboratoryPool.FINAL_SIZE))
                    getJSONObject("baseFilter").put("statisticalPatterns", if (laboratory.isQ01241)
                        "LABORATORY_R5_M02682_Q01241" else "LABORATORY_R5_F52_6A")
                } else if (laboratory != null) {
                    put("candidateSampling", JSONObject().put("method", laboratory.policy)
                        .put("case", LottoLaboratoryPool.RAW_CASE).put("historyWindow", 312)
                        .put("primaryParent", laboratory.parent).put("retainedSize", laboratory.retained)
                        .put("compressionCase", LottoLaboratoryPool.COMPRESSION_CASE)
                        .put("initialRange", LottoLaboratoryPool.INITIAL_RANGE)
                        .put("initialSize", LottoLaboratoryPool.INITIAL_SIZE)
                        .put("middleSize", LottoLaboratoryPool.MIDDLE_SIZE)
                        .put("finalSize", LottoLaboratoryPool.FINAL_SIZE).apply {
                            if (laboratory == LottoLaboratoryPool.Variant.C5) {
                                put("donorMethod", "min-quad-repetition")
                                put("donorTrials", LottoLaboratoryPool.DONOR_TRIALS)
                                put("initialMethod", "C5")
                                put("upperSlots", LottoLaboratoryPool.C5_TOP_SLOTS)
                                put("trialsPerStratum", LottoLaboratoryPool.C5_TRIALS)
                            }
                        })
                    getJSONObject("baseFilter").put("statisticalPatterns", if (laboratory == LottoLaboratoryPool.Variant.C5)
                        "LABORATORY_OVERLAP50_C5" else "LABORATORY_CASE_${LottoLaboratoryPool.RAW_CASE}")
                } else {
                    put("frequencyPoolStudy", LottoHedgePool.POLICY)
                    put("candidateSampling", JSONObject().put("method", LottoHedgePool.POLICY)
                        .put("historyWindow", 156).put("focusSize", 15).put("parentFocusCounts", org.json.JSONArray(listOf(2, 5)))
                        .put("retainedSize", 4_800).put("donorSize", 7_200))
                    getJSONObject("baseFilter").put("statisticalPatterns", "FOCUS_STRATA_AT_SAMPLING")
                }
            }
            .put("displayPolicy", "five-per-set").toString())
        candidateArchive.accessLottoPortfolio(snapshot, source, generatedLottoSources - source,
            issuePage = prepareRound == null, inputIsCurrent = {
            val current = getLottoGenerationSnapshot(balanced, LottoGenerationMode.PRECISE)
            current.targetRoundNo == snapshot.targetRoundNo && current.inputDataHash == snapshot.inputDataHash
        }, savedMasks = {
            habitDao.getLottoTicketsByRoundIncludingHidden(snapshot.targetRoundNo)
                .filter { normalizeWinningSource(it.sourceLabel) in generatedLottoSources }
                .map { LottoBatchCoverage.mask(it.numbers()) }.toSet()
        }) { reserved, companions ->
            val started = lotteryEvaluationNow()
            val seed = kotlin.random.Random.nextLong()
            val stages = mutableListOf<Map<String, Any?>>()
            val tickets = withContext(Dispatchers.Default) {
                LottoNumberGenerator.generateRoundPortfolio(snapshot, balanced, seed, reserved, companions) { stages += it }
            }
            recordUserCandidates(LotteryProduct.LOTTO_645, snapshot.historyThroughRound, snapshot.inputDataHash, snapshot.configJson,
                source, seed, started, stages, snapshot.history.size, LottoRoundPortfolio.freeze(snapshot, source, tickets))
        }
    }

    internal suspend fun getPensionExperimentInput() = com.habittracker.data.lotto.PensionExperimentInput(
        habitDao.getAllPensionLotteryDraws(),
        habitDao.observePensionLotteryGeneratedNumbers().first(),
    )

    suspend fun getLottoExperimentDraws(): List<com.habittracker.data.lotto.LottoPriorDesignDraw> =
        habitDao.getAllLottoDrawsDesc().map { com.habittracker.data.lotto.LottoPriorDesignDraw(it.roundNo, it.numbers(), it.bonusNumber) }
    private companion object {
        const val lottoRoundNotePrefix = "ROUND:"
        const val lottoSetNoteSeparator = "|SET:"
        const val randomControlSource = "무작위 대조군"
        const val randomControlSetId = "CONTROL"
        const val lottoDrawSourceSeed = "SEED"
        const val lottoDrawSourceManual = "MANUAL"
        const val lottoDrawSourceOfficial = "OFFICIAL"
        const val lottoQrSource = "QR 등록"
        const val lottoQrStatsSource = "QR 코드"
        const val taskColorPrefsName = "task-color-prefs"
        const val cardPrefsName = "card-prefs"
        const val lottoPrefsName = "lotto-prefs"
        const val kisMarketCapPrefsName = "kis-market-cap-prefs"
        const val kisMarketCalendarPrefsName = "kis-market-calendar-prefs"
        const val stockExecutionPrefsName = "stock-execution-prefs"
        const val kisMarketCapCacheDateKey = "cache-date"
        const val kisMarketCapCacheItemsKey = "cache-items"
        const val kisMarketOpenDateKey = "market-open-date"
        const val kisMarketOpenValueKey = "market-open-value"
        const val lastStockExecutionSyncDateKey = "last-sync-date"
        const val cardPaymentDayKey = "card-payment-day"
        const val lottoStatVersionKey = "lotto-winning-stat-version"
        const val currentLottoStatVersion = 7
        const val stockSafetyConfigId = 1
        const val stockLimitOrderCode = "00"
        const val stockMarketOrderCode = "01"
        const val kisBalanceCacheTtlNanos = 2_000_000_000L
        val pensionLotteryFirstDrawDate: LocalDate = LocalDate.of(2020, 5, 7)
        val activeLottoSources = setOf("균형형", LottoLaboratoryPool.SOURCE_LABEL,
            LottoLaboratoryPool.SECOND_SOURCE_LABEL, LottoLaboratoryPool.THIRD_SOURCE_LABEL)
        val generatedLottoSources = activeLottoSources + "분산형"
    }

    private data class KisBalanceCacheEntry(
        val market: KisStockMarket,
        val stocks: List<KisBalanceStock>,
        val fetchedAtNanos: Long,
    )

    val managedTaskValueTypes: List<ValueType> = listOf(ValueType.NUMBER, ValueType.EXERCISE)

    private val taskColorPrefs = context.getSharedPreferences(taskColorPrefsName, Context.MODE_PRIVATE)
    private val cardPrefs = context.getSharedPreferences(cardPrefsName, Context.MODE_PRIVATE)
    private val lottoPrefs = context.getSharedPreferences(lottoPrefsName, Context.MODE_PRIVATE)
    private val kisMarketCapPrefs = context.getSharedPreferences(kisMarketCapPrefsName, Context.MODE_PRIVATE)
    private val kisMarketCalendarPrefs = context.getSharedPreferences(kisMarketCalendarPrefsName, Context.MODE_PRIVATE)
    private val stockExecutionPrefs = context.getSharedPreferences(stockExecutionPrefsName, Context.MODE_PRIVATE)
    private val kisMarketCapCacheMutex = Mutex()
    private val kisBalanceCacheMutex = Mutex()
    private val kisAccessTokenMutex = Mutex()
    private val stockOrderMutex = Mutex()
    private val stockAutomationMutex = Mutex()
    private val lotterySyncMutex = Mutex()
    private var kisBalanceCache: KisBalanceCacheEntry? = null
    private val kisConfigCipher = AndroidKeystoreStringCipher()
    private val kisDomesticStockClient = KisDomesticStockClient()
    internal val namuhTrading = com.habittracker.data.stock.NamuhTrading(database, { databaseProtector.requestBackup(database) },
        validateLimit = { code, limit, quote ->
            requireValidLimitOrderPrice(code, limit, quote.price, stockQuoteUnit(quote.price), quote.tickPolicy)
        },
    ) {
        refreshCrashGuard(getStockSafetyConfig())
    }
    internal val stockReviewAlerts = com.habittracker.data.stock.StockReviewAlerts(
        database, { databaseProtector.requestBackup(database) },
    ) { key -> stockMonitoringQuote(key) }

    private suspend fun stockMonitoringQuote(
        key: ReviewQuoteKey,
        accept: (ReviewQuote) -> Boolean = { true },
    ): ReviewQuote {
        var kisFailure: Exception? = null
        if (habitDao.hasKisApiConfig(KisEnvironment.REAL.apiValue)) {
            try {
                val (config, token) = getKisConfigAndAccessToken()
                val quote = withKisAccessTokenRetry(config, token) { current, auth ->
                    kisDomesticStockClient.getReviewQuote(current, auth, key)
                }
                val now = reviewNow()
                check(accept(quote) && (!now.inReviewSession() || quote.isFresh(now))) {
                    "한국투자증권 시세 시각 또는 등락률을 확인하지 못했습니다."
                }
                return quote
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                kisFailure = error
                Log.w("StockAutomation", "한국투자 시세 실패, 네이버 조회 code=${key.code} cause=${error.javaClass.simpleName}")
            }
        }
        return try {
            publicReviewQuote(key).also {
                check(accept(it)) { "네이버 증권 지수 시각 또는 등락률을 확인하지 못했습니다." }
            }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            kisFailure?.let { error.addSuppressed(it) }
            throw error
        }
    }

    private val dailyRecords = DailyRecordStore(database, habitDao)
    private val lotteryDrawClient = DhlotteryDrawClient()
    private val lotteryDrawSyncStore = LotteryDrawSyncStore(context)
    private val regularMarketOpenTime = LocalTime.of(9, 0)
    private val regularMarketCloseTime = LocalTime.of(15, 30)
    private val nxtAfterMarketOpenTime = LocalTime.of(15, 40)
    private val nxtAfterMarketCloseTime = LocalTime.of(20, 0)

    /**
     * 저장 작업과 암호화 백업 요청을 하나의 공통 흐름으로 묶는다.
     * 제네릭 [T] 덕분에 insert ID처럼 저장 결과가 있는 작업도 같은 함수를 재사용할 수 있다.
     */
    private suspend fun <T> persistChange(block: suspend () -> T): T = withContext(NonCancellable + Dispatchers.IO) {
        val result = block()
        databaseProtector.requestBackup(database)
        result
    }

    internal fun requestLotteryRecordBackup() = databaseProtector.requestBackup(database)

    fun observeLottoDraws(roundNo: Int?, limit: Int): Flow<List<LottoDrawEntity>> =
        habitDao.observeLottoDraws(roundNo, limit)

    fun observePensionLotteryDraws(limit: Int): Flow<List<PensionLotteryDrawEntity>> =
        habitDao.observePensionLotteryDraws(limit)

    fun observeAllPensionLotteryDraws(): Flow<List<PensionLotteryDrawEntity>> =
        habitDao.observeAllPensionLotteryDraws()

    fun observeLotterySyncStatus(product: LotteryProduct): Flow<LotterySyncStatus> =
        lotteryDrawSyncStore.observe(product)

    fun markLotterySyncRunning(product: LotteryProduct) {
        lotteryDrawSyncStore.markRunning(product)
    }

    fun markLotterySyncRetrying(product: LotteryProduct, message: String, nextDelayMinutes: Int) {
        lotteryDrawSyncStore.markRetrying(product, message, nextDelayMinutes)
    }

    fun markLotterySyncSuccess(result: LotteryOfficialSyncResult) {
        lotteryDrawSyncStore.markSuccess(result.product, result)
    }

    fun markLotterySyncFailure(product: LotteryProduct, expectedDrawDate: LocalDate, message: String) {
        lotteryDrawSyncStore.markFailure(product, expectedDrawDate, message)
    }

    suspend fun syncOfficialLotteryDraws(
        product: LotteryProduct,
        expectedDrawDate: LocalDate = LotteryDrawSyncScheduler.expectedDrawDate(product),
    ): LotteryOfficialSyncResult = lotterySyncMutex.withLock {
        val result = when (product) {
            LotteryProduct.LOTTO_645 -> syncOfficialLottoDraws(expectedDrawDate)
            LotteryProduct.PENSION_720 -> syncOfficialPensionLotteryDraws(expectedDrawDate)
        }
        try {
            candidateRoundStores.getValue(product).prepareForNotification(result.latestOfficialRound)
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            Log.e("LotteryCandidates", "product=$product round=${result.latestOfficialRound} phase=before-result-notification", error)
            throw IllegalStateException("${result.latestOfficialRound}회 당첨번호를 받았지만 후보 당첨표를 준비하지 못했습니다.", error)
        }
        enqueueLotteryImprovement(product)
        result
    }

    suspend fun savePensionLotteryDraw(roundNo: Int, groupNo: Int, winningNumber: String) {
        val newDraw = PensionLotteryDrawEntity(
            roundNo = roundNo,
            groupNo = groupNo,
            winningNumber = winningNumber,
        )
        persistChange {
            database.withTransaction {
                val existing = habitDao.getPensionLotteryDraw(roundNo)
                require(
                    existing == null ||
                        existing.groupNo == newDraw.groupNo && existing.winningNumber == newDraw.winningNumber,
                ) {
                    "${roundNo}회 연금복권 번호가 이미 저장되어 있어 덮어쓸 수 없습니다."
                }
                if (existing == null) habitDao.upsertPensionLotteryDraw(newDraw)
                val drawToSave = existing ?: newDraw
                evaluatePensionLotteryNumbers(drawToSave)
                registerPurchasedPensionWinning(drawToSave)
            }
        }
        pensionLaboratory.prepare()
        enqueueLotteryImprovement(LotteryProduct.PENSION_720)
    }

    private suspend fun syncOfficialLottoDraws(expectedDrawDate: LocalDate): LotteryOfficialSyncResult {
        // 새 설치에서도 오래된 공식 API 구간을 순회하지 않도록 번들 이력을 먼저 채운다.
        syncBundledLottoDraws()
        val localLatestRound = habitDao.getLatestLottoRoundNo()
        var cursorRound = (localLatestRound ?: 1).coerceAtLeast(1)
        val officialDraws = linkedMapOf<Int, OfficialLottoDraw>()

        var remainingBatchCount = 12
        while (remainingBatchCount-- > 0) {
            val batch = lotteryDrawClient.getLottoDrawsAround(cursorRound)
            batch.draws.forEach { draw -> officialDraws[draw.roundNo] = draw }
            val batchLatest = batch.draws.maxBy(OfficialLottoDraw::roundNo)
            if (!batchLatest.drawDate.isBefore(expectedDrawDate)) break
            val nextCursor = batchLatest.roundNo + 1
            if (nextCursor <= cursorRound) break
            cursorRound = nextCursor
        }

        val latestOfficial = officialDraws.values.maxByOrNull(OfficialLottoDraw::roundNo)
            ?: throw IllegalStateException("공식 로또 당첨번호가 비어 있습니다.")
        require(!latestOfficial.drawDate.isBefore(expectedDrawDate)) {
            "$expectedDrawDate 로또 6/45 당첨번호가 아직 공식 사이트에 게시되지 않았습니다."
        }

        var savedCount = 0
        val prizePendingRounds = mutableListOf<Int>()
        persistChange {
            database.withTransaction {
                officialDraws.values.sortedBy(OfficialLottoDraw::roundNo).forEach { official ->
                    val existing = habitDao.getLottoDrawByRoundNo(official.roundNo)
                    if (existing != null) {
                        require(
                            existing.numbers() == official.numbers &&
                                (existing.bonusNumber == null || existing.bonusNumber == official.bonusNumber),
                        ) {
                            "${official.roundNo}회 로또 수동 입력값과 공식 당첨번호가 다릅니다. 자동으로 덮어쓰지 않았습니다."
                        }
                    }
                    val officialEntity = LottoDrawEntity.from(
                        roundNo = official.roundNo,
                        numbers = official.numbers,
                        bonusNumber = official.bonusNumber,
                        prizeAmounts = official.prizeAmounts,
                        dataSource = lottoDrawSourceOfficial,
                        sourceReference = official.sourceReference,
                        sourceContentHash = official.sourceContentHash,
                    )
                    val drawToSave = existing?.copy(
                        bonusNumber = official.bonusNumber,
                        rank1PrizeAmount = official.prizeAmounts[1] ?: existing.rank1PrizeAmount,
                        rank2PrizeAmount = official.prizeAmounts[2] ?: existing.rank2PrizeAmount,
                        rank3PrizeAmount = official.prizeAmounts[3] ?: existing.rank3PrizeAmount,
                        rank4PrizeAmount = official.prizeAmounts[4] ?: existing.rank4PrizeAmount,
                        rank5PrizeAmount = official.prizeAmounts[5] ?: existing.rank5PrizeAmount,
                        dataSource = lottoDrawSourceOfficial,
                        sourceReference = official.sourceReference,
                        sourceContentHash = official.sourceContentHash,
                    ) ?: officialEntity
                    if (existing != drawToSave) {
                        habitDao.upsertLottoDraw(drawToSave)
                        savedCount += 1
                    }
                    // 현재 확인 회차 및 당첨금이 뒤늦게 확인된 회차를 처리한다.
                    val prizeDataSupplemented = existing != null && (
                        existing.bonusNumber == null || (1..3).any { rank ->
                            existing.prizeAmount(rank) == null && drawToSave.prizeAmount(rank) != null
                        }
                    )
                    if ((official.roundNo >= (localLatestRound ?: 1) || existing == null || prizeDataSupplemented) &&
                        !registerPurchasedLottoWinning(drawToSave, updateExisting = prizeDataSupplemented)) {
                        prizePendingRounds += official.roundNo
                    }
                }
                if (savedCount > 0) recalculateAllLottoWinningStats()
            }
        }
        return LotteryOfficialSyncResult(
            product = LotteryProduct.LOTTO_645,
            savedCount = savedCount,
            latestOfficialRound = latestOfficial.roundNo,
            latestOfficialDrawDate = latestOfficial.drawDate,
            lottoPrizePendingRounds = prizePendingRounds,
        )
    }

    private suspend fun syncOfficialPensionLotteryDraws(expectedDrawDate: LocalDate): LotteryOfficialSyncResult {
        val officialDraws = lotteryDrawClient.getPensionLotteryDraws()
        val latestOfficial = officialDraws.maxBy(OfficialPensionLotteryDraw::roundNo)
        require(!latestOfficial.drawDate.isBefore(expectedDrawDate)) {
            "$expectedDrawDate 연금복권 720+ 당첨번호가 아직 공식 사이트에 게시되지 않았습니다."
        }
        val existingByRound = habitDao.getAllPensionLotteryDraws().associateBy(PensionLotteryDrawEntity::roundNo)
        val latestExistingRound = existingByRound.keys.maxOrNull() ?: 1
        var savedCount = 0
        val prizeReviewRounds = mutableListOf<Int>()
        persistChange {
            database.withTransaction {
                officialDraws
                    .asSequence()
                    .filter { draw ->
                        val existing = existingByRound[draw.roundNo]
                        draw.roundNo >= latestExistingRound ||
                            existing?.bonusNumber == null ||
                            existing?.drawDate == null ||
                            existing?.sourceContentHash == null ||
                            existing?.collectedAt == null
                    }
                    .sortedBy(OfficialPensionLotteryDraw::roundNo)
                    .forEach { official ->
                        val newDraw = PensionLotteryDrawEntity(
                            roundNo = official.roundNo,
                            groupNo = official.groupNo,
                            winningNumber = official.winningNumber,
                            bonusNumber = official.bonusNumber,
                            drawDate = official.drawDate,
                            sourceReference = official.sourceReference,
                            sourceContentHash = official.sourceContentHash,
                            collectedAt = LocalDateTime.now(),
                        )
                        val existing = existingByRound[official.roundNo]
                        require(
                            existing == null ||
                                existing.groupNo == official.groupNo &&
                                existing.winningNumber == official.winningNumber &&
                                (existing.bonusNumber == null || existing.bonusNumber == official.bonusNumber),
                        ) {
                            "${official.roundNo}회 연금복권 수동 입력값과 공식 당첨번호가 다릅니다. 자동으로 덮어쓰지 않았습니다."
                        }
                        val officialDataChanged = existing == null ||
                            existing.bonusNumber != official.bonusNumber ||
                            existing.drawDate != official.drawDate ||
                            existing.sourceReference != official.sourceReference ||
                            existing.sourceContentHash != official.sourceContentHash
                        val drawToSave = existing?.copy(
                            bonusNumber = official.bonusNumber,
                            drawDate = official.drawDate,
                            sourceReference = official.sourceReference,
                            sourceContentHash = official.sourceContentHash,
                            collectedAt = if (officialDataChanged) LocalDateTime.now() else existing.collectedAt,
                        ) ?: newDraw
                        if (existing != drawToSave) {
                            habitDao.upsertPensionLotteryDraw(drawToSave)
                            savedCount += 1
                        }
                        evaluatePensionLotteryNumbers(drawToSave)
                        // 과거 저장 이력 전체를 다시 계산하지 않고 현재 및 새로 확인한 회차만 처리한다.
                        if ((official.roundNo >= latestExistingRound || existing == null) &&
                            !registerPurchasedPensionWinning(drawToSave)) {
                            prizeReviewRounds += official.roundNo
                        }
                    }
            }
        }
        pensionLaboratory.prepare()
        return LotteryOfficialSyncResult(
            product = LotteryProduct.PENSION_720,
            savedCount = savedCount,
            latestOfficialRound = latestOfficial.roundNo,
            latestOfficialDrawDate = latestOfficial.drawDate,
            pensionPrizeReviewRounds = prizeReviewRounds,
        )
    }

    suspend fun getPurchasedLottoTicketResult(roundNo: Int): LottoPurchasedTicketResult? {
        require(roundNo > 0) { "당첨 확인 회차가 올바르지 않습니다." }
        val draw = habitDao.getLottoDrawByRoundNo(roundNo) ?: return null
        val tickets = habitDao.getPurchasedLottoTicketsByRound(roundNo)
            .filter(LottoTicketEntity::isPurchased)
        if (tickets.isEmpty()) return null

        val winningTicketRanks = tickets.mapNotNull { ticket ->
            calculateWinningRank(ticket, draw)?.let { rank -> ticket to rank }
        }
        val rankCounts = winningTicketRanks
            .map { (_, rank) -> rank }
            .groupingBy { rank -> rank }
            .eachCount()
        val winningSetCount = winningTicketRanks
            .map { (ticket, _) -> ticket.sourceLabel to (ticket.note ?: "ticket:${ticket.id}") }
            .distinct()
            .size
        val winningNumbers = draw.numbers()
        val maximumMatchCount = tickets.maxOf { ticket ->
            ticket.numbers().count(winningNumbers::contains)
        }
        val estimatedPrizeAmount = rankCounts.entries
            .map { (rank, count) ->
                draw.prizeAmount(rank)?.let { amount -> Math.multiplyExact(amount, count.toLong()) }
            }
            .takeIf { amounts -> amounts.none { it == null } }
            ?.sumOf { it ?: 0L }
        return LottoPurchasedTicketResult(
            roundNo = roundNo,
            totalTicketCount = tickets.size,
            physicalQrTicketCount = tickets.count { ticket -> ticket.sourceLabel == lottoQrSource },
            winningSetCount = winningSetCount,
            winningRankCounts = rankCounts,
            maximumMatchCount = maximumMatchCount,
            estimatedPrizeAmount = estimatedPrizeAmount,
        )
    }

    /** 호출부의 저장 트랜잭션 안에서 해당 회차의 실제 구매 게임만 자동 당첨 이력에 반영한다. */
    private suspend fun registerPurchasedLottoWinning(draw: LottoDrawEntity, updateExisting: Boolean = false): Boolean {
        val existing = habitDao.getLottoWinningsByRound(draw.roundNo)
        if (existing.any { it.sourceLabel != LottoWinningEntity.AUTO_RESULT_SOURCE } || existing.size > 1) return true

        val purchasedTickets = habitDao.getPurchasedLottoTicketsByRound(draw.roundNo)
            .filter { it.isPurchased && it.sourceLabel != randomControlSource }
        if (purchasedTickets.isEmpty()) return true
        if (draw.bonusNumber == null) return false

        var manualAmount = 0L
        var qrAmount = 0L
        for (ticket in purchasedTickets) {
            val rank = calculateWinningRank(ticket, draw) ?: continue
            val prize = draw.prizeAmount(rank)?.takeIf { it > 0L }
            if (prize == null) {
                Log.w("LotteryEvaluation", "Lotto round=${draw.roundNo} rank=$rank phase=auto_winning_prize_pending")
                return false
            }
            if (ticket.sourceLabel == lottoQrSource) {
                qrAmount = Math.addExact(qrAmount, prize)
            } else {
                manualAmount = Math.addExact(manualAmount, prize)
            }
        }
        val total = Math.addExact(manualAmount, qrAmount)
        if (total == 0L) return true
        val memo = listOfNotNull(
            manualAmount.takeIf { it > 0L }?.let { "수동${java.math.BigDecimal.valueOf(it, 4).stripTrailingZeros().toPlainString()}" },
            qrAmount.takeIf { it > 0L }?.let { "자동${java.math.BigDecimal.valueOf(it, 4).stripTrailingZeros().toPlainString()}" },
        ).joinToString(" ")
        val automatic = existing.singleOrNull()
        if (automatic == null) {
            habitDao.insertLottoWinning(LottoWinningEntity(
                roundNo = draw.roundNo,
                amount = total,
                sourceLabel = LottoWinningEntity.AUTO_RESULT_SOURCE,
                memo = memo,
            ))
        } else if (updateExisting && (automatic.amount != total || automatic.memo != memo)) {
            // 신규 구매 또는 누락 당첨금이 확인된 경우만 자동 집계를 갱신한다.
            habitDao.insertLottoWinning(automatic.copy(amount = total, memo = memo))
        }
        return true
    }

    suspend fun getPurchasedPensionLotteryResult(roundNo: Int): PensionLotteryPurchasedNumberResult? {
        require(roundNo > 0) { "당첨 확인 회차가 올바르지 않습니다." }
        val draw = habitDao.getPensionLotteryDraw(roundNo) ?: return null
        val purchases = habitDao.getPensionLotteryPurchasesByRound(roundNo)
        if (purchases.isEmpty()) return null

        val prizeHitsByPurchase = purchases.map { purchase ->
            calculatePensionLotteryPrizeHits(
                purchaseNumber = purchase.pensionNumber,
                winningNumber = draw.winningNumber,
                bonusNumber = draw.bonusNumber,
            )
        }
        return PensionLotteryPurchasedNumberResult(
            roundNo = roundNo,
            winningSetCount = prizeHitsByPurchase.count { hits -> hits.isNotEmpty() },
            winningRanks = prizeHitsByPurchase.flatten().map { hit -> hit.rank }.toSet(),
        )
    }

    /** 결과/구매 저장 트랜잭션에서 번호가 확인된 실제 5조 세트만 당첨금으로 집계한다. */
    private suspend fun registerPurchasedPensionWinning(draw: PensionLotteryDrawEntity, updateExisting: Boolean = false): Boolean {
        val existing = habitDao.getLottoWinningsByRound(draw.roundNo, "연금")
        if (existing.any { it.sourceLabel != LottoWinningEntity.AUTO_RESULT_SOURCE } || existing.size > 1) return true

        val purchases = habitDao.getPensionLotteryPurchasesByRound(draw.roundNo)
        if (purchases.isEmpty()) return true
        if (draw.bonusNumber == null) return false
        if (purchases.any { it.amount != PENSION_SET_PRICE || it.pensionNumber?.matches(Regex("[0-9]{6}")) != true }) {
            Log.w("LotteryEvaluation", "Pension round=${draw.roundNo} phase=auto_winning_purchase_review")
            return false
        }

        val counts = purchases.flatMap { purchase ->
            calculatePensionLotteryPrizeHits(purchase.pensionNumber, draw.winningNumber, draw.bonusNumber)
        }.groupBy { it.rank }.mapValues { (_, hits) -> hits.sumOf { it.ticketCount } }.toSortedMap()
        if (counts.isEmpty()) return true

        var total = 0L
        for ((rank, count) in counts) {
            val amountPerTicket = when (rank) {
                PensionLotteryPrizeRank.THIRD -> 1_000_000L
                PensionLotteryPrizeRank.FOURTH -> 100_000L
                PensionLotteryPrizeRank.FIFTH -> 50_000L
                PensionLotteryPrizeRank.SIXTH -> 5_000L
                PensionLotteryPrizeRank.SEVENTH -> 1_000L
                // 월 지급액이나 전체 지급 예정액을 실제 수령액으로 확정하지 않는다.
                PensionLotteryPrizeRank.FIRST, PensionLotteryPrizeRank.SECOND, PensionLotteryPrizeRank.BONUS -> null
            }
            if (amountPerTicket == null) continue
            total = Math.addExact(total, Math.multiplyExact(amountPerTicket, count.toLong()))
        }
        val requiresAnnuityReceipt = counts.keys.any { it.isAnnuity }
        if (total == 0L) return !requiresAnnuityReceipt
        val memo = counts.entries.filterNot { it.key.isAnnuity }.reversed()
            .joinToString(" · ") { (rank, count) -> "${rank.label} ${count}개" }
        val automatic = existing.singleOrNull()
        if (automatic == null) {
            habitDao.insertLottoWinning(LottoWinningEntity(
                roundNo = draw.roundNo,
                lottoType = "연금",
                amount = total,
                sourceLabel = LottoWinningEntity.AUTO_RESULT_SOURCE,
                memo = memo,
            ))
        } else if (updateExisting && (automatic.amount != total || automatic.memo != memo)) {
            habitDao.insertLottoWinning(automatic.copy(amount = total, memo = memo))
        }
        return !requiresAnnuityReceipt
    }

    fun observePensionLotteryGeneratedNumbers(): Flow<List<PensionLotteryGeneratedNumberEntity>> =
        habitDao.observePensionLotteryGeneratedNumbers()

    internal fun observePurchasedPensionNumbers(roundNo: Int): Flow<List<String>> =
        habitDao.observePurchasedPensionNumbers(roundNo)

    suspend fun savePensionLotteryGeneratedNumbers(numbers: List<PensionLotteryGeneratedNumberEntity>, replacesRecommendationId: Long? = null): Boolean {
        require(numbers.isNotEmpty()) { "저장할 연금 생성번호가 없습니다." }
        return persistChange {
            database.withTransaction {
                insertPensionGeneration(numbers, replacesRecommendationId, habitDao.getAllPensionLotteryDraws())
            }
        }
    }

    private suspend fun insertPensionGeneration(
        numbers: List<PensionLotteryGeneratedNumberEntity>,
        replacesRecommendationId: Long?,
        draws: List<PensionLotteryDrawEntity>,
    ): Boolean {
        val first = numbers.first()
        val analysisThroughRound = requireNotNull(first.analysisThroughRound) { "생성 당시 분석 기준 회차가 없습니다." }
        val targetRound = requireNotNull(first.targetRoundNo) { "생성 당시 대상 회차가 없습니다." }
        val configJson = requireNotNull(first.generationConfigJson) { "생성 당시 설정 원문이 없습니다." }
        val configHash = MessageDigest.getInstance("SHA-256").digest(configJson.toByteArray(Charsets.UTF_8))
            .joinToString("") { byte -> "%02x".format(byte) }
        require(targetRound == analysisThroughRound + 1 && numbers.all {
            it.generationId == first.generationId && it.targetRoundNo == targetRound &&
                it.analysisThroughRound == analysisThroughRound && it.inputDataHash == first.inputDataHash &&
                it.generationVersion == first.generationVersion && it.generationConfigJson == configJson &&
                it.generationConfigHash == configHash
        }) { "${first.generationId} 배치의 생성 회차·입력·설정이 서로 다릅니다." }
        require(numbers.map { it.winningNumber }.distinct().size == numbers.size &&
            numbers.map { it.generationType }.distinct().size == numbers.size) {
            "${first.generationId} 배치에 중복 번호 또는 생성 유형이 있습니다."
        }
        val isBackup = first.generationId.startsWith("backup:")
        val isIndividual = first.generationId.startsWith("single:")
        if (replacesRecommendationId != null) {
            val original = habitDao.getPensionLotteryGeneratedNumber(replacesRecommendationId)
            require(isIndividual && original != null && !original.isControl && !original.isHidden &&
                original.generationType.removeSuffix("_SECOND") == first.generationType) {
                "${first.generationId} 교체 대상 번호 id=$replacesRecommendationId 가 없거나 숨겨졌거나 생성 유형이 다릅니다."
            }
        }
        if (isIndividual) {
            val recommendations = numbers.filterNot { it.isControl }
            val controls = numbers.filter { it.isControl }
            val config = org.json.JSONObject(configJson)
            require(numbers.size == 2 && recommendations.size == 1 && controls.size == 1 &&
                recommendations.single().generationType in setOf("APPEARED", "COLD_MIX") &&
                controls.single().generationType == "CONTROL_1" &&
                config.optString("implementationId") in setOf("pension-individual-v1", "pension-individual-all-groups-v2", "pension-individual-soft-last-digit-v3") && config.optInt("controlCount") == 1) {
                "${first.generationId} 개별 저장에는 추천 1개와 대조군 1개가 필요합니다."
            }
            require(!habitDao.hasPensionLotteryRecommendation(recommendations.single().winningNumber)) {
                "${first.generationId} 번호는 이미 저장되어 있습니다. 다른 번호를 생성해 주세요."
            }
            if (config.optString("candidatePipelineId") in setOf(
                    com.habittracker.ui.lotto.PENSION_PRIZE_PIPELINE, com.habittracker.ui.lotto.PENSION_CASE36_PIPELINE,
                    com.habittracker.ui.lotto.PENSION_CASE557_PIPELINE, com.habittracker.ui.lotto.PENSION_CASE55837_PIPELINE,
                    com.habittracker.ui.lotto.PENSION_CASE3019875_PIPELINE, PENSION_FOUR_DIGITS_PIPELINE,
                    PENSION_CASE18487575_PIPELINE, PENSION_CASE6170005370782_PIPELINE)) {
                val suffix = recommendations.single().winningNumber.takeLast(2)
                require(habitDao.getRecentPensionRecommendations(targetRound, replacesRecommendationId).none { it.endsWith(suffix) }) {
                    "${targetRound}회차 묶음에 같은 끝 두 자리가 있습니다. 번호를 다시 생성해 주세요."
                }
            }
        } else if (!isBackup) {
            val recommendedTypes = setOf("APPEARED", "APPEARED_SECOND", "COLD_MIX", "COLD_MIX_SECOND")
            require(numbers.filterNot { it.isControl }.map { it.generationType }.toSet() == recommendedTypes &&
                numbers.count { it.isControl } == 4 && numbers.size == 8) {
                "${first.generationId} 배치는 추천 4개와 대조군 4개가 필요합니다."
            }
        } else {
            require(numbers.size == 1 && !first.isControl && !first.isEvaluationTarget) {
                "${first.generationId} 예비 번호는 사전 평가 표본으로 등록할 수 없습니다."
            }
            val parentId = first.generationId.removePrefix("backup:").substringBeforeLast(':', missingDelimiterValue = "")
            val parent = habitDao.getPensionLotteryGeneration(parentId).filterNot { it.isControl }
            require(parent.size == 4 && parent.none { it.isHidden } && parent.any { it.generationType == first.generationType } && parent.all {
                it.targetRoundNo == targetRound && it.analysisThroughRound == analysisThroughRound &&
                    it.inputDataHash == first.inputDataHash && it.generationVersion == first.generationVersion &&
                    it.generationConfigHash == configHash && it.generationConfigJson == configJson
            }) { "${first.generationId} 예비 번호의 고정 번호가 없거나 생성 당시 회차·입력·설정이 다릅니다." }
            require(habitDao.getVisiblePensionLotteryBackups("backup:$parentId:").none { it.generationType == first.generationType }) {
                "${first.generationId} 유형의 예비 번호가 이미 저장되어 있습니다."
            }
        }
        val generationDraws = if (isBackup) draws.filter { it.roundNo <= analysisThroughRound } else draws
        require(generationDraws.firstOrNull()?.roundNo == analysisThroughRound &&
            pensionGenerationInputHash(generationDraws) == first.inputDataHash) {
            if (isBackup) {
                "${targetRound}회차 생성 당시 입력을 확인할 수 없어 예비 번호 저장을 중단했습니다. 고정 번호는 유지됩니다."
            } else {
                "${targetRound}회차 생성 이후 분석 입력이 변경되었습니다. 번호를 다시 생성해 주세요."
            }
        }
        val savedAt = lotteryEvaluationNow()
        val eligible = savedAt.isBefore(lotteryEvaluationDeadline(LotteryProduct.PENSION_720, targetRound)) &&
            habitDao.getPensionLotteryDraw(targetRound) == null
        if (!eligible && numbers.any { it.isEvaluationTarget }) {
            Log.i("LotteryEvaluation", "Pension batch=${first.generationId} round=$targetRound phase=save reason=after_draw_deadline")
        }
        habitDao.insertPensionLotteryGeneratedNumbers(numbers.map {
            it.copy(savedAt = savedAt, isEvaluationTarget = it.isEvaluationTarget && eligible)
        })
        if (replacesRecommendationId != null) require(habitDao.hidePensionLotteryRecommendation(replacesRecommendationId) == 1) {
            "${first.generationId} 교체 대상 번호 id=$replacesRecommendationId 상태가 변경되어 저장을 중단했습니다."
        }
        return eligible && numbers.any { it.isEvaluationTarget }
    }

    suspend fun deletePensionLotteryGeneration(generationId: String) {
        require(generationId.isNotBlank()) { "삭제할 연금번호 생성 배치 ID가 필요합니다." }
        persistChange {
            habitDao.deletePensionLotteryGeneration(generationId)
        }
    }

    fun observeCardHistories(): Flow<List<CardHistoryEntity>> =
        habitDao.observeCardHistories()

    fun observeLatestCardHistory(start: LocalDate, end: LocalDate): Flow<CardHistoryEntity?> =
        habitDao.observeLatestCardHistory(start, end)

    fun observeSavedLottoTickets(limit: Int): Flow<List<LottoTicketEntity>> =
        habitDao.observeSavedLottoTickets(limit)

    fun observeAllSavedLottoTickets(): Flow<List<LottoTicketEntity>> =
        habitDao.observeAllSavedLottoTickets()

    fun observeLottoTicketsBySource(sourceLabel: String): Flow<List<LottoTicketEntity>> =
        habitDao.observeLottoTicketsBySource(sourceLabel)

    fun observeLottoScorePerformances(): Flow<List<LottoScorePerformance>> = combine(
        habitDao.observeScoredPurchasedLottoTickets(),
        habitDao.observeAllLottoDraws(),
    ) { tickets, draws ->
        val drawMap = draws.associateBy(LottoDrawEntity::roundNo)
        val samples = tickets.mapNotNull { ticket ->
            val roundNo = ticket.roundNo ?: ticket.note?.let(::extractLottoRoundNo) ?: return@mapNotNull null
            val draw = drawMap[roundNo] ?: return@mapNotNull null
            if (!ticket.createdAt.isBefore(lotteryEvaluationDeadline(LotteryProduct.LOTTO_645, roundNo))) return@mapNotNull null
            val totalScore = ticket.analysisScore ?: return@mapNotNull null
            LottoPerformanceSample(
                roundNo = roundNo,
                sourceLabel = normalizeWinningSource(ticket.sourceLabel),
                generationVersion = ticket.generationVersion,
                generationConfigHash = ticket.generationConfigHash,
                generationMode = ticket.generationMode,
                totalScore = totalScore,
                dataScore = ticket.dataScore,
                patternScore = ticket.patternScore,
                distributionScore = ticket.distributionScore,
                avoidanceScore = ticket.avoidanceScore,
                validationScore = ticket.validationScore,
                matchCount = ticket.numbers().count(draw.numbers()::contains),
            )
        }
        LottoPerformanceAnalyzer.analyze(samples)
    }

    fun observeSavedLottoTicketsByRound(roundNo: Int): Flow<List<LottoTicketEntity>> =
        habitDao.observeSavedLottoTicketsByRound(roundNo)

    fun observeLottoPurchases(lottoType: String, limit: Int): Flow<List<LottoPurchaseEntity>> =
        habitDao.observeLottoPurchases(lottoType, limit)

    fun observeLottoWinnings(lottoType: String, limit: Int): Flow<List<LottoWinningEntity>> =
        habitDao.observeLottoWinnings(lottoType, limit)

    fun observeTotalLottoPurchaseAmount(lottoType: String): Flow<Long> =
        habitDao.observeTotalLottoPurchaseAmount(lottoType)

    fun observeTotalLottoWinningAmount(lottoType: String): Flow<Long> =
        habitDao.observeTotalLottoWinningAmount(lottoType)

    fun observeLottoWinningStats(): Flow<List<LottoWinningStatEntity>> =
        habitDao.observeLottoWinningStats()

    fun observeLottoControlComparisons(): Flow<List<LottoControlComparison>> = combine(
        habitDao.observeLottoEvaluationTickets(),
        habitDao.observeAllLottoDraws(),
    ) { tickets, draws -> buildLottoControlComparisons(tickets, draws) }

    fun observeLottoWeeklyStats(lottoType: String, limit: Int): Flow<List<LottoPeriodStatRow>> =
        habitDao.observeLottoWeeklyStats(lottoType, limit)

    fun observeLottoMonthlyStats(lottoType: String, limit: Int): Flow<List<LottoPeriodStatRow>> =
        habitDao.observeLottoMonthlyStats(lottoType, limit)

    fun observeLottoYearlyStats(lottoType: String, limit: Int): Flow<List<LottoPeriodStatRow>> =
        habitDao.observeLottoYearlyStats(lottoType, limit)

    fun observeMemoNotes(limit: Int): Flow<List<MemoNoteEntity>> =
        habitDao.observeMemoNotes(limit)

    fun observeMemoNotesByQuery(query: String, limit: Int): Flow<List<MemoNoteEntity>> =
        habitDao.observeMemoNotesByQuery(query.trim(), limit)

    fun observePlants(): Flow<List<PlantEntity>> =
        habitDao.observePlants()

    fun observeVocabularyWords(limit: Int): Flow<List<VocabularyWordEntity>> =
        habitDao.observeVocabularyWords(limit)

    fun observeVocabularyWordsByQuery(query: String, limit: Int): Flow<List<VocabularyWordEntity>> =
        habitDao.observeVocabularyWordsByQuery(query.trim(), limit)

    fun observeActiveTaskItems(): Flow<List<TaskItemMasterEntity>> = habitDao.observeActiveTaskItems()

    fun observeMonthlySummaries(startDate: LocalDate, endDate: LocalDate): Flow<List<RecordSummaryRow>> =
        dailyRecords.observeSummaries(startDate, endDate)

    fun observeMonthlyDiarySummaries(startDate: LocalDate, endDate: LocalDate): Flow<List<DiarySummaryRow>> =
        habitDao.observeMonthlyDiarySummaries(startDate, endDate)

    fun observeMonthlyStats(startDate: LocalDate, endDate: LocalDate): Flow<List<MonthlyStatRow>> =
        dailyRecords.observeMonthlyStats(startDate, endDate)

    fun observeDailyTaskStats(startDate: LocalDate, endDate: LocalDate): Flow<List<DailyTaskStatRow>> =
        dailyRecords.observeDailyTaskStats(startDate, endDate)

    suspend fun getDailyRecord(recordDate: LocalDate): DailyRecordEntity? =
        dailyRecords.getRecord(recordDate)

    suspend fun getDiary(recordDate: LocalDate): DailyDiaryEntity? =
        habitDao.getDiaryByDate(recordDate)

    fun observeDiaryList(limit: Int): Flow<List<DiarySearchRow>> =
        habitDao.observeDiaryList(limit)

    fun observeDiaryListByQuery(query: String, limit: Int): Flow<List<DiarySearchRow>> =
        habitDao.observeDiaryListByQuery(query.trim(), limit)

    suspend fun getMemoNote(memoId: Long): MemoNoteEntity? =
        habitDao.getMemoNoteById(memoId)

    suspend fun getPlant(plantId: Long): PlantEntity? =
        habitDao.getPlantById(plantId)

    suspend fun getKisApiConfig(environment: KisEnvironment): KisApiConfig? = withContext(Dispatchers.IO) {
        habitDao.getKisApiConfig(environment.apiValue)?.toKisApiConfig(kisConfigCipher)
    }

    suspend fun hasKisApiConfig(environment: KisEnvironment): Boolean = withContext(Dispatchers.IO) {
        habitDao.hasKisApiConfig(environment.apiValue)
    }

    internal suspend fun kisReviewAccountLabel(): String? = withContext(Dispatchers.IO) {
        habitDao.getKisApiConfig(KisEnvironment.REAL.apiValue)?.let {
            "•••• ${kisConfigCipher.decrypt(it.encryptedAccountNumber).takeLast(4)}-${kisConfigCipher.decrypt(it.encryptedAccountProductCode)}"
        }
    }

    internal suspend fun stockRuleAccount(broker: StockBroker): StockRuleAccount? = withContext(Dispatchers.IO) {
        if (broker == StockBroker.NAMUH) return@withContext namuhTrading.ruleAccount()
        habitDao.getKisApiConfig(KisEnvironment.REAL.apiValue)?.let {
            val number = kisConfigCipher.decrypt(it.encryptedAccountNumber)
            val product = kisConfigCipher.decrypt(it.encryptedAccountProductCode)
            StockRuleAccount("•••• ${number.takeLast(4)}-$product", stockAccountKey("kis", "$number-$product"))
        }
    }

    suspend fun getKisAccessTokenExpiredAt(environment: KisEnvironment): LocalDateTime? = withContext(Dispatchers.IO) {
        habitDao.getKisAccessTokenExpiredAt(environment.apiValue)
    }

    fun observeKisAccessTokenExpiredAt(environment: KisEnvironment): Flow<LocalDateTime?> =
        habitDao.observeKisAccessTokenExpiredAt(environment.apiValue)

    suspend fun getKisBalanceStocks(forceRefresh: Boolean = false): List<KisBalanceStock> = withContext(Dispatchers.IO) {
        val marketTime = ZonedDateTime.now(ZoneId.of("Asia/Seoul")).toLocalTime()
        val market = resolveActiveStockMarket(marketTime) ?: KisStockMarket.KRX
        val requestedAtNanos = System.nanoTime()
        kisBalanceCacheMutex.withLock {
            val nowNanos = System.nanoTime()
            kisBalanceCache
                ?.takeIf { cached ->
                    val refreshedWhileWaiting = cached.fetchedAtNanos >= requestedAtNanos
                    val cacheIsFresh =
                        !forceRefresh && nowNanos - cached.fetchedAtNanos < kisBalanceCacheTtlNanos
                    cached.market == market && (refreshedWhileWaiting || cacheIsFresh)
                }
                ?.let { return@withLock it.stocks }

            val (config, accessToken) = getKisConfigAndAccessToken()
            withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
                kisDomesticStockClient.getBalance(retryConfig, retryToken, market)
            }.also { stocks ->
                kisBalanceCache = KisBalanceCacheEntry(
                    market = market,
                    stocks = stocks,
                    fetchedAtNanos = System.nanoTime(),
                )
            }
        }
    }

    suspend fun getKisCurrentStockQuote(productCode: String): KisCurrentPrice = withContext(Dispatchers.IO) {
        require(productCode.length in 6..7) { "종목코드를 확인해 주세요." }
        val market = currentStockMarket()
        val (config, accessToken) = getKisConfigAndAccessToken()
        withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
            kisDomesticStockClient.getCurrentPrice(retryConfig, retryToken, productCode, market)
        }.also { quote ->
            val currentPrice = quote.currentPrice.toLongOrNull()
            require(currentPrice != null && currentPrice > 0L) {
                "현재가를 확인하지 못했습니다. (종목=$productCode)"
            }
            require(quote.quoteUnit > 0L) { "호가 단위를 확인하지 못했습니다. (종목=$productCode)" }
        }
    }

    suspend fun getKisCurrentStockPrice(productCode: String): Long {
        val currentPrice = getKisCurrentStockQuote(productCode).currentPrice.toLongOrNull()
        require(currentPrice != null && currentPrice > 0L) {
            "현재가를 확인하지 못했습니다. (종목=$productCode)"
        }
        return currentPrice
    }

    suspend fun getStockOrderAvailability(
        draft: KisCashOrderDraft,
        verifiedCurrentPrice: Long? = null,
        knownHoldingQuantity: Long? = null,
        verifiedQuote: KisCurrentPrice? = null,
    ): StockOrderAvailability = withContext(Dispatchers.IO) {
        require(draft.productCode.length in 6..7) { "종목코드를 확인해 주세요." }
        require(draft.orderDivisionCode in setOf(stockLimitOrderCode, stockMarketOrderCode)) {
            "주문 방식은 지정가 또는 시장가만 사용할 수 있습니다."
        }
        require(draft.side != KisOrderSide.SELL || draft.orderDivisionCode != stockMarketOrderCode) {
            "일반 매도는 현재가 지정가만 사용할 수 있습니다. 시장가는 긴급 전체 매도에서만 사용합니다."
        }
        val requestedPrice = draft.orderUnitPrice.toLongOrNull()
            ?: throw IllegalArgumentException("주문단가를 확인해 주세요.")
        if (draft.orderDivisionCode == stockLimitOrderCode) {
            require(requestedPrice > 0L) { "지정가는 1원 이상으로 입력해 주세요." }
        } else {
            require(requestedPrice == 0L) { "시장가 주문단가는 0이어야 합니다." }
        }
        val market = KisStockMarket.values()
            .firstOrNull { it.orderExchangeCode == draft.exchangeIdDivisionCode }
            ?: throw IllegalArgumentException("거래소는 KRX, NXT 또는 SOR만 사용할 수 있습니다.")
        verifiedQuote?.let { quote ->
            require(quote.productCode == draft.productCode && quote.market == market) {
                "현재가 조회 종목과 주문 거래소가 일치하지 않습니다. (종목=${draft.productCode})"
            }
        }
        val (config, accessToken) = getKisConfigAndAccessToken()
        val quote = verifiedQuote ?: if (verifiedCurrentPrice == null || draft.orderDivisionCode == stockLimitOrderCode) {
            withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
                kisDomesticStockClient.getCurrentPrice(retryConfig, retryToken, draft.productCode, market)
            }
        } else {
            null
        }
        val currentPrice = quote?.currentPrice?.toLongOrNull()
            ?: verifiedCurrentPrice
            ?: throw IllegalStateException("현재가를 확인하지 못했습니다. (종목=${draft.productCode})")
        require(currentPrice > 0L) { "현재가를 확인하지 못했습니다. (종목=${draft.productCode})" }
        if (draft.orderDivisionCode == stockLimitOrderCode) {
            requireValidLimitOrderPrice(
                productCode = draft.productCode,
                requestedPrice = requestedPrice,
                currentPrice = currentPrice,
                quoteUnit = quote?.quoteUnit
                    ?: throw IllegalStateException("호가 단위를 확인하지 못했습니다. (종목=${draft.productCode})"),
                quoteUnitPolicy = quote?.quoteUnitPolicy,
            )
        }
        val holdingQuantity = knownHoldingQuantity ?: getKisBalanceStocks()
            .firstOrNull { it.productCode == draft.productCode }
            ?.quantity
            ?.toLongOrNull()
            ?: 0L

        if (draft.side == KisOrderSide.SELL) {
            val sellable = withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
                kisDomesticStockClient.getSellableQuantity(retryConfig, retryToken, draft.productCode)
            }.quantity.toLongOrNull() ?: 0L
            return@withContext StockOrderAvailability(
                side = draft.side,
                holdingQuantity = holdingQuantity,
                availableQuantity = sellable,
                availableAmount = runCatching { Math.multiplyExact(sellable, currentPrice) }.getOrNull(),
                currentPrice = currentPrice,
                quoteUnit = quote?.quoteUnit,
            )
        }

        val buyable = withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
            kisDomesticStockClient.getBuyableQuantity(
                config = retryConfig,
                accessToken = retryToken,
                productCode = draft.productCode,
                unitPrice = draft.orderUnitPrice,
                orderDivisionCode = if (draft.orderDivisionCode == stockLimitOrderCode) {
                    stockMarketOrderCode
                } else {
                    draft.orderDivisionCode
                },
            )
        }
        val estimatedUnitPrice = if (draft.orderDivisionCode == stockLimitOrderCode) requestedPrice else currentPrice
        val safety = getStockSafetyConfig()
        val dailyUsed = habitDao.getSubmittedBuyAmount(LocalDate.now())
        val maxBySingleOrder = safety.maxOrderAmount?.div(estimatedUnitPrice) ?: Long.MAX_VALUE
        val maxByDailyLimit = safety.dailyBuyLimit
            ?.let { limit -> (limit - dailyUsed).coerceAtLeast(0L) / estimatedUnitPrice }
            ?: Long.MAX_VALUE
        val availableQuantity = minOf(buyable.quantity, maxBySingleOrder, maxByDailyLimit).coerceAtLeast(0L)
        StockOrderAvailability(
            side = draft.side,
            holdingQuantity = holdingQuantity,
            availableQuantity = availableQuantity,
            availableAmount = runCatching { Math.multiplyExact(availableQuantity, estimatedUnitPrice) }.getOrNull(),
            currentPrice = currentPrice,
            quoteUnit = quote?.quoteUnit,
        )
    }

    suspend fun getKisMarketCapStocks(): List<KisMarketCapStock> = withContext(Dispatchers.IO) {
        kisMarketCapCacheMutex.withLock {
            val today = LocalDate.now()
            readKisMarketCapCache(today).takeIf { it.isNotEmpty() }
                ?: run {
                    val (config, accessToken) = getKisConfigAndAccessToken()
                    withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
                        kisDomesticStockClient.getMarketCapRanking(retryConfig, retryToken)
                    }.also { stocks ->
                        if (stocks.isNotEmpty()) saveKisMarketCapCache(today, stocks)
                    }
                }
        }
    }

    private suspend fun invalidateKisBalanceCache() {
        kisBalanceCacheMutex.withLock {
            kisBalanceCache = null
        }
    }

    suspend fun isKisMarketOpenDay(date: LocalDate): Boolean = withContext(Dispatchers.IO) {
        if (kisMarketCalendarPrefs.getString(kisMarketOpenDateKey, null) == date.toString() &&
            kisMarketCalendarPrefs.contains(kisMarketOpenValueKey)) {
            return@withContext kisMarketCalendarPrefs.getBoolean(kisMarketOpenValueKey, false)
        }
        val (config, accessToken) = getKisConfigAndAccessToken()
        withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
            kisDomesticStockClient.isMarketOpenDay(retryConfig, retryToken, date)
        }.also { isOpen ->
            kisMarketCalendarPrefs.edit()
                .putString(kisMarketOpenDateKey, date.toString())
                .putBoolean(kisMarketOpenValueKey, isOpen)
                .apply()
        }
    }

    internal suspend fun isStockMarketOpenDay(date: LocalDate): Boolean = withContext(Dispatchers.IO) {
        if (date.dayOfWeek == DayOfWeek.SATURDAY || date.dayOfWeek == DayOfWeek.SUNDAY) return@withContext false
        var calendarFailure: Exception? = null
        if (habitDao.hasKisApiConfig(KisEnvironment.REAL.apiValue) ||
            kisMarketCalendarPrefs.getString(kisMarketOpenDateKey, null) == date.toString()) {
            try {
                return@withContext isKisMarketOpenDay(date)
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                calendarFailure = error
                Log.w("StockAutomation", "개장일 조회 실패, 당일 코스피 확인 date=$date cause=${error.javaClass.simpleName}")
            }
        }
        // 휴장 응답은 그대로 따른다. 달력을 읽지 못했을 때만 당일 거래 증거를 사용한다.
        try {
            val basis = StockReviewBasis.KOSPI
            stockMonitoringQuote(ReviewQuoteKey(basis, requireNotNull(basis.indexCode))) {
                it.asOf.toLocalDate() == date && it.isConfirmedIndex(reviewNow())
            }
            true
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            calendarFailure?.let { error.addSuppressed(it) }
            throw IllegalStateException("개장일을 확인하지 못해 자동 주문을 보류합니다. ($date)", error)
        }
    }

    fun observeStockOrders(): Flow<List<StockOrderEntity>> = habitDao.observeStockOrders()

    fun observeStockAssetSnapshots(limit: Int = 90): Flow<List<StockAssetSnapshotEntity>> =
        habitDao.observeStockAssetSnapshots(limit)

    suspend fun saveStockAssetSnapshot(balanceStocks: List<KisBalanceStock>): StockAssetSnapshotEntity {
        val purchaseAmount = balanceStocks.sumOf { stock ->
            (stock.quantity.toLongOrNull() ?: 0L) * (stock.averagePrice.toDoubleOrNull()?.roundToLong() ?: 0L)
        }
        val valuationAmount = balanceStocks.sumOf { stock ->
            (stock.quantity.toLongOrNull() ?: 0L) * (stock.currentPrice.toLongOrNull() ?: 0L)
        }
        val realizedProfitLoss = calculateStockJournalAnalysis(habitDao.getStockOrders()).estimatedRealizedProfit
        val snapshot = StockAssetSnapshotEntity(
            snapshotDate = LocalDate.now(),
            purchaseAmount = purchaseAmount,
            valuationAmount = valuationAmount,
            evaluationProfitLoss = valuationAmount - purchaseAmount,
            realizedProfitLoss = realizedProfitLoss,
        )
        persistChange { habitDao.upsertStockAssetSnapshot(snapshot) }
        return snapshot
    }

    fun observeStockSellAllocations(): Flow<List<StockSellAllocationEntity>> =
        habitDao.observeStockSellAllocations()

    fun observeStockExitRules(): Flow<List<StockExitRuleEntity>> = habitDao.observeStockExitRules()

    fun observeStockTargetAllocations(): Flow<List<StockTargetAllocationEntity>> =
        habitDao.observeStockTargetAllocations()

    fun observeStockSafetyConfig(): Flow<StockSafetyConfigEntity?> = habitDao.observeStockSafetyConfig()

    fun observeStockAutomationEvents(limit: Int = 100): Flow<List<StockAutomationEventEntity>> =
        habitDao.observeStockAutomationEvents(limit)

    suspend fun saveStockErrorEvent(
        eventType: String,
        title: String,
        message: String,
        productCode: String? = null,
    ) {
        saveStockAutomationEvent(
            level = "ERROR",
            eventType = eventType,
            productCode = productCode,
            message = "$title\n$message",
        )
    }

    suspend fun clearStockAutomationEvents() {
        persistChange { habitDao.deleteAllStockAutomationEvents() }
    }

    suspend fun getStockSafetyConfig(): StockSafetyConfigEntity = withContext(Dispatchers.IO) {
        habitDao.getStockSafetyConfig() ?: StockSafetyConfigEntity(id = stockSafetyConfigId)
    }

    suspend fun saveStockSafetyConfig(config: StockSafetyConfigEntity) {
        if (config.monitoringEnabled) {
            require(config.monitorIntervalMinutes?.let { it > 0 } == true) { "잔고·안전설정 동기화 주기를 1분 이상 입력해 주세요." }
        }
        if (config.crashGuardEnabled) {
            require(config.crashBenchmarkCode in setOf("0001", "1001", "2001")) { "급락 감시 기준 지수를 선택해 주세요." }
            require(config.crashThresholdPercent?.let { it > 0.0 } == true) { "급락 차단 기준을 0보다 크게 입력해 주세요." }
        }
        require(config.maxOrderAmount == null || config.maxOrderAmount > 0L) { "1회 최대 주문금액은 0보다 커야 합니다." }
        require(config.dailyBuyLimit == null || config.dailyBuyLimit > 0L) { "하루 최대 매수금액은 0보다 커야 합니다." }
        persistChange {
            habitDao.upsertStockSafetyConfig(config.copy(id = stockSafetyConfigId, updatedAt = LocalDateTime.now()))
        }
    }

    suspend fun setStockMonitoringEnabled(enabled: Boolean) {
        val current = getStockSafetyConfig()
        saveStockSafetyConfig(current.copy(monitoringEnabled = enabled))
    }

    suspend fun setGlobalStockOrderBlock(blocked: Boolean, reason: String? = null) {
        val current = getStockSafetyConfig()
        persistChange {
            habitDao.upsertStockSafetyConfig(
                current.copy(
                    globalOrderBlocked = blocked,
                    blockReason = reason?.trim()?.takeIf(String::isNotBlank),
                    updatedAt = LocalDateTime.now(),
                ),
            )
        }
        saveStockAutomationEvent(
            level = if (blocked) "WARN" else "INFO",
            eventType = if (blocked) "ORDER_BLOCKED" else "ORDER_BLOCK_RELEASED",
            message = if (blocked) "전체 주문을 차단했습니다. ${reason.orEmpty()}" else "사용자가 전체 주문 차단을 해제했습니다.",
        )
    }

    internal suspend fun saveStockPriceInstructions(
        instructions: List<StockPriceInstruction>,
        broker: StockBroker,
        automatic: Boolean,
        account: String,
        accountKey: String?,
        todayOnly: Boolean,
    ) = withContext(Dispatchers.IO) {
        require(instructions.isNotEmpty() && account.isNotBlank()) { "계좌와 등록할 조건을 확인해 주세요." }
        if (automatic) {
            val current = stockRuleAccount(broker)
            require(current != null && account == current.label && accountKey == current.key) {
                "${broker.label} 실전 계좌를 다시 확인해 주세요."
            }
        }
        val sells = instructions.filter { it.condition.side == KisOrderSide.SELL }
        if (automatic && sells.isNotEmpty()) {
            val holdings = when (broker) {
                StockBroker.KIS -> getKisBalanceStocks(forceRefresh = true)
                StockBroker.NAMUH -> namuhTrading.holdings()
            }.associateBy { it.productCode }
            for ((name, condition) in sells) {
                val held = holdings[condition.code]
                require(held != null && held.productName.stockNameKey() == name.stockNameKey() &&
                    held.quantity.toLongOrNull()?.let { it > 0L } == true) {
                    "${condition.code} 보유 내역을 확인할 수 없어 등록하지 않았습니다."
                }
            }
        }
        persistChange {
            database.withTransaction {
                val now = reviewNow()
                val active = if (automatic) {
                    habitDao.getEnabledStockExitRules().filter {
                        (it.reviewBroker ?: StockBroker.KIS) == broker && (it.reviewAccount == accountKey || it.reviewBroker == null)
                    }
                } else habitDao.pendingStockReviewAlerts(now).filter { it.reviewBroker == broker && it.reviewAccount == account.trim() }
                val seen = active.mapNotNullTo(mutableSetOf()) { it.priceCondition() }
                for ((name, condition) in instructions) {
                    val (code, price, direction, side, quantity) = condition
                    require(name.isNotBlank() && code.matches(Regex("[A-Z0-9]{6,7}")) && price > 0) {
                        "종목과 가격을 확인해 주세요."
                    }
                    require(seen.add(condition)) { "$code ${price}원 ${direction.label} 조건이 중복됩니다." }
                    val rule = if (automatic) {
                        require(side != null && quantity != null && quantity > 0L) { "매매 구분과 고정 수량을 확인해 주세요." }
                        require(broker != StockBroker.NAMUH || code.length == 6) { "나무 종목코드는 6자리로 입력해 주세요." }
                        val action = when (side) {
                            KisOrderSide.BUY -> StockRuleAction.AUTO_BUY
                            KisOrderSide.SELL -> StockRuleAction.AUTO_SELL
                        }
                        StockExitRuleEntity(
                            productCode = code, productName = name, ruleType = condition.type.name,
                            triggerPrice = price, triggerValue = 0.0, plannedQuantity = quantity,
                            reviewBroker = broker, reviewAccount = requireNotNull(accountKey),
                            sellQuantityPercent = 0.0, actionMode = action.name, orderDivisionCode = stockLimitOrderCode,
                        )
                    } else {
                        require(side == null && quantity == null) { "가격 알림은 매매 구분과 수량 없이 등록해 주세요." }
                        StockReviewDraft(
                            broker = broker, account = account, code = code, name = name, priceOnly = true,
                            target = price.toString(), direction = direction, todayOnly = todayOnly,
                        ).toReviewRule(now)
                    }
                    habitDao.upsertStockExitRule(rule)
                }
            }
        }
    }

    suspend fun saveStockExitRule(
        ruleId: Long?,
        productCode: String,
        productName: String,
        ruleType: StockExitRuleType,
        triggerValue: Double?,
        triggerPrice: Long?,
        sellQuantityPercent: Double,
        actionMode: StockRuleAction,
        orderDivisionCode: String,
    ) {
        val sanitizedCode = productCode.trim()
        require(sanitizedCode.length in 6..7) { "종목코드를 선택해 주세요." }
        require(!ruleType.isFixedPriceRule) { "고정 수량 목표가 규칙은 텍스트 등록에서 확인해 주세요." }
        if (ruleType == StockExitRuleType.TIME_EXIT) {
            require(triggerValue != null && triggerValue > 0.0) { "보유 기간은 0보다 커야 합니다." }
        } else if (ruleType == StockExitRuleType.INTRADAY_RISE) {
            require(triggerValue != null && triggerValue > 0.0 && triggerPrice == null) {
                "당일 상승 기준 %를 0보다 크게 입력해 주세요."
            }
        } else {
            require((triggerValue != null) xor (triggerPrice != null)) { "% 또는 직접 가격 중 하나만 입력해 주세요." }
            require(triggerValue == null || triggerValue > 0.0) { "% 기준은 0보다 커야 합니다." }
            require(triggerPrice == null || triggerPrice > 0L) { "직접 가격은 0보다 커야 합니다." }
        }
        if (actionMode != StockRuleAction.NOTIFY_ONLY) {
            require(sellQuantityPercent > 0.0 && sellQuantityPercent <= 100.0) {
                "주문 비율은 0 초과 100 이하로 입력해 주세요."
            }
        }
        require(actionMode != StockRuleAction.AUTO_BUY || ruleType == StockExitRuleType.INTRADAY_RISE) {
            "자동 매수는 당일 상승 규칙에서만 사용할 수 있습니다."
        }
        require(orderDivisionCode in setOf(stockLimitOrderCode, stockMarketOrderCode)) { "자동 주문 방식은 지정가 또는 시장가만 사용할 수 있습니다." }
        val storedOrderDivisionCode = if (actionMode == StockRuleAction.AUTO_SELL) {
            stockLimitOrderCode
        } else {
            orderDivisionCode
        }
        val now = LocalDateTime.now()
        persistChange {
            habitDao.upsertStockExitRule(
                StockExitRuleEntity(
                    id = ruleId ?: 0,
                    productCode = sanitizedCode,
                    productName = productName.trim().ifBlank { sanitizedCode },
                    ruleType = ruleType.name,
                    triggerValue = triggerValue ?: 0.0,
                    triggerPrice = if (ruleType in setOf(StockExitRuleType.TIME_EXIT, StockExitRuleType.INTRADAY_RISE)) null else triggerPrice,
                    sellQuantityPercent = if (actionMode != StockRuleAction.NOTIFY_ONLY) sellQuantityPercent else 0.0,
                    actionMode = actionMode.name,
                    orderDivisionCode = storedOrderDivisionCode,
                    referenceHighPrice = null,
                    enabled = true,
                    lastTriggeredAt = null,
                    createdAt = now,
                    updatedAt = now,
                ),
            )
        }
    }

    suspend fun setStockExitRuleEnabled(rule: StockExitRuleEntity, enabled: Boolean) {
        if (enabled && rule.isFixedPriceRule) {
            val broker = requireNotNull(rule.reviewBroker)
            val account = stockRuleAccount(broker)
            check(account != null && account.key == rule.reviewAccount) { "등록한 실전 계좌를 확인해 주세요." }
            val condition = requireNotNull(rule.priceCondition())
            if (condition.side == KisOrderSide.SELL) {
                val holdings = if (broker == StockBroker.KIS) getKisBalanceStocks(forceRefresh = true) else namuhTrading.holdings()
                check(holdings.any { it.productCode == rule.productCode && it.productName.stockNameKey() == rule.productName.stockNameKey() }) {
                    "보유 중인 종목만 매도 규칙을 다시 사용할 수 있습니다."
                }
            }
            persistChange {
                database.withTransaction {
                    check(habitDao.getEnabledStockExitRules(rule.productCode).none {
                        it.reviewBroker == broker && it.reviewAccount == account.key && it.priceCondition() == condition
                    }) { "이미 활성화된 조건입니다." }
                    habitDao.updateStockExitRule(rule.copy(enabled = true, lastTriggeredAt = null, updatedAt = LocalDateTime.now()))
                }
            }
            return
        }
        persistChange {
            habitDao.updateStockExitRule(
                rule.copy(
                    enabled = enabled,
                    referenceHighPrice = if (enabled) null else rule.referenceHighPrice,
                    lastTriggeredAt = if (enabled) null else rule.lastTriggeredAt,
                    updatedAt = LocalDateTime.now(),
                ),
            )
        }
    }

    suspend fun saveBuyLotTakeProfitRule(buyOrderId: Long, targetReturnPercent: Double) = withContext(Dispatchers.IO) {
        require(targetReturnPercent.isFinite() && targetReturnPercent > 0.0) {
            "목표 잔여 수익률은 0보다 큰 숫자로 입력해 주세요."
        }
        stockAutomationMutex.withLock {
            val order = habitDao.getStockOrderById(buyOrderId)
                ?: throw IllegalArgumentException("매수 주문 $buyOrderId 를 찾을 수 없습니다.")
            require(order.side == KisOrderSide.BUY.name && order.remainingQuantity > 0L) {
                "매수 주문 $buyOrderId 에 매도할 잔여 수량이 없습니다."
            }
            require((order.filledAveragePrice ?: order.referencePrice) > 0L) {
                "매수 주문 $buyOrderId 의 체결가를 확인할 수 없습니다."
            }
            val existing = habitDao.getStockExitRuleByBuyOrderId(buyOrderId)
            val now = LocalDateTime.now()
            persistChange {
                habitDao.upsertStockExitRule(
                    StockExitRuleEntity(
                        id = existing?.id ?: 0L,
                        productCode = order.productCode,
                        productName = order.productName,
                        buyOrderId = buyOrderId,
                        ruleType = StockExitRuleType.TAKE_PROFIT.name,
                        triggerValue = targetReturnPercent,
                        sellQuantityPercent = 100.0,
                        actionMode = StockRuleAction.AUTO_SELL.name,
                        orderDivisionCode = stockLimitOrderCode,
                        enabled = true,
                        createdAt = existing?.createdAt ?: now,
                        updatedAt = now,
                    ),
                )
            }
        }
    }

    suspend fun deleteStockExitRule(ruleId: Long) {
        persistChange { habitDao.deleteStockExitRule(ruleId) }
    }

    suspend fun saveStockTargetAllocation(productCode: String, productName: String, targetPercent: Double) {
        val sanitizedCode = productCode.trim()
        require(sanitizedCode.length in 6..7) { "종목코드를 선택해 주세요." }
        require(targetPercent > 0.0 && targetPercent <= 100.0) { "목표 비중은 0 초과 100 이하로 입력해 주세요." }
        val others = habitDao.getEnabledStockTargetAllocations().filterNot { it.productCode == sanitizedCode }
        require(others.sumOf(StockTargetAllocationEntity::targetPercent) + targetPercent <= 100.0001) {
            "목표 비중 합계는 100%를 초과할 수 없습니다."
        }
        persistChange {
            habitDao.upsertStockTargetAllocation(
                StockTargetAllocationEntity(
                    productCode = sanitizedCode,
                    productName = productName.trim().ifBlank { sanitizedCode },
                    targetPercent = targetPercent,
                    enabled = true,
                    updatedAt = LocalDateTime.now(),
                ),
            )
        }
    }

    suspend fun deleteStockTargetAllocation(productCode: String) {
        persistChange { habitDao.deleteStockTargetAllocation(productCode) }
    }

    suspend fun placeKisCashOrder(
        draft: KisCashOrderDraft,
        productName: String,
        source: StockOrderSource = StockOrderSource.MANUAL,
        requireAutomaticEnabled: Boolean = false,
        isEmergencyLiquidation: Boolean = false,
        verifiedCurrentPrice: Long? = null,
        verifiedQuoteUnit: Long? = null,
        skipCrashGuardRefresh: Boolean = false,
        intendedBuyOrderId: Long? = null,
        priceRule: StockExitRuleEntity? = null,
    ): StockOrderEntity = withContext(Dispatchers.IO) {
        stockOrderMutex.withLock {
            require(!isEmergencyLiquidation || draft.side == KisOrderSide.SELL) {
                "긴급 청산은 매도 주문에만 사용할 수 있습니다."
            }
            val quantity = draft.orderQuantity.toLongOrNull()
            require(quantity?.let { it > 0L } == true) { "주문 수량은 1주 이상이어야 합니다." }
            val requestedPrice = draft.orderUnitPrice.toLongOrNull()
            require(requestedPrice?.let { it >= 0L } == true) { "주문단가를 확인해 주세요." }
            require(draft.productCode.length in 6..7) { "종목코드를 확인해 주세요." }
            require(draft.orderDivisionCode in setOf(stockLimitOrderCode, stockMarketOrderCode)) {
                "주문 방식은 지정가 또는 시장가만 사용할 수 있습니다."
            }
            require(!isEmergencyLiquidation || draft.orderDivisionCode == stockMarketOrderCode) {
                "긴급 전체 매도는 시장가만 사용할 수 있습니다."
            }
            require(
                draft.side != KisOrderSide.SELL ||
                    draft.orderDivisionCode != stockMarketOrderCode ||
                    isEmergencyLiquidation,
            ) {
                "일반 매도는 현재가 지정가만 사용할 수 있습니다. 시장가는 긴급 전체 매도에서만 사용합니다."
            }
            intendedBuyOrderId?.let { buyOrderId ->
                require(draft.side == KisOrderSide.SELL) { "매수 lot 연결은 매도 주문에만 사용할 수 있습니다." }
                val buyOrder = habitDao.getStockOrderById(buyOrderId)
                    ?: throw IllegalArgumentException("연결할 매수 기록을 찾을 수 없습니다. (id=$buyOrderId)")
                require(buyOrder.side == KisOrderSide.BUY.name) { "매수 기록을 선택해 주세요." }
                require(buyOrder.productCode == draft.productCode) { "같은 종목의 매수 기록만 선택할 수 있습니다." }
                require(quantity <= buyOrder.remainingQuantity) {
                    "매도 수량이 선택한 매수 기록의 남은 수량을 초과합니다."
                }
            }
            val quoteMarket = KisStockMarket.values()
                .firstOrNull { it.orderExchangeCode == draft.exchangeIdDivisionCode }
                ?: throw IllegalArgumentException("거래소는 KRX, NXT 또는 SOR만 사용할 수 있습니다.")
            if (draft.orderDivisionCode == stockLimitOrderCode) {
                require(requestedPrice > 0L) { "지정가는 1원 이상으로 입력해 주세요." }
            } else {
                require(requestedPrice == 0L) { "시장가 주문단가는 0이어야 합니다." }
            }

            var safety = getStockSafetyConfig()
            require(!isStockOrderBlocked(safety, isEmergencyLiquidation)) {
                "전체 주문이 차단되어 있습니다. ${safety.blockReason.orEmpty()}"
            }
            if (requireAutomaticEnabled) {
                require(safety.automaticOrderEnabled) { "자동 주문 실행이 꺼져 있습니다." }
            }
            require(habitDao.countUnfinishedStockOrders(draft.productCode, draft.side.name) == 0) {
                "같은 종목의 ${draft.side.label} 미완료 주문이 있습니다. 체결 상태를 먼저 동기화해 주세요."
            }

            val (config, accessToken) = getKisConfigAndAccessToken()
            if (priceRule != null) {
                check(priceRule.reviewBroker == StockBroker.KIS && priceRule.reviewBasis == null && priceRule.isFixedPriceRule &&
                    priceRule.reviewAccount == stockAccountKey("kis", "${config.accountNumber}-${config.accountProductCode}") &&
                    priceRule.productCode == draft.productCode && priceRule.plannedQuantity == quantity &&
                    priceRule.priceCondition()?.side == draft.side && draft.orderDivisionCode == stockLimitOrderCode &&
                    requireAutomaticEnabled) { "한국투자증권 계좌 또는 등록한 가격 규칙과 주문이 일치하지 않습니다." }
            }
            if (!isEmergencyLiquidation && !skipCrashGuardRefresh) {
                safety = refreshCrashGuard(safety)
            }
            require(!isStockOrderBlocked(safety, isEmergencyLiquidation)) {
                "급락 안전장치로 전체 주문이 차단되었습니다. ${safety.blockReason.orEmpty()}"
            }

            val quote = if (
                verifiedCurrentPrice == null ||
                draft.orderDivisionCode == stockLimitOrderCode && verifiedQuoteUnit == null
            ) {
                withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
                    kisDomesticStockClient.getCurrentPrice(retryConfig, retryToken, draft.productCode, quoteMarket)
                }
            } else {
                null
            }
            val currentPrice = verifiedCurrentPrice
                ?: quote?.currentPrice?.toLongOrNull()
                ?: throw IllegalStateException("현재가를 확인하지 못했습니다. (종목=${draft.productCode})")
            require(currentPrice > 0L) { "현재가를 확인하지 못했습니다. (종목=${draft.productCode})" }
            if (draft.orderDivisionCode == stockLimitOrderCode) {
                requireValidLimitOrderPrice(
                    productCode = draft.productCode,
                    requestedPrice = requestedPrice,
                    currentPrice = currentPrice,
                    quoteUnit = verifiedQuoteUnit ?: quote?.quoteUnit
                        ?: throw IllegalStateException("호가 단위를 확인하지 못했습니다. (종목=${draft.productCode})"),
                    quoteUnitPolicy = quote?.quoteUnitPolicy,
                )
                require(draft.side != KisOrderSide.SELL || requestedPrice == currentPrice) {
                    "일반 매도는 확인한 현재가 지정가로만 주문할 수 있습니다. " +
                        "(종목=${draft.productCode}, 주문가=${requestedPrice}원, 현재가=${currentPrice}원)"
                }
            }
            val estimatedUnitPrice = if (draft.orderDivisionCode == stockLimitOrderCode) requestedPrice else currentPrice
            val estimatedAmount = Math.multiplyExact(quantity, estimatedUnitPrice)
            if (!isEmergencyLiquidation) {
                safety.maxOrderAmount?.let { limit ->
                    require(estimatedAmount <= limit) { "예상 주문금액이 1회 최대 주문금액을 초과합니다. ($estimatedAmount > $limit)" }
                }
            }

            if (draft.side == KisOrderSide.BUY) {
                val dailyUsed = habitDao.getSubmittedBuyAmount(LocalDate.now())
                safety.dailyBuyLimit?.let { limit ->
                    require(dailyUsed + estimatedAmount <= limit) {
                        "오늘 누적 예상 매수금액이 하루 한도를 초과합니다. (${dailyUsed + estimatedAmount} > $limit)"
                    }
                }
                val buyable = withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
                    kisDomesticStockClient.getBuyableQuantity(
                        config = retryConfig,
                        accessToken = retryToken,
                        productCode = draft.productCode,
                        unitPrice = draft.orderUnitPrice,
                        orderDivisionCode = if (draft.orderDivisionCode == stockLimitOrderCode) {
                            stockMarketOrderCode
                        } else {
                            draft.orderDivisionCode
                        },
                    )
                }
                require(quantity <= buyable.quantity) {
                    "매수가능수량을 초과합니다. (요청=${quantity}주, 가능=${buyable.quantity}주)"
                }
            } else {
                val sellable = withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
                    kisDomesticStockClient.getSellableQuantity(retryConfig, retryToken, draft.productCode)
                }.quantity.toLongOrNull() ?: 0L
                require(quantity <= sellable) {
                    "매도가능수량을 초과합니다. (요청=${quantity}주, 가능=${sellable}주)"
                }
            }

            val now = LocalDateTime.now()
            if (priceRule != null) {
                check(resolveActiveStockMarket(reviewNow().toLocalTime()) == quoteMarket) { "주문 전에 거래 시간이 변경되었습니다." }
                persistChange {
                    database.withTransaction {
                        check(habitDao.getStockSafetyConfig() == safety && safety.monitoringEnabled &&
                            habitDao.getEnabledStockExitRules(priceRule.productCode).any { it == priceRule }) {
                            "주문 전에 안전 설정 또는 규칙이 변경되었습니다."
                        }
                        // 주문 응답을 받지 못해도 다음 시세에서 같은 규칙을 다시 전송하지 않는다.
                        habitDao.updateStockExitRule(priceRule.copy(enabled = false, lastTriggeredAt = now, updatedAt = now))
                    }
                }
            }
            val result = try {
                withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
                    if (priceRule != null) {
                        check(retryConfig.accountNumber == config.accountNumber && retryConfig.accountProductCode == config.accountProductCode) {
                            "주문 도중 한국투자증권 계좌가 변경되었습니다."
                        }
                    }
                    kisDomesticStockClient.placeCashOrder(retryConfig, retryToken, draft)
                }
            } catch (timeout: SocketTimeoutException) {
                val unknownOrder = StockOrderEntity(
                    orderNumber = "UNKNOWN-${System.currentTimeMillis()}",
                    orderDate = now.toLocalDate(),
                    orderTime = now.format(java.time.format.DateTimeFormatter.ofPattern("HHmmss")),
                    side = draft.side.name,
                    productCode = draft.productCode,
                    productName = productName.trim().ifBlank { draft.productCode },
                    requestedQuantity = quantity,
                    requestedUnitPrice = requestedPrice,
                    referencePrice = currentPrice,
                    orderDivisionCode = draft.orderDivisionCode,
                    exchangeCode = draft.exchangeIdDivisionCode,
                    source = source.name,
                    intendedBuyOrderId = intendedBuyOrderId,
                    status = StockOrderStatus.UNKNOWN.name,
                    message = "주문 응답 시간 초과. KIS 주문내역 확인 전 재주문 금지",
                    createdAt = now,
                    updatedAt = now,
                )
                persistChange { habitDao.insertStockOrder(unknownOrder) }
                saveStockAutomationEvent(
                    level = "ERROR",
                    eventType = "ORDER_UNKNOWN",
                    productCode = draft.productCode,
                    message = "${productName.ifBlank { draft.productCode }} ${draft.side.label} 주문 응답이 시간 초과되었습니다. KIS 주문내역을 직접 확인해 주세요.",
                )
                throw IllegalStateException("주문 응답이 시간 초과되었습니다. 중복 주문 방지를 위해 KIS 주문내역을 확인하기 전에는 재주문하지 마세요.", timeout)
            }
            val order = StockOrderEntity(
                orderNumber = result.orderNumber,
                orderDate = now.toLocalDate(),
                orderTime = result.orderTime,
                side = draft.side.name,
                productCode = draft.productCode,
                productName = productName.trim().ifBlank { draft.productCode },
                requestedQuantity = quantity,
                requestedUnitPrice = requestedPrice,
                referencePrice = currentPrice,
                orderDivisionCode = draft.orderDivisionCode,
                exchangeCode = draft.exchangeIdDivisionCode,
                source = source.name,
                intendedBuyOrderId = intendedBuyOrderId,
                status = StockOrderStatus.SUBMITTED.name,
                message = result.message,
                createdAt = now,
                updatedAt = now,
            )
            persistChange { habitDao.insertStockOrder(order) }
            invalidateKisBalanceCache()
            saveStockAutomationEvent(
                level = "INFO",
                eventType = "ORDER_SUBMITTED",
                productCode = draft.productCode,
                message = "${order.productName} ${draft.side.label} ${quantity}주 주문을 접수했습니다. (주문번호=${result.orderNumber})",
            )
            order
        }
    }

    suspend fun sellAllKisHoldings(): StockBulkSellResult = withContext(Dispatchers.IO) {
        val marketNow = ZonedDateTime.now(ZoneId.of("Asia/Seoul"))
        require(marketNow.dayOfWeek !in setOf(DayOfWeek.SATURDAY, DayOfWeek.SUNDAY)) {
            "주말에는 보유 종목 전체 매도를 실행할 수 없습니다."
        }
        val market = resolveActiveStockMarket(marketNow.toLocalTime())
            ?: throw IllegalStateException("전체 매도는 정규장 09:00~15:30 또는 NXT 애프터마켓 15:40~20:00에 실행해 주세요.")
        require(isKisMarketOpenDay(marketNow.toLocalDate())) { "KIS 휴장일에는 보유 종목 전체 매도를 실행할 수 없습니다." }

        val safety = getStockSafetyConfig()
        require(!isStockOrderBlocked(safety, isEmergencyLiquidation = true)) {
            "사용자가 전체 주문을 긴급 차단한 상태입니다. 차단을 해제한 뒤 다시 시도해 주세요."
        }
        val (config, accessToken) = getKisConfigAndAccessToken()
        val balances = withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
            kisDomesticStockClient.getBalance(retryConfig, retryToken, market)
        }
            .filter { it.quantity.toLongOrNull()?.let { quantity -> quantity > 0L } == true }
        require(balances.isNotEmpty()) { "매도할 보유 종목이 없습니다." }

        val submittedOrders = mutableListOf<StockOrderEntity>()
        val failures = mutableListOf<StockBulkSellFailure>()
        balances.forEachIndexed { index, balance ->
            val quantity = balance.quantity.toLongOrNull() ?: 0L
            runCatching {
                placeKisCashOrder(
                    draft = KisCashOrderDraft(
                        side = KisOrderSide.SELL,
                        productCode = balance.productCode,
                        orderDivisionCode = stockMarketOrderCode,
                        orderQuantity = quantity.toString(),
                        orderUnitPrice = "0",
                        exchangeIdDivisionCode = market.orderExchangeCode,
                        sellType = "01",
                        conditionPrice = "",
                    ),
                    productName = balance.productName,
                    source = StockOrderSource.MANUAL,
                    isEmergencyLiquidation = true,
                    verifiedCurrentPrice = balance.currentPrice.toLongOrNull()?.takeIf { it > 0L },
                )
            }.onSuccess(submittedOrders::add)
                .onFailure { error ->
                    failures += StockBulkSellFailure(
                        productCode = balance.productCode,
                        productName = balance.productName,
                        reason = error.message ?: "주문 접수에 실패했습니다.",
                    )
                }
            if (index < balances.lastIndex) delay(250L)
        }
        StockBulkSellResult(submittedOrders, failures)
    }

    suspend fun syncStockOrderExecutions(): StockOrderReconciliationResult = withContext(Dispatchers.IO) {
        stockOrderMutex.withLock {
            val (config, accessToken) = getKisConfigAndAccessToken()
            val today = LocalDate.now()
            val startDate = stockExecutionPrefs.getString(lastStockExecutionSyncDateKey, null)
                ?.let { runCatching { LocalDate.parse(it) }.getOrNull() }
                ?.coerceAtMost(today)
                ?.coerceAtLeast(today.minusMonths(3))
                ?: today
            val executions = withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
                kisDomesticStockClient.getOrderExecutions(
                    config = retryConfig,
                    accessToken = retryToken,
                    startDate = startDate,
                    endDate = today,
                )
            }.sortedWith(compareBy(KisOrderExecution::orderDate, KisOrderExecution::orderTime))
            var matchedCount = 0
            var importedCount = 0
            if (executions.isNotEmpty()) {
                persistChange {
                    database.withTransaction {
                        executions.forEach { execution ->
                            val storedOrder = habitDao.getStockOrder(execution.orderDate, execution.orderNumber)
                            if (storedOrder != null) {
                                applyStockExecutionInTransaction(
                                    order = storedOrder,
                                    filledQuantity = execution.filledQuantity,
                                    filledAveragePrice = execution.filledAveragePrice,
                                    canceledQuantity = execution.canceledQuantity,
                                    rejectedQuantity = execution.rejectedQuantity,
                                    isCanceled = execution.isCanceled,
                                )
                                matchedCount += 1
                                return@forEach
                            }
                            if (execution.filledQuantity <= 0L) return@forEach

                            val filledPrice = execution.filledAveragePrice ?: execution.orderedUnitPrice
                            habitDao.insertStockOrder(
                                StockOrderEntity(
                                    orderNumber = execution.orderNumber,
                                    orderDate = execution.orderDate,
                                    orderTime = execution.orderTime,
                                    side = execution.side.name,
                                    productCode = execution.productCode,
                                    productName = execution.productName.ifBlank { execution.productCode },
                                    requestedQuantity = execution.orderedQuantity.coerceAtLeast(execution.filledQuantity),
                                    requestedUnitPrice = execution.orderedUnitPrice,
                                    referencePrice = filledPrice,
                                    orderDivisionCode = execution.orderDivisionCode,
                                    exchangeCode = execution.exchangeCode,
                                    source = StockOrderSource.EXTERNAL.name,
                                    status = StockOrderStatus.FILLED.name,
                                    filledQuantity = execution.filledQuantity,
                                    filledAveragePrice = execution.filledAveragePrice,
                                    remainingQuantity = if (execution.side == KisOrderSide.BUY) {
                                        execution.filledQuantity
                                    } else {
                                        0L
                                    },
                                    message = "KIS 계좌 체결내역에서 가져온 외부 주문",
                                    createdAt = execution.orderDate.atStartOfDay(),
                                    updatedAt = LocalDateTime.now(),
                                ),
                            )
                            importedCount += 1
                        }
                    }
                }
            }
            stockExecutionPrefs.edit().putString(lastStockExecutionSyncDateKey, today.toString()).apply()
            StockOrderReconciliationResult(
                checkedAt = LocalDateTime.now(),
                matchedExecutionCount = matchedCount,
                importedExternalOrderCount = importedCount,
                unresolvedOrderCount = habitDao.getUnfinishedStockOrders().size,
            )
        }
    }

    suspend fun saveManualStockExecution(
        productCode: String,
        productName: String,
        side: KisOrderSide,
        orderDate: LocalDate,
        quantity: Long,
        unitPrice: Long,
    ) {
        val sanitizedCode = productCode.trim()
        require(sanitizedCode.length in 6..7) { "종목을 선택해 주세요." }
        require(quantity > 0L) { "수량은 1주 이상이어야 합니다." }
        require(unitPrice > 0L) { "실제 체결가는 0보다 커야 합니다." }
        val now = LocalDateTime.now()
        val orderNumber = "MANUAL-${now.format(java.time.format.DateTimeFormatter.ofPattern("yyyyMMddHHmmssSSS"))}"
        persistChange {
            habitDao.insertStockOrder(
                StockOrderEntity(
                    orderNumber = orderNumber,
                    orderDate = orderDate,
                    orderTime = now.format(java.time.format.DateTimeFormatter.ofPattern("HHmmss")),
                    side = side.name,
                    productCode = sanitizedCode,
                    productName = productName.trim().ifBlank { sanitizedCode },
                    requestedQuantity = quantity,
                    requestedUnitPrice = unitPrice,
                    referencePrice = unitPrice,
                    orderDivisionCode = "",
                    exchangeCode = "",
                    source = StockOrderSource.MANUAL_ENTRY.name,
                    status = StockOrderStatus.FILLED.name,
                    filledQuantity = quantity,
                    filledAveragePrice = unitPrice,
                    remainingQuantity = if (side == KisOrderSide.BUY) quantity else 0L,
                    message = "사용자가 직접 입력한 체결 기록",
                    createdAt = now,
                    updatedAt = now,
                ),
            )
        }
    }

    suspend fun updateManualStockExecution(
        orderId: Long,
        productCode: String,
        productName: String,
        side: KisOrderSide,
        orderDate: LocalDate,
        quantity: Long,
        unitPrice: Long,
    ) {
        val sanitizedCode = productCode.trim()
        require(sanitizedCode.length in 6..7) { "종목을 선택해 주세요." }
        require(quantity > 0L) { "수량은 1주 이상이어야 합니다." }
        require(unitPrice > 0L) { "실제 체결가는 0보다 커야 합니다." }
        persistChange {
            database.withTransaction {
                val order = habitDao.getStockOrderById(orderId)
                    ?: throw IllegalArgumentException("수동 체결 기록을 찾을 수 없습니다. (id=$orderId)")
                require(order.source == StockOrderSource.MANUAL_ENTRY.name) { "수동 입력 기록만 수정할 수 있습니다." }
                require(habitDao.countStockSellAllocations(orderId) == 0) {
                    "매수 lot 연결을 먼저 취소한 후 수정해 주세요."
                }
                require(
                    (order.side == KisOrderSide.BUY.name && order.remainingQuantity == order.filledQuantity) ||
                        (order.side == KisOrderSide.SELL.name && order.appliedFilledQuantity == 0L),
                ) {
                    "다른 매매에 사용된 기록은 연결을 해제한 후 수정해 주세요."
                }
                habitDao.updateStockOrder(
                    order.copy(
                        orderDate = orderDate,
                        side = side.name,
                        productCode = sanitizedCode,
                        productName = productName.trim().ifBlank { sanitizedCode },
                        requestedQuantity = quantity,
                        requestedUnitPrice = unitPrice,
                        referencePrice = unitPrice,
                        filledQuantity = quantity,
                        appliedFilledQuantity = 0L,
                        filledAveragePrice = unitPrice,
                        remainingQuantity = if (side == KisOrderSide.BUY) quantity else 0L,
                        estimatedRealizedProfit = null,
                        message = "사용자가 수정한 수동 체결 기록",
                        updatedAt = LocalDateTime.now(),
                    ),
                )
            }
        }
    }

    suspend fun allocateStockSellToBuyLot(sellOrderId: Long, buyOrderId: Long, quantity: Long) {
        persistChange {
            database.withTransaction {
                val sellOrder = habitDao.getStockOrderById(sellOrderId)
                    ?: throw IllegalArgumentException("매도 기록을 찾을 수 없습니다. (id=$sellOrderId)")
                val buyOrder = habitDao.getStockOrderById(buyOrderId)
                    ?: throw IllegalArgumentException("매수 기록을 찾을 수 없습니다. (id=$buyOrderId)")
                require(sellOrder.side == KisOrderSide.SELL.name) { "매도 기록만 매수 건에 연결할 수 있습니다." }
                require(buyOrder.side == KisOrderSide.BUY.name) { "매수 기록을 선택해 주세요." }
                require(sellOrder.productCode == buyOrder.productCode) { "같은 종목의 매수 건만 연결할 수 있습니다." }
                require(!buyOrder.orderDate.isAfter(sellOrder.orderDate)) { "매도일 이후의 매수 건은 연결할 수 없습니다." }

                val unallocatedSellQuantity =
                    (sellOrder.filledQuantity - sellOrder.appliedFilledQuantity).coerceAtLeast(0L)
                require(unallocatedSellQuantity > 0L) { "이미 모든 매도 수량이 매수 건에 연결되었습니다." }
                require(buyOrder.remainingQuantity > 0L) { "선택한 매수 건에 남은 수량이 없습니다." }
                require(quantity > 0L && quantity <= unallocatedSellQuantity) {
                    "연결 수량은 남은 매도 수량 이하여야 합니다."
                }
                require(quantity <= buyOrder.remainingQuantity) { "연결 수량이 선택한 매수 건의 남은 수량을 초과합니다." }
                val buyPrice = buyOrder.filledAveragePrice ?: buyOrder.referencePrice
                val sellPrice = sellOrder.filledAveragePrice ?: sellOrder.referencePrice
                require(buyPrice > 0L && sellPrice > 0L) { "매수·매도 체결가를 확인해 주세요." }
                val realizedProfit = Math.multiplyExact(sellPrice - buyPrice, quantity)
                habitDao.insertStockSellAllocation(
                    StockSellAllocationEntity(
                        sellOrderId = sellOrder.id,
                        buyOrderId = buyOrder.id,
                        quantity = quantity,
                        buyUnitPrice = buyPrice,
                        sellUnitPrice = sellPrice,
                        realizedProfit = realizedProfit,
                    ),
                )
                habitDao.updateStockOrder(
                    buyOrder.copy(
                        remainingQuantity = buyOrder.remainingQuantity - quantity,
                        updatedAt = LocalDateTime.now(),
                    ),
                )
                habitDao.updateStockOrder(
                    sellOrder.copy(
                        appliedFilledQuantity = sellOrder.appliedFilledQuantity + quantity,
                        estimatedRealizedProfit =
                            (sellOrder.estimatedRealizedProfit ?: 0L) + realizedProfit,
                        updatedAt = LocalDateTime.now(),
                    ),
                )
            }
        }
    }

    suspend fun deleteStockSellAllocation(allocation: StockSellAllocationEntity) {
        persistChange {
            database.withTransaction {
                val storedAllocation = habitDao.getStockSellAllocationById(allocation.id)
                    ?: throw IllegalArgumentException("이미 취소되었거나 존재하지 않는 매수 건 연결입니다. (id=${allocation.id})")
                val sellOrder = habitDao.getStockOrderById(storedAllocation.sellOrderId)
                    ?: throw IllegalArgumentException("매도 기록을 찾을 수 없습니다. (id=${storedAllocation.sellOrderId})")
                val buyOrder = habitDao.getStockOrderById(storedAllocation.buyOrderId)
                    ?: throw IllegalArgumentException("매수 기록을 찾을 수 없습니다. (id=${storedAllocation.buyOrderId})")
                require(habitDao.deleteStockSellAllocationById(storedAllocation.id) == 1) {
                    "매수 건 연결이 이미 취소되었습니다. (id=${storedAllocation.id})"
                }
                val remainingApplied =
                    (sellOrder.appliedFilledQuantity - storedAllocation.quantity).coerceAtLeast(0L)
                habitDao.updateStockOrder(
                    buyOrder.copy(
                        remainingQuantity = buyOrder.remainingQuantity + storedAllocation.quantity,
                        updatedAt = LocalDateTime.now(),
                    ),
                )
                habitDao.updateStockOrder(
                    sellOrder.copy(
                        appliedFilledQuantity = remainingApplied,
                        intendedBuyOrderId = if (sellOrder.intendedBuyOrderId == storedAllocation.buyOrderId) {
                            null
                        } else {
                            sellOrder.intendedBuyOrderId
                        },
                        estimatedRealizedProfit = if (remainingApplied == 0L) {
                            null
                        } else {
                            (sellOrder.estimatedRealizedProfit ?: 0L) - storedAllocation.realizedProfit
                        },
                        updatedAt = LocalDateTime.now(),
                    ),
                )
            }
        }
    }

    suspend fun resolveUnknownStockOrder(orderId: Long) {
        val order = habitDao.getStockOrderById(orderId)
            ?: throw IllegalArgumentException("주문 기록을 찾을 수 없습니다. (id=$orderId)")
        require(order.status == StockOrderStatus.UNKNOWN.name) { "확인 대기 주문이 아닙니다." }
        persistChange {
            habitDao.updateStockOrder(
                order.copy(
                    status = StockOrderStatus.REJECTED.name,
                    message = "사용자가 KIS 주문내역 확인 후 미접수로 처리",
                    updatedAt = LocalDateTime.now(),
                ),
            )
        }
    }

    suspend fun getStockBuyLotRows(balanceStocks: List<KisBalanceStock>): List<StockBuyLotRow> = withContext(Dispatchers.IO) {
        val orders = habitDao.getFilledStockBuyOrders()
        if (orders.isEmpty()) return@withContext emptyList()
        val allocationsByBuyOrder = habitDao.getStockSellAllocations().groupBy { it.buyOrderId }
        val currentPrices = balanceStocks.associate { balance ->
            balance.productCode to balance.currentPrice.toLongOrNull()
        }
        orders.map { order ->
            val buyPrice = order.filledAveragePrice ?: order.referencePrice
            val currentPrice = currentPrices[order.productCode].takeIf { order.remainingQuantity > 0L }
            val returnPercent = currentPrice?.takeIf { buyPrice > 0L }
                ?.let { (it - buyPrice).toDouble() / buyPrice.toDouble() * 100.0 }
            val allocations = allocationsByBuyOrder[order.id].orEmpty()
            val soldQuantity = allocations.sumOf { it.quantity }
            val realizedSellAmount = allocations.sumOf { it.sellUnitPrice * it.quantity }
            val realizedBuyAmount = allocations.sumOf { it.buyUnitPrice * it.quantity }
            val realizedProfit = allocations.takeIf { it.isNotEmpty() }?.sumOf { it.realizedProfit }
            val realizedAverageSellPrice = soldQuantity.takeIf { it > 0L }
                ?.let { (realizedSellAmount.toDouble() / it.toDouble()).roundToLong() }
            val realizedReturnPercent = realizedProfit?.takeIf { realizedBuyAmount > 0L }
                ?.let { it.toDouble() / realizedBuyAmount.toDouble() * 100.0 }
            StockBuyLotRow(
                order = order,
                currentPrice = currentPrice,
                estimatedReturnPercent = returnPercent,
                soldQuantity = soldQuantity,
                realizedAverageSellPrice = realizedAverageSellPrice,
                realizedProfit = realizedProfit,
                realizedReturnPercent = realizedReturnPercent,
            )
        }
    }

    suspend fun calculateStockRebalance(): List<StockRebalanceLine> = withContext(Dispatchers.IO) {
        val targets = habitDao.getEnabledStockTargetAllocations()
        require(targets.isNotEmpty()) { "목표 비중을 먼저 등록해 주세요." }
        require(targets.sumOf(StockTargetAllocationEntity::targetPercent) <= 100.0001) { "목표 비중 합계가 100%를 초과합니다." }
        val (config, accessToken) = getKisConfigAndAccessToken()
        val market = currentStockMarket()
        val balances = withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
            kisDomesticStockClient.getBalance(retryConfig, retryToken, market)
        }
        val managedCodes = targets.map(StockTargetAllocationEntity::productCode).toSet()
        val balanceMap = balances.associateBy(KisBalanceStock::productCode)
        val prices = managedCodes.associateWith { code ->
            balanceMap[code]?.currentPrice?.toLongOrNull()?.takeIf { it > 0L }
                ?: withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
                    kisDomesticStockClient.getCurrentPrice(retryConfig, retryToken, code, market)
                }.currentPrice.toLongOrNull()
                ?: throw IllegalStateException("현재가를 확인하지 못했습니다. (종목=$code)")
        }
        val totalValue = balances.filter { it.productCode in managedCodes }.sumOf { balance ->
            (balance.quantity.toLongOrNull() ?: 0L) * prices.getValue(balance.productCode)
        }
        require(totalValue > 0L) { "목표로 등록한 종목의 보유 평가액이 없어 리밸런싱을 계산할 수 없습니다." }
        targets.map { target ->
            val price = prices.getValue(target.productCode)
            val currentQuantity = balanceMap[target.productCode]?.quantity?.toLongOrNull() ?: 0L
            val currentValue = currentQuantity * price
            val currentPercent = currentValue.toDouble() / totalValue.toDouble() * 100.0
            val targetQuantity = floor((totalValue * target.targetPercent / 100.0) / price.toDouble()).toLong()
            val difference = targetQuantity - currentQuantity
            StockRebalanceLine(
                productCode = target.productCode,
                productName = target.productName,
                targetPercent = target.targetPercent,
                currentPercent = currentPercent,
                currentQuantity = currentQuantity,
                targetQuantity = targetQuantity,
                orderSide = when {
                    difference > 0L -> KisOrderSide.BUY
                    difference < 0L -> KisOrderSide.SELL
                    else -> null
                },
                orderQuantity = abs(difference),
                referencePrice = price,
            )
        }
    }

    suspend fun executeStockRebalanceLine(
        line: StockRebalanceLine,
        confirmedQuote: KisCurrentPrice? = null,
    ): StockOrderEntity {
        val side = line.orderSide ?: throw IllegalArgumentException("주문이 필요하지 않은 리밸런싱 항목입니다.")
        require(line.orderQuantity > 0L) { "리밸런싱 주문 수량이 없습니다." }
        val sellQuote = if (side == KisOrderSide.SELL) {
            confirmedQuote ?: getKisCurrentStockQuote(line.productCode)
        } else {
            null
        }
        require(sellQuote == null || sellQuote.productCode == line.productCode) {
            "리밸런싱 종목과 현재가 조회 종목이 일치하지 않습니다. (종목=${line.productCode})"
        }
        val orderPrice = sellQuote?.currentPrice?.toLongOrNull() ?: line.referencePrice
        require(orderPrice > 0L) { "리밸런싱 주문 가격을 확인하지 못했습니다. (종목=${line.productCode})" }
        return placeKisCashOrder(
            draft = KisCashOrderDraft(
                side = side,
                productCode = line.productCode,
                orderDivisionCode = stockLimitOrderCode,
                orderQuantity = line.orderQuantity.toString(),
                orderUnitPrice = orderPrice.toString(),
                exchangeIdDivisionCode = sellQuote?.market?.orderExchangeCode
                    ?: currentStockMarket().orderExchangeCode,
                sellType = "01",
                conditionPrice = "",
            ),
            productName = line.productName,
            source = StockOrderSource.REBALANCE,
            verifiedCurrentPrice = sellQuote?.currentPrice?.toLongOrNull(),
            verifiedQuoteUnit = sellQuote?.quoteUnit,
        )
    }

    fun calculateStockJournalAnalysis(orders: List<StockOrderEntity>): StockJournalAnalysis {
        val buys = orders.filter { it.side == KisOrderSide.BUY.name && it.filledQuantity > 0L }
        val sells = orders.filter { it.side == KisOrderSide.SELL.name && it.filledQuantity > 0L }
        val analyzedSells = sells.filter {
            it.estimatedRealizedProfit != null && it.appliedFilledQuantity == it.filledQuantity
        }
        val profitable = analyzedSells.count { (it.estimatedRealizedProfit ?: 0L) > 0L }
        val sourceCounts = orders.filter { it.filledQuantity > 0L }
            .mapNotNull { order -> StockOrderSource.values().firstOrNull { it.name == order.source } }
            .groupingBy { it }
            .eachCount()
        return StockJournalAnalysis(
            filledBuyCount = buys.size,
            filledSellCount = sells.size,
            realizedTradeCount = analyzedSells.size,
            profitableTradeCount = profitable,
            estimatedRealizedProfit = analyzedSells.sumOf { it.estimatedRealizedProfit ?: 0L },
            winRatePercent = if (analyzedSells.isNotEmpty()) {
                profitable.toDouble() / analyzedSells.size.toDouble() * 100.0
            } else {
                null
            },
            sourceCounts = sourceCounts,
        )
    }

    suspend fun issueKisRealtimeApprovalKey(): String = withContext(Dispatchers.IO) {
        val entity = habitDao.getKisApiConfig(KisEnvironment.REAL.apiValue)
            ?: throw IllegalStateException("KIS 설정을 먼저 저장해 주세요.")
        kisDomesticStockClient.issueWebSocketApprovalKey(entity.toKisApiConfig(kisConfigCipher))
    }

    suspend fun prepareStockRealtimeMonitoring(
        market: KisStockMarket,
    ): StockRealtimeMonitoringSnapshot = withContext(Dispatchers.IO) {
        stockAutomationMutex.withLock {
            val notices = mutableListOf<StockAutomationNotice>()
            var safety = getStockSafetyConfig()
            if (!safety.monitoringEnabled) {
                return@withLock StockRealtimeMonitoringSnapshot(
                    positions = emptyList(),
                    notices = emptyList(),
                    globalOrderBlocked = false,
                    blockReason = null,
                )
            }
            val wasBlocked = safety.globalOrderBlocked
            safety = refreshCrashGuard(safety)
            if (safety.globalOrderBlocked) {
                if (!wasBlocked) {
                    notices += StockAutomationNotice(
                        title = "급락 안전장치 발동",
                        message = "${safety.blockReason.orEmpty()} 전체 주문을 차단했습니다.",
                    )
                }
                return@withLock StockRealtimeMonitoringSnapshot(
                    positions = emptyList(),
                    notices = notices,
                    globalOrderBlocked = true,
                    blockReason = safety.blockReason,
                )
            }

            val namuhRules = currentAccountRules(StockBroker.NAMUH)
            var kisRules: List<StockExitRuleEntity> = emptyList()
            val balanceMap: Map<String, KisBalanceStock> = try {
                if (habitDao.hasKisApiConfig(KisEnvironment.REAL.apiValue)) {
                    if (habitDao.getUnfinishedStockOrders().any {
                            it.status == StockOrderStatus.SUBMITTED.name ||
                                it.status == StockOrderStatus.PARTIALLY_FILLED.name
                        }) syncStockOrderExecutions()
                    kisRules = currentAccountRules(StockBroker.KIS)
                }
                if (kisRules.isEmpty()) emptyMap() else {
                    val (config, token) = getKisConfigAndAccessToken()
                    withKisAccessTokenRetry(config, token) { current, auth ->
                        kisDomesticStockClient.getBalance(current, auth, market)
                    }.associateBy(KisBalanceStock::productCode)
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                if (namuhRules.isEmpty()) throw error
                Log.w("StockAutomation", "한국투자 계좌 동기화 실패, 나무 감시 유지 cause=${error.javaClass.simpleName}")
                kisRules = emptyList()
                notices += StockAutomationNotice("한국투자증권 감시 보류", "계좌 동기화에 실패해 나무증권 규칙만 확인합니다.")
                emptyMap()
            }
            val rules = kisRules + namuhRules
            if (rules.isEmpty()) {
                return@withLock StockRealtimeMonitoringSnapshot(
                    positions = emptyList(),
                    notices = notices,
                    globalOrderBlocked = false,
                    blockReason = null,
                )
            }
            val positions = rules.groupBy(StockExitRuleEntity::productCode).mapNotNull { (productCode, productRules) ->
                val balance = balanceMap[productCode]
                val canMonitorWithoutHolding = productRules.any {
                    it.reviewBroker == StockBroker.NAMUH || it.ruleType == StockExitRuleType.INTRADAY_RISE.name || it.isPriceBuy
                }
                val holdingQuantity = balance?.quantity?.toLongOrNull()?.coerceAtLeast(0L) ?: 0L
                val averagePrice = balance?.averagePrice?.toDoubleOrNull()?.coerceAtLeast(0.0) ?: 0.0
                if (!canMonitorWithoutHolding && (holdingQuantity <= 0L ||
                        (averagePrice <= 0.0 && productRules.none { it.buyOrderId != null || it.isFixedPriceRule }))) return@mapNotNull null
                StockRealtimePosition(
                    productCode = productCode,
                    productName = balance?.productName ?: productRules.first().productName,
                    holdingQuantity = holdingQuantity,
                    averagePrice = averagePrice,
                    initialPrice = balance?.currentPrice?.toLongOrNull()?.takeIf { it > 0L },
                    ruleIds = productRules.map { it.id }.toSet(),
                )
            }
            StockRealtimeMonitoringSnapshot(
                positions = positions,
                notices = notices,
                globalOrderBlocked = false,
                blockReason = null,
            )
        }
    }

    suspend fun runStockAutomationRealtimeTick(
        position: StockRealtimePosition,
        currentPrice: Long,
        changeRatePercent: Double?,
        market: KisStockMarket,
        ignoredRuleIds: Set<Long>,
        referenceHighPrices: Map<Long, Long>,
        fallbackPrice: Boolean,
    ): StockRealtimeTickResult = withContext(Dispatchers.IO) {
        stockAutomationMutex.withLock {
            val safety = getStockSafetyConfig()
            if (!safety.monitoringEnabled || safety.globalOrderBlocked || currentPrice <= 0L ||
                resolveActiveStockMarket(reviewNow().toLocalTime()) != market) {
                return@withLock StockRealtimeTickResult(emptyList())
            }
            val rules = habitDao.getEnabledStockExitRules(position.productCode).filter { it.id in position.ruleIds }
            if (rules.isEmpty()) return@withLock StockRealtimeTickResult(emptyList())
            val balance = KisBalanceStock(
                productCode = position.productCode,
                productName = position.productName,
                quantity = position.holdingQuantity.toString(),
                averagePrice = position.averagePrice.toString(),
                currentPrice = currentPrice.toString(),
            )
            val result = evaluateStockExitRules(
                safety = safety,
                market = market,
                balance = balance,
                holdingQuantity = position.holdingQuantity,
                averagePrice = position.averagePrice,
                currentPrice = currentPrice,
                changeRatePercent = changeRatePercent,
                rules = rules,
                ignoredRuleIds = ignoredRuleIds,
                referenceHighPrices = referenceHighPrices,
                persistReferenceHighPrices = false,
                fallbackPrice = fallbackPrice,
            )
            StockRealtimeTickResult(
                notices = result.notices,
                triggeredRuleIds = result.triggeredRuleIds,
                referenceHighPrices = result.referenceHighPrices,
            )
        }
    }

    suspend fun persistStockRealtimeHighPrices(referenceHighPrices: Map<Long, Long>) {
        if (referenceHighPrices.isEmpty()) return
        withContext(Dispatchers.IO) {
            stockAutomationMutex.withLock {
                val updates = habitDao.getEnabledStockExitRules().mapNotNull { rule ->
                    if (
                        rule.ruleType != StockExitRuleType.TRAILING_STOP.name ||
                        rule.triggerPrice != null
                    ) {
                        return@mapNotNull null
                    }
                    val high = referenceHighPrices[rule.id] ?: return@mapNotNull null
                    if (high <= (rule.referenceHighPrice ?: 0L)) return@mapNotNull null
                    rule.copy(referenceHighPrice = high, updatedAt = LocalDateTime.now())
                }
                if (updates.isNotEmpty()) {
                    persistChange {
                        database.withTransaction {
                            updates.forEach { rule -> habitDao.updateStockExitRule(rule) }
                        }
                    }
                }
            }
        }
    }

    suspend fun runStockAutomationCycle(broker: StockBroker = StockBroker.KIS): StockAutomationCycleResult = withContext(Dispatchers.IO) {
        stockAutomationMutex.withLock {
            val notices = mutableListOf<StockAutomationNotice>()
            var safety = getStockSafetyConfig()
            if (!safety.monitoringEnabled) {
                return@withLock StockAutomationCycleResult(LocalDateTime.now(), emptyList())
            }
            val marketNow = ZonedDateTime.now(ZoneId.of("Asia/Seoul"))
            val marketDate = marketNow.toLocalDate()
            val marketTime = marketNow.toLocalTime()
            val market = resolveActiveStockMarket(marketTime)
            if (
                marketDate.dayOfWeek in setOf(DayOfWeek.SATURDAY, DayOfWeek.SUNDAY) ||
                market == null
            ) {
                return@withLock StockAutomationCycleResult(
                    checkedAt = marketNow.toLocalDateTime(),
                    notices = emptyList(),
                    skippedReason = "정규장 09:00~15:30 및 NXT 애프터마켓 15:40~20:00 외에는 자동화 규칙을 확인하지 않습니다.",
                )
            }
            if (!isStockMarketOpenDay(marketDate)) {
                return@withLock StockAutomationCycleResult(
                    checkedAt = marketNow.toLocalDateTime(),
                    notices = emptyList(),
                    skippedReason = "휴장일이므로 자동화 규칙을 확인하지 않습니다.",
                )
            }
            if (
                broker == StockBroker.KIS && habitDao.getUnfinishedStockOrders().any {
                    it.status == StockOrderStatus.SUBMITTED.name ||
                        it.status == StockOrderStatus.PARTIALLY_FILLED.name
                }
            ) {
                syncStockOrderExecutions()
            }
            val wasBlocked = safety.globalOrderBlocked
            safety = refreshCrashGuard(safety)
            if (safety.globalOrderBlocked) {
                if (!wasBlocked) {
                    notices += StockAutomationNotice(
                        title = "급락 안전장치 발동",
                        message = "${safety.blockReason.orEmpty()} 전체 주문을 차단했습니다.",
                    )
                }
                return@withLock StockAutomationCycleResult(LocalDateTime.now(), notices)
            }

            val rulesByProduct = currentAccountRules(broker).groupBy(StockExitRuleEntity::productCode)
            if (rulesByProduct.isEmpty()) {
                return@withLock StockAutomationCycleResult(LocalDateTime.now(), emptyList())
            }
            val activeRuleCount = rulesByProduct.values.sumOf { rules -> rules.size }
            var monitoredProductCount = 0
            val balanceMap = if (broker == StockBroker.NAMUH) emptyMap() else {
                val (config, accessToken) = getKisConfigAndAccessToken()
                withKisAccessTokenRetry(config, accessToken) { retryConfig, retryToken ->
                    kisDomesticStockClient.getBalance(retryConfig, retryToken, market)
                }.associateBy(KisBalanceStock::productCode)
            }
            for ((productCode, rules) in rulesByProduct) {
                val storedBalance = balanceMap[productCode]
                val needsQuote = broker == StockBroker.NAMUH || rules.any { it.ruleType == StockExitRuleType.INTRADAY_RISE.name || it.isPriceBuy }
                val holdingQuantity = storedBalance?.quantity?.toLongOrNull()?.coerceAtLeast(0L) ?: 0L
                val averagePrice = storedBalance?.averagePrice?.toDoubleOrNull()?.coerceAtLeast(0.0) ?: 0.0
                if (!needsQuote && (holdingQuantity <= 0L ||
                        (averagePrice <= 0.0 && rules.none { it.buyOrderId != null || it.isFixedPriceRule }))) continue
                var changeRatePercent: Double? = null
                val currentPrice = if (needsQuote || storedBalance?.currentPrice?.toLongOrNull()?.let { it > 0L } != true) {
                    try {
                        if (broker == StockBroker.NAMUH) namuhTrading.quote(productCode, market).price else {
                            val quote = getKisCurrentStockQuote(productCode)
                            check(quote.market == market) { "거래 시간이 변경되었습니다." }
                            changeRatePercent = quote.changeRatePercent
                            quote.currentPrice.toLong()
                        }
                    } catch (cancelled: CancellationException) {
                        throw cancelled
                    } catch (error: Exception) {
                        saveStockAutomationEvent(
                            level = "ERROR",
                            eventType = "PRICE_CHECK_FAILED",
                            productCode = productCode,
                            message = "${storedBalance?.productName ?: rules.first().productName} 현재가 확인에 실패했습니다. ${error.message.orEmpty()}",
                        )
                        continue
                    }
                } else {
                    storedBalance?.currentPrice?.toLongOrNull()?.takeIf { it > 0L } ?: continue
                }
                val balance = storedBalance ?: KisBalanceStock(
                    productCode = productCode,
                    productName = rules.first().productName,
                    quantity = "0",
                    averagePrice = "0",
                    currentPrice = currentPrice.toString(),
                )
                monitoredProductCount += 1
                notices += evaluateStockExitRules(
                    safety = safety,
                    market = market,
                    balance = balance,
                    holdingQuantity = holdingQuantity,
                    averagePrice = averagePrice,
                    currentPrice = currentPrice,
                    changeRatePercent = changeRatePercent,
                    rules = rules,
                    persistReferenceHighPrices = true,
                ).notices
            }
            StockAutomationCycleResult(
                checkedAt = LocalDateTime.now(),
                notices = notices,
                monitoredProductCount = monitoredProductCount,
                activeRuleCount = activeRuleCount,
            )
        }
    }

    private suspend fun currentAccountRules(broker: StockBroker? = null): List<StockExitRuleEntity> {
        val rules = habitDao.getEnabledStockExitRules().filter { broker == null || (it.reviewBroker ?: StockBroker.KIS) == broker }
        val keys = rules.mapNotNull { it.reviewBroker }.distinct().associateWith { stockRuleAccount(it)?.key }
        return rules.filter { rule ->
            rule.reviewBroker == null || (rule.reviewAccount != null && rule.reviewAccount == keys[rule.reviewBroker])
        }
    }

    private suspend fun evaluateStockExitRules(
        safety: StockSafetyConfigEntity,
        market: KisStockMarket,
        balance: KisBalanceStock,
        holdingQuantity: Long,
        averagePrice: Double,
        currentPrice: Long,
        changeRatePercent: Double? = null,
        rules: List<StockExitRuleEntity>,
        ignoredRuleIds: Set<Long> = emptySet(),
        referenceHighPrices: Map<Long, Long> = emptyMap(),
        persistReferenceHighPrices: Boolean,
        fallbackPrice: Boolean = false,
    ): StockRuleEvaluationResult {
        val notices = mutableListOf<StockAutomationNotice>()
        val triggeredRuleIds = mutableSetOf<Long>()
        val updatedReferenceHighPrices = mutableMapOf<Long, Long>()
        var autoOrderSubmitted = false

        // 시세 구독은 공유하지만 나무 규칙에는 한국투자 잔고나 주문 경로를 사용하지 않는다.
        for (rule in rules) {
            if (rule.reviewBroker != StockBroker.NAMUH || rule.id in ignoredRuleIds || !rule.isFixedPriceRule) continue
            val condition = rule.priceCondition() ?: continue
            if (!condition.type.meetsPrice(currentPrice, condition.price)) continue
            triggeredRuleIds += rule.id
            if (rule.reviewAccount == null || rule.reviewAccount != namuhTrading.ruleAccount()?.key) continue
            var submitted = false
            val result = if (!safety.automaticOrderEnabled) "자동 주문 꺼짐 · 주문 없음" else try {
                check(resolveActiveStockMarket(reviewNow().toLocalTime()) == market) { "거래 시간이 변경되었습니다." }
                val receipt = namuhTrading.submitRule(rule, market) { resolveActiveStockMarket(reviewNow().toLocalTime()) == market }
                submitted = true
                "현재가 지정가 주문 접수 · 주문번호 $receipt"
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                Log.e("StockAutomation", "나무 자동 주문 실패 rule=${rule.id} code=${rule.productCode} cause=${error.javaClass.simpleName}")
                "주문 실패 · ${error.message.orEmpty()}"
            }
            val message = "나무증권 · ${rule.productName} (${rule.productCode})\n" +
                "${condition.price}원 ${condition.direction.label} · ${condition.side?.label} ${condition.quantity}주\n$result"
            notices += StockAutomationNotice("[나무증권] 목표가 도달", message, rule.productCode)
            saveStockAutomationEvent(if (result.contains("실패")) "ERROR" else "WARN", "NAMUH_PRICE_TRIGGERED", rule.productCode, message)
            if (submitted) break
        }

        for (storedRule in rules) {
            if (storedRule.reviewBroker == StockBroker.NAMUH) continue
            var rule = storedRule
            val ruleType = StockExitRuleType.values().firstOrNull { it.name == rule.ruleType } ?: continue
            val buyLot = rule.buyOrderId?.let { habitDao.getStockOrderById(it) }
            if (rule.buyOrderId != null && (
                    buyLot == null || buyLot.side != KisOrderSide.BUY.name ||
                        buyLot.productCode != balance.productCode || buyLot.remainingQuantity <= 0L
                )) {
                persistChange { habitDao.updateStockExitRule(rule.copy(enabled = false, updatedAt = LocalDateTime.now())) }
                saveStockAutomationEvent(
                    level = "WARN",
                    eventType = "BUY_LOT_RULE_STOPPED",
                    productCode = balance.productCode,
                    message = "매수 주문 ${rule.buyOrderId} 의 잔여 수량을 확인할 수 없어 자동 매도 규칙 ${rule.id} 을 중지했습니다.",
                )
                continue
            }
            val referencePrice = buyLot?.let { (it.filledAveragePrice ?: it.referencePrice).toDouble() }
                ?: averagePrice
            if (ruleType.isFixedPriceRule) {
                if (!rule.isPriceBuy && holdingQuantity <= 0L) continue
            } else if (ruleType != StockExitRuleType.INTRADAY_RISE && (holdingQuantity <= 0L || referencePrice <= 0.0)) {
                continue
            }
            if (ruleType == StockExitRuleType.TRAILING_STOP && rule.triggerPrice == null) {
                val storedHigh = max(
                    rule.referenceHighPrice ?: currentPrice,
                    referenceHighPrices[rule.id] ?: currentPrice,
                )
                val newHigh = max(storedHigh, currentPrice)
                updatedReferenceHighPrices[rule.id] = newHigh
                if (persistReferenceHighPrices && newHigh != rule.referenceHighPrice) {
                    rule = rule.copy(referenceHighPrice = newHigh, updatedAt = LocalDateTime.now())
                    persistChange { habitDao.updateStockExitRule(rule) }
                } else {
                    rule = rule.copy(referenceHighPrice = newHigh)
                }
            }
            if (rule.id in ignoredRuleIds) continue

            fun returnAt(price: Long) = referencePrice.takeIf { it > 0.0 }?.let { (price - it) / it * 100.0 }
            suspend fun matchesCondition(price: Long, rate: Double?): Boolean {
                return when (ruleType) {
                    StockExitRuleType.PRICE_ABOVE, StockExitRuleType.PRICE_BELOW ->
                        rule.triggerPrice?.let { it > 0L && ruleType.meetsPrice(price, it) } == true
                    StockExitRuleType.STOP_LOSS -> rule.triggerPrice?.let { price <= it }
                        ?: (returnAt(price)?.let { it <= -rule.triggerValue } == true)
                    StockExitRuleType.TAKE_PROFIT -> rule.triggerPrice?.let { price >= it }
                        ?: (returnAt(price)?.let { it >= rule.triggerValue } == true)
                    StockExitRuleType.TRAILING_STOP -> rule.triggerPrice?.let { price <= it } ?: run {
                        val high = rule.referenceHighPrice ?: currentPrice
                        price.toDouble() <= high.toDouble() * (1.0 - rule.triggerValue / 100.0)
                    }
                    StockExitRuleType.TIME_EXIT -> {
                        val oldestBuyDate = habitDao.getOldestOpenStockBuyDate(balance.productCode)
                        oldestBuyDate != null && ChronoUnit.DAYS.between(oldestBuyDate, LocalDate.now()) >= rule.triggerValue.toLong()
                    }
                    StockExitRuleType.INTRADAY_RISE -> rate?.let { it >= rule.triggerValue } == true
                }
            }
            if (!matchesCondition(currentPrice, changeRatePercent)) continue
            val ruleReturnPercent = returnAt(currentPrice)

            triggeredRuleIds += rule.id
            if (ruleType.isFixedPriceRule && (rule.reviewBroker != StockBroker.KIS || rule.reviewAccount == null ||
                    rule.reviewAccount != stockRuleAccount(StockBroker.KIS)?.key)) continue
            val triggerMessage = when (ruleType) {
                StockExitRuleType.PRICE_ABOVE, StockExitRuleType.PRICE_BELOW ->
                    "발동 조건: ${ruleType.label} ${formatStockPrice(requireNotNull(rule.triggerPrice))} · ${rule.plannedQuantity}주"
                StockExitRuleType.STOP_LOSS -> rule.triggerPrice?.let { "발동 조건: ${formatStockPrice(it)} 이하" }
                    ?: "발동 조건: 손절 -${formatStockRuleValue(rule.triggerValue)}% 이하"
                StockExitRuleType.TAKE_PROFIT -> rule.triggerPrice?.let { "발동 조건: ${formatStockPrice(it)} 이상" }
                    ?: "발동 조건: 익절 +${formatStockRuleValue(rule.triggerValue)}% 이상"
                StockExitRuleType.TRAILING_STOP -> rule.triggerPrice?.let { "발동 조건: ${formatStockPrice(it)} 이하" }
                    ?: "발동 조건: 고점 ${formatStockPrice(rule.referenceHighPrice ?: currentPrice)} 대비 -${formatStockRuleValue(rule.triggerValue)}%"
                StockExitRuleType.TIME_EXIT -> "발동 조건: 보유 ${rule.triggerValue.toLong()}일 도달"
                StockExitRuleType.INTRADAY_RISE ->
                    "발동 조건: 전일 종가 대비 +${formatStockRuleValue(rule.triggerValue)}% 이상"
            }
            val action = StockRuleAction.values().firstOrNull { it.name == rule.actionMode }
                ?: StockRuleAction.NOTIFY_ONLY
            var shouldDisableRule = action == StockRuleAction.NOTIFY_ONLY
            val noticeLines = mutableListOf(
                "${balance.productName} (${balance.productCode}) · ${market.stockNotificationLabel()}",
                buildString {
                    append("현재가 ${formatStockPrice(currentPrice)}")
                    changeRatePercent?.let { append(" · 당일 등락률 ${formatStockReturn(it)}") }
                    ruleReturnPercent?.let {
                        append(" · ${if (buyLot == null) "평균가" else "매수 체결가"} ${formatStockPrice(referencePrice.toLong())} · 수익률 ${formatStockReturn(it)}")
                    }
                },
                if (buyLot == null) "보유 ${holdingQuantity}주" else "매수 주문 ${buyLot.orderNumber} · 잔여 ${buyLot.remainingQuantity}주",
                triggerMessage,
            )
            if (action == StockRuleAction.NOTIFY_ONLY) {
                noticeLines += "처리: 알림만 · 주문 없음"
            } else {
                val side = if (action == StockRuleAction.AUTO_BUY) KisOrderSide.BUY else KisOrderSide.SELL
                val orderDivisionCode = if (action == StockRuleAction.AUTO_SELL) {
                    stockLimitOrderCode
                } else {
                    rule.orderDivisionCode
                }
                val orderTypeLabel = if (orderDivisionCode == stockMarketOrderCode) "시장가" else "현재가 지정가"
                if (!safety.automaticOrderEnabled) {
                    noticeLines += "처리: 자동 주문 꺼짐 · ${side.label} 주문 없음"
                } else {
                    val baseDraft = KisCashOrderDraft(
                        side = side,
                        productCode = balance.productCode,
                        orderDivisionCode = orderDivisionCode,
                        orderQuantity = "1",
                        orderUnitPrice = if (orderDivisionCode == stockMarketOrderCode) "0" else currentPrice.toString(),
                        exchangeIdDivisionCode = market.orderExchangeCode,
                        sellType = "01",
                        conditionPrice = "",
                    )
                    runCatching {
                        val confirmedQuote = if (fallbackPrice) getKisCurrentStockQuote(rule.productCode) else null
                        if (confirmedQuote != null) {
                            check(confirmedQuote.market == market &&
                                matchesCondition(confirmedQuote.currentPrice.toLong(), confirmedQuote.changeRatePercent)) {
                                "한국투자증권 현재가로 주문 조건을 확인하지 못했습니다."
                            }
                        }
                        val availability = getStockOrderAvailability(
                            draft = if (confirmedQuote != null && orderDivisionCode == stockLimitOrderCode) {
                                baseDraft.copy(orderUnitPrice = confirmedQuote.currentPrice)
                            } else baseDraft,
                            verifiedCurrentPrice = confirmedQuote?.currentPrice?.toLong() ?: currentPrice,
                            verifiedQuote = confirmedQuote,
                            knownHoldingQuantity = holdingQuantity,
                        )
                        val availableForRule = if (buyLot == null) availability.availableQuantity
                            else minOf(availability.availableQuantity, buyLot.remainingQuantity)
                        val orderQuantity = if (ruleType.isFixedPriceRule) {
                            require(ruleType.meetsPrice(availability.currentPrice, requireNotNull(rule.triggerPrice))) {
                                "주문 직전 현재가가 목표가 조건을 벗어났습니다."
                            }
                            val planned = requireNotNull(rule.plannedQuantity) { "고정 주문 수량이 없습니다." }
                            require(planned > 0L && planned <= availableForRule) {
                                "${side.label} 요청 ${planned}주 · 가능 ${availableForRule}주로 주문하지 않았습니다."
                            }
                            planned
                        } else if (availableForRule > 0L) {
                            floor(availableForRule * rule.sellQuantityPercent / 100.0)
                                .toLong()
                                .coerceAtLeast(1L)
                                .coerceAtMost(availableForRule)
                        } else {
                            0L
                        }
                        require(orderQuantity > 0L) { "${side.label} 가능 수량이 없습니다." }
                        val source = when {
                            rule.isPriceBuy -> StockOrderSource.PRICE_BUY
                            ruleType.isFixedPriceRule -> StockOrderSource.PRICE_SELL
                            action == StockRuleAction.AUTO_BUY -> StockOrderSource.INTRADAY_BUY
                            ruleType == StockExitRuleType.STOP_LOSS -> StockOrderSource.STOP_LOSS
                            ruleType == StockExitRuleType.TAKE_PROFIT -> StockOrderSource.TAKE_PROFIT
                            ruleType == StockExitRuleType.TRAILING_STOP -> StockOrderSource.TRAILING_STOP
                            ruleType == StockExitRuleType.TIME_EXIT -> StockOrderSource.TIME_EXIT
                            else -> StockOrderSource.INTRADAY_SELL
                        }
                        orderQuantity to placeKisCashOrder(
                            draft = baseDraft.copy(
                                orderQuantity = orderQuantity.toString(),
                                orderUnitPrice = if (orderDivisionCode == stockLimitOrderCode) {
                                    availability.currentPrice.toString()
                                } else {
                                    "0"
                                },
                            ),
                            productName = balance.productName,
                            source = source,
                            requireAutomaticEnabled = true,
                            verifiedCurrentPrice = availability.currentPrice,
                            verifiedQuoteUnit = availability.quoteUnit,
                            intendedBuyOrderId = buyLot?.id,
                            priceRule = rule.takeIf { ruleType.isFixedPriceRule },
                        )
                    }.onSuccess { (orderQuantity, order) ->
                        noticeLines += "처리: ${orderTypeLabel} ${orderQuantity}주 ${side.label} 접수 · 주문번호 ${order.orderNumber}"
                        autoOrderSubmitted = true
                        shouldDisableRule = !ruleType.isFixedPriceRule
                    }.onFailure { error ->
                        if (error is CancellationException) throw error
                        noticeLines += "처리: ${orderTypeLabel} ${side.label} 실패 · ${error.message.orEmpty()}"
                    }
                }
            }
            val noticeMessage = noticeLines.joinToString("\n")
            notices += StockAutomationNotice(
                title = "[한국투자증권] ${balance.productName} ${ruleType.label} 조건 충족",
                message = noticeMessage,
                productCode = balance.productCode,
            )
            saveStockAutomationEvent(
                level = if (noticeMessage.contains("실패")) "ERROR" else "WARN",
                eventType = "EXIT_RULE_TRIGGERED",
                productCode = balance.productCode,
                message = noticeMessage,
            )
            if (shouldDisableRule) {
                persistChange {
                    habitDao.updateStockExitRule(
                        rule.copy(
                            enabled = false,
                            lastTriggeredAt = LocalDateTime.now(),
                            updatedAt = LocalDateTime.now(),
                        ),
                    )
                }
            }
            if (autoOrderSubmitted) break
        }
        return StockRuleEvaluationResult(
            notices = notices,
            triggeredRuleIds = triggeredRuleIds,
            referenceHighPrices = updatedReferenceHighPrices,
        )
    }

    private data class StockRuleEvaluationResult(
        val notices: List<StockAutomationNotice>,
        val triggeredRuleIds: Set<Long>,
        val referenceHighPrices: Map<Long, Long>,
    )

    private fun resolveActiveStockMarket(time: LocalTime): KisStockMarket? = when {
        time >= regularMarketOpenTime && time < regularMarketCloseTime -> KisStockMarket.UNIFIED
        time >= nxtAfterMarketOpenTime && time < nxtAfterMarketCloseTime -> KisStockMarket.NXT
        else -> null
    }

    fun getCurrentStockOrderExchangeCode(): String = currentStockMarket().orderExchangeCode

    private fun currentStockMarket(): KisStockMarket {
        val marketTime = ZonedDateTime.now(ZoneId.of("Asia/Seoul")).toLocalTime()
        return resolveActiveStockMarket(marketTime) ?: KisStockMarket.KRX
    }

    private fun requireValidLimitOrderPrice(
        productCode: String,
        requestedPrice: Long,
        currentPrice: Long,
        quoteUnit: Long,
        quoteUnitPolicy: KisQuoteUnitPolicy?,
    ) {
        require(quoteUnit > 0L) { "호가 단위를 확인하지 못했습니다. (종목=$productCode)" }
        val requiredQuoteUnit = when {
            requestedPrice == currentPrice -> quoteUnit
            quoteUnitPolicy == KisQuoteUnitPolicy.STOCK -> stockQuoteUnit(requestedPrice)
            quoteUnitPolicy == KisQuoteUnitPolicy.ETF_ETN -> etfEtnQuoteUnit(requestedPrice)
            else -> {
                val stockQuoteUnit = stockQuoteUnit(requestedPrice)
                val etfEtnQuoteUnit = etfEtnQuoteUnit(requestedPrice)
                require(stockQuoteUnit == etfEtnQuoteUnit) {
                    "종목 유형별 호가 단위를 확인하지 못했습니다. 현재가로 다시 입력해 주세요. " +
                        "(종목=$productCode, 지정가=${requestedPrice}원)"
                }
                stockQuoteUnit
            }
        }
        require(requestedPrice % requiredQuoteUnit == 0L) {
            "지정가가 호가 단위에 맞지 않습니다. " +
                "(종목=$productCode, 지정가=${requestedPrice}원, 호가단위=${requiredQuoteUnit}원)"
        }
    }

    private fun stockQuoteUnit(price: Long): Long = when {
        price < 2_000L -> 1L
        price < 5_000L -> 5L
        price < 20_000L -> 10L
        price < 50_000L -> 50L
        price < 200_000L -> 100L
        price < 500_000L -> 500L
        else -> 1_000L
    }

    private fun etfEtnQuoteUnit(price: Long): Long = if (price < 2_000L) 1L else 5L

    private fun KisStockMarket.stockNotificationLabel(): String = when (this) {
        KisStockMarket.KRX -> "KRX"
        KisStockMarket.NXT -> "NXT 애프터마켓"
        KisStockMarket.UNIFIED -> "KRX·NXT 통합장"
    }

    private fun formatStockPrice(price: Long): String = "%,d원".format(price)

    private fun formatStockReturn(returnPercent: Double): String = "%+.2f%%".format(returnPercent)

    private fun formatStockRuleValue(value: Double): String = "%.2f".format(value).trimEnd('0').trimEnd('.')

    private fun isStockOrderBlocked(
        safety: StockSafetyConfigEntity,
        isEmergencyLiquidation: Boolean,
    ): Boolean = safety.globalOrderBlocked &&
        !(isEmergencyLiquidation && safety.isCrashGuardOrderBlock())

    private suspend fun refreshCrashGuard(safety: StockSafetyConfigEntity): StockSafetyConfigEntity {
        if (safety.globalOrderBlocked || !safety.crashGuardEnabled) return safety
        val benchmarkCode = requireNotNull(safety.crashBenchmarkCode) { "급락 감시 지수가 없습니다." }
        val basis = StockReviewBasis.values().single { it.indexCode == benchmarkCode }
        val threshold = requireNotNull(safety.crashThresholdPercent?.takeIf { it.isFinite() && it > 0 }) {
            "급락 차단 기준을 확인해 주세요."
        }
        val index = try {
            stockMonitoringQuote(ReviewQuoteKey(basis, benchmarkCode)) {
                it.isConfirmedIndex(reviewNow()) && it.changeRatePercent != null
            }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            throw IllegalStateException("${basis.label} 급락 여부를 확인하지 못해 주문을 보류합니다.", error)
        }
        val rate = requireNotNull(index.changeRatePercent)
        if (rate > -threshold) return safety
        val reason = "$STOCK_CRASH_GUARD_BLOCK_PREFIX ${basis.label} 전일 대비 ${"%.2f".format(rate)}%로 급락 기준 -${threshold}% 도달 (${index.source})"
        val blocked = persistChange {
            database.withTransaction {
                val current = requireNotNull(habitDao.getStockSafetyConfig())
                if (current.globalOrderBlocked) return@withTransaction current
                check(current == safety) { "급락 확인 중 안전 설정이 변경되었습니다." }
                current.copy(globalOrderBlocked = true, blockReason = reason, updatedAt = LocalDateTime.now())
                    .also { habitDao.upsertStockSafetyConfig(it) }
            }
        }
        if (blocked.blockReason != reason) return blocked
        saveStockAutomationEvent(
            level = "WARN",
            eventType = "CRASH_GUARD_TRIGGERED",
            message = "$reason. 전체 주문을 차단했습니다.",
        )
        return blocked
    }

    private suspend fun applyStockExecutionInTransaction(
        order: StockOrderEntity,
        filledQuantity: Long,
        filledAveragePrice: Long?,
        canceledQuantity: Long,
        rejectedQuantity: Long,
        isCanceled: Boolean,
    ) {
        val normalizedFilledQuantity = filledQuantity
            .coerceAtLeast(order.filledQuantity)
            .coerceAtMost(order.requestedQuantity)
        val status = when {
            rejectedQuantity > 0L && normalizedFilledQuantity == 0L -> StockOrderStatus.REJECTED
            isCanceled || canceledQuantity > 0L -> StockOrderStatus.CANCELED
            normalizedFilledQuantity == 0L -> StockOrderStatus.SUBMITTED
            normalizedFilledQuantity < order.requestedQuantity -> StockOrderStatus.PARTIALLY_FILLED
            else -> StockOrderStatus.FILLED
        }
        val effectiveFilledAveragePrice = filledAveragePrice ?: order.filledAveragePrice
        if (order.side == KisOrderSide.BUY.name) {
            val alreadyAllocatedQuantity =
                (order.filledQuantity - order.remainingQuantity).coerceAtLeast(0L)
            habitDao.updateStockOrder(
                order.copy(
                    status = status.name,
                    filledQuantity = normalizedFilledQuantity,
                    filledAveragePrice = effectiveFilledAveragePrice,
                    remainingQuantity =
                        (normalizedFilledQuantity - alreadyAllocatedQuantity).coerceAtLeast(0L),
                    updatedAt = LocalDateTime.now(),
                ),
            )
            return
        }

        var appliedQuantity = order.appliedFilledQuantity.coerceAtMost(normalizedFilledQuantity)
        var realizedProfit = order.estimatedRealizedProfit
        val isFinalExecution = status == StockOrderStatus.FILLED ||
            status == StockOrderStatus.CANCELED ||
            status == StockOrderStatus.REJECTED
        val intendedBuyOrder = if (isFinalExecution) {
            order.intendedBuyOrderId?.let { habitDao.getStockOrderById(it) }
        } else {
            null
        }
        if (
            intendedBuyOrder != null &&
            intendedBuyOrder.side == KisOrderSide.BUY.name &&
            intendedBuyOrder.productCode == order.productCode
        ) {
            val quantityToAllocate = minOf(
                (normalizedFilledQuantity - appliedQuantity).coerceAtLeast(0L),
                intendedBuyOrder.remainingQuantity,
            )
            val buyPrice = intendedBuyOrder.filledAveragePrice ?: intendedBuyOrder.referencePrice
            val sellPrice = effectiveFilledAveragePrice ?: order.referencePrice
            if (quantityToAllocate > 0L && buyPrice > 0L && sellPrice > 0L) {
                val profitToAdd = Math.multiplyExact(sellPrice - buyPrice, quantityToAllocate)
                habitDao.insertStockSellAllocation(
                    StockSellAllocationEntity(
                        sellOrderId = order.id,
                        buyOrderId = intendedBuyOrder.id,
                        quantity = quantityToAllocate,
                        buyUnitPrice = buyPrice,
                        sellUnitPrice = sellPrice,
                        realizedProfit = profitToAdd,
                    ),
                )
                habitDao.updateStockOrder(
                    intendedBuyOrder.copy(
                        remainingQuantity = intendedBuyOrder.remainingQuantity - quantityToAllocate,
                        updatedAt = LocalDateTime.now(),
                    ),
                )
                appliedQuantity += quantityToAllocate
                realizedProfit = Math.addExact(realizedProfit ?: 0L, profitToAdd)
            }
        }

        habitDao.updateStockOrder(
            order.copy(
                status = status.name,
                filledQuantity = normalizedFilledQuantity,
                appliedFilledQuantity = appliedQuantity,
                filledAveragePrice = effectiveFilledAveragePrice,
                estimatedRealizedProfit = realizedProfit,
                updatedAt = LocalDateTime.now(),
            ),
        )
    }

    private suspend fun saveStockAutomationEvent(
        level: String,
        eventType: String,
        productCode: String? = null,
        message: String,
    ) {
        persistChange {
            habitDao.insertStockAutomationEvent(
                StockAutomationEventEntity(
                    level = level,
                    eventType = eventType,
                    productCode = productCode,
                    message = message.take(500),
                    createdAt = LocalDateTime.now(),
                ),
            )
        }
    }

    private fun readKisMarketCapCache(date: LocalDate): List<KisMarketCapStock> {
        if (kisMarketCapPrefs.getString(kisMarketCapCacheDateKey, null) != date.toString()) return emptyList()
        val rawItems = kisMarketCapPrefs.getString(kisMarketCapCacheItemsKey, null) ?: return emptyList()
        val items = runCatching { JSONArray(rawItems) }.getOrNull() ?: return emptyList()
        return buildList {
            for (index in 0 until items.length()) {
                val item = items.optJSONObject(index) ?: continue
                val rank = item.optInt("rank").takeIf { it > 0 } ?: continue
                val productCode = item.optString("productCode")
                val productName = item.optString("productName")
                if (productCode.isNotBlank() && productName.isNotBlank()) {
                    add(KisMarketCapStock(rank, productCode, productName))
                }
            }
        }
    }

    private fun saveKisMarketCapCache(date: LocalDate, stocks: List<KisMarketCapStock>) {
        val items = JSONArray()
        stocks.forEach { stock ->
            items.put(
                JSONObject()
                    .put("rank", stock.rank)
                    .put("productCode", stock.productCode)
                    .put("productName", stock.productName),
            )
        }
        kisMarketCapPrefs.edit()
            .putString(kisMarketCapCacheDateKey, date.toString())
            .putString(kisMarketCapCacheItemsKey, items.toString())
            .apply()
    }

    private suspend fun getKisConfigAndAccessToken(): Pair<KisApiConfig, String> = kisAccessTokenMutex.withLock {
        val environment = KisEnvironment.REAL
        val entity = habitDao.getKisApiConfig(environment.apiValue)
            ?: throw IllegalStateException("KIS 설정을 먼저 저장해 주세요.")
        val config = entity.toKisApiConfig(kisConfigCipher)
        val cachedToken = entity.encryptedAccessToken
            ?.takeIf { entity.accessTokenExpiredAt?.isAfter(LocalDateTime.now().plusMinutes(5)) == true }
            ?.let(kisConfigCipher::decrypt)
        val accessToken = cachedToken ?: kisDomesticStockClient.issueAccessToken(config).also { token ->
            habitDao.updateKisAccessToken(
                environment = environment.apiValue,
                encryptedAccessToken = kisConfigCipher.encrypt(token.value),
                accessTokenExpiredAt = token.expiresAt,
                updatedAt = LocalDateTime.now(),
            )
        }.value
        config to accessToken
    }

    private suspend fun <T> withKisAccessTokenRetry(
        config: KisApiConfig,
        accessToken: String,
        request: (KisApiConfig, String) -> T,
    ): T = try {
        request(config, accessToken)
    } catch (error: Exception) {
        if (!kisDomesticStockClient.isAccessTokenError(error)) throw error
        val (refreshedConfig, refreshedToken) = refreshKisConfigAndAccessToken(accessToken)
        request(refreshedConfig, refreshedToken)
    }

    private suspend fun refreshKisConfigAndAccessToken(failedAccessToken: String): Pair<KisApiConfig, String> =
        kisAccessTokenMutex.withLock {
            val environment = KisEnvironment.REAL
            val entity = habitDao.getKisApiConfig(environment.apiValue)
                ?: throw IllegalStateException("KIS 설정을 먼저 저장해 주세요.")
            val config = entity.toKisApiConfig(kisConfigCipher)
            val storedToken = entity.encryptedAccessToken
                ?.let(kisConfigCipher::decrypt)
                ?.takeIf(String::isNotBlank)
            if (
                storedToken != null &&
                storedToken != failedAccessToken &&
                entity.accessTokenExpiredAt?.isAfter(LocalDateTime.now().plusMinutes(5)) == true
            ) {
                return@withLock config to storedToken
            }
            val token = kisDomesticStockClient.issueAccessToken(config)
            habitDao.updateKisAccessToken(
                environment = environment.apiValue,
                encryptedAccessToken = kisConfigCipher.encrypt(token.value),
                accessTokenExpiredAt = token.expiresAt,
                updatedAt = LocalDateTime.now(),
            )
            config to token.value
        }

    suspend fun getVocabularyWord(wordId: Long): VocabularyWordEntity? =
        habitDao.getVocabularyWordById(wordId)

    suspend fun getAllVocabularyWords(): List<VocabularyWordEntity> =
        habitDao.getAllVocabularyWords()

    suspend fun searchDiaries(query: String, limit: Int = 20): List<DiarySearchRow> =
        habitDao.searchDiaries(query.trim(), limit)

    suspend fun getRecordDetails(recordDate: LocalDate): List<RecordDetailRow> =
        dailyRecords.getDetails(recordDate)

    fun observeRecordDetails(recordDate: LocalDate): Flow<List<RecordDetailRow>> =
        dailyRecords.observeDetails(recordDate)

    suspend fun getLatestLottoRoundNo(): Int? =
        habitDao.getLatestLottoRoundNo()

    suspend fun getAllLottoHistory(): List<List<Int>> {
        return getLottoGenerationSnapshot().history
    }

    suspend fun getLottoGenerationSnapshot(forBalancedGeneration: Boolean = false, mode: com.habittracker.data.lotto.LottoGenerationMode = com.habittracker.data.lotto.LottoGenerationMode.BASIC): LottoGenerationSnapshot {
        val draws = habitDao.getAllLottoDrawsDesc()
        require(draws.isNotEmpty()) { "번호 생성을 위한 로또 당첨 이력이 없습니다." }
        val gapIndex = draws.zipWithNext().indexOfFirst { (newer, older) ->
            newer.roundNo - older.roundNo != 1
        }
        if (gapIndex >= 0) {
            val newer = draws[gapIndex]
            val older = draws[gapIndex + 1]
            val oldestBundledRoundNo = LottoSeedData.draws.minOfOrNull { draw -> draw.roundNo }
            require(oldestBundledRoundNo != null && newer.roundNo <= oldestBundledRoundNo) {
                "${older.roundNo + 1}회차부터 ${newer.roundNo - 1}회차까지 추첨 데이터가 누락되었습니다. 누락 회차를 먼저 저장해 주세요."
            }
        }
        val analysisDraws = if (gapIndex < 0) draws else draws.take(gapIndex + 1)
        val input = analysisDraws.joinToString("|") { draw ->
            "${draw.roundNo}:${draw.numbers().joinToString(",")}:${draw.bonusNumber}"
        }
        val approved = if (forBalancedGeneration && mode == com.habittracker.data.lotto.LottoGenerationMode.BASIC) lottoExperiments.approvedSetting() else null
        val adaptiveRecord = if (forBalancedGeneration && mode == com.habittracker.data.lotto.LottoGenerationMode.PRECISE) adaptiveSettings.setting(LotteryProduct.LOTTO_645) else null
        val adaptive = adaptiveRecord?.get("after")?.let(com.habittracker.data.lotto.LottoDesignRecordJson::decimal)
        val config = if (adaptive != null) JSONObject(com.habittracker.data.lotto.LotteryAdaptiveSettings.configurationFor(LotteryProduct.LOTTO_645, adaptive))
            .put("adaptivePolicy", requireNotNull(adaptiveRecord).getValue("policy"))
            .put("adaptiveRecordHash", requireNotNull(adaptiveRecord).getValue("recordHash")).toString() else approved?.let { setting ->
            if (setting.approval == null) setting.configJson else JSONObject(setting.configJson)
                .put("operatingApproval", JSONObject(com.habittracker.data.lotto.LottoDesignRecordJson.encode(setting.approval))).toString()
        } ?: LottoNumberGenerator.configurationSnapshot()
        val patternModel = if (mode == com.habittracker.data.lotto.LottoGenerationMode.PRECISE)
            patternEvolution.model(LotteryProduct.LOTTO_645) else com.habittracker.data.lotto.LotteryPatternModel()
        val history = analysisDraws.map(LottoDrawEntity::numbers)
        val middleGapNumbers = if (mode == com.habittracker.data.lotto.LottoGenerationMode.PRECISE)
            com.habittracker.data.lotto.MiddleFrequencyGapComparison.lottoNumbers(history, analysisDraws.first().roundNo) else null
        return LottoGenerationSnapshot(
            history = history,
            historyThroughRound = analysisDraws.first().roundNo,
            inputDataHash = MessageDigest.getInstance("SHA-256").digest(input.toByteArray(Charsets.UTF_8))
                .joinToString("") { byte -> "%02x".format(byte) },
            configJson = if (mode == com.habittracker.data.lotto.LottoGenerationMode.PRECISE)
                JSONObject(config).put("patternModel", JSONObject(patternModel.json()))
                    .put("candidatePipelineId", com.habittracker.data.lotto.LotteryCandidateArchive.IMPLEMENTATION)
                    .put("fiveGameSelection", com.habittracker.data.lotto.LottoBatchCoverage.POLICY)
                    .apply {
                        if (middleGapNumbers != null) {
                            put("gapBatchPolicy", com.habittracker.data.lotto.MiddleFrequencyGapComparison.LOTTO_BATCH_POLICY)
                            put("middleGapScoring", com.habittracker.data.lotto.MiddleFrequencyGapComparison.POLICY)
                            put("middleGapNumbers", org.json.JSONArray(middleGapNumbers.toList()))
                        }
                    }
                    .put("effectiveRankingWeights", org.json.JSONArray(LottoNumberGenerator.rankingWeights(
                        if (forBalancedGeneration) "BALANCED" else "DIVERSIFIED", patternModel))).toString() else config,
            balancedRecentPriorDraws = adaptive ?: approved?.priorDraws ?: 32.0,
            patternModel = patternModel,
            middleGapNumbers = middleGapNumbers,
        )
    }

    suspend fun syncBundledLottoDraws(): Boolean {
        val seedRoundNos = LottoSeedData.draws.map { it.roundNo }
        val existingDraws = habitDao.getLottoDrawsByRoundNos(seedRoundNos)
            .associateBy(LottoDrawEntity::roundNo)
        val missingDraws = LottoSeedData.draws
            .filterNot { seed -> seed.roundNo in existingDraws }
            .map { seed ->
                LottoDrawEntity.from(
                    roundNo = seed.roundNo,
                    numbers = seed.numbers,
                    bonusNumber = seed.bonusNumber,
                    dataSource = lottoDrawSourceSeed,
                )
            }
        val supplementedDraws = LottoSeedData.draws.mapNotNull { seed ->
            val existing = existingDraws[seed.roundNo] ?: return@mapNotNull null
            val seedBonusNumber = seed.bonusNumber ?: return@mapNotNull null
            if (
                existing.dataSource == lottoDrawSourceManual ||
                existing.bonusNumber != null ||
                existing.numbers() != seed.numbers.sorted()
            ) {
                return@mapNotNull null
            }
            existing.copy(
                bonusNumber = seedBonusNumber,
                dataSource = lottoDrawSourceSeed,
            )
        }
        if (missingDraws.isEmpty() && supplementedDraws.isEmpty()) return false
        persistChange {
            database.withTransaction {
                if (missingDraws.isNotEmpty()) {
                    habitDao.insertLottoDraws(missingDraws)
                }
                supplementedDraws.forEach { draw ->
                    habitDao.upsertLottoDraw(draw)
                }
            }
        }
        return true
    }

    suspend fun ensureLottoWinningStatsInitialized(force: Boolean = false) {
        val statVersion = lottoPrefs.getInt(lottoStatVersionKey, 0)
        if (!force && statVersion >= currentLottoStatVersion) return
        persistChange {
            database.withTransaction {
                recalculateAllLottoWinningStats()
            }
        }
        lottoPrefs.edit().putInt(lottoStatVersionKey, currentLottoStatVersion).apply()
    }

    suspend fun saveLottoDraw(
        roundNo: Int?,
        numbers: List<Int>,
        bonusNumber: Int?,
        sourceReference: String? = null,
        sourceContentHash: String? = null,
    ): Int {
        require(roundNo != null && roundNo > 0) { "회차 번호를 입력해 주세요." }
        require(numbers.size == 6) { "번호 6개를 모두 입력해 주세요." }
        require(bonusNumber != null) { "보너스 번호를 입력해 주세요." }
        val safeRoundNo = roundNo

        val sanitizedNumbers = numbers.map { number ->
            require(number in 1..45) { "번호는 1부터 45 사이여야 합니다." }
            number
        }.sorted()

        require(sanitizedNumbers.distinct().size == 6) { "번호는 중복 없이 입력해 주세요." }

        val sanitizedBonusNumber = bonusNumber.also { number ->
            require(number in 1..45) { "보너스 번호는 1부터 45 사이여야 합니다." }
            require(number !in sanitizedNumbers) { "보너스 번호는 당첨 번호와 중복될 수 없습니다." }
        }
        val sanitizedSourceReference = sourceReference?.trim()?.takeIf(String::isNotEmpty)
        val sanitizedSourceContentHash = sourceContentHash?.trim()?.takeIf(String::isNotEmpty)
        require((sanitizedSourceReference == null) == (sanitizedSourceContentHash == null)) {
            "공식 데이터 출처와 원본 해시값을 함께 입력해 주세요."
        }
        require(
            sanitizedSourceContentHash == null ||
                sanitizedSourceContentHash.matches(Regex("[0-9a-fA-F]{64}")),
        ) {
            "공식 데이터 원본 해시값은 SHA-256 형식이어야 합니다."
        }
        val dataSource = if (sanitizedSourceReference != null) {
            lottoDrawSourceOfficial
        } else {
            lottoDrawSourceManual
        }
        val newDraw = LottoDrawEntity.from(
            roundNo = safeRoundNo,
            numbers = sanitizedNumbers,
            bonusNumber = sanitizedBonusNumber,
            dataSource = dataSource,
            sourceReference = sanitizedSourceReference,
            sourceContentHash = sanitizedSourceContentHash,
        )

        return persistChange {
            database.withTransaction {
                val existingDraw = habitDao.getLottoDrawByRoundNo(safeRoundNo)
                val latestRoundNo = habitDao.getLatestLottoRoundNo()
                if (existingDraw == null && latestRoundNo != null) {
                    require(safeRoundNo <= latestRoundNo + 1) {
                        "${latestRoundNo + 1}회차부터 순서대로 저장해 주세요."
                    }
                }

                val drawToSave = if (existingDraw == null) {
                    newDraw
                } else {
                    require(existingDraw.numbers() == newDraw.numbers()) {
                        "${safeRoundNo}회차 추첨 번호가 이미 저장되어 있어 덮어쓸 수 없습니다."
                    }
                    require(existingDraw.bonusNumber == null || existingDraw.bonusNumber == sanitizedBonusNumber) {
                        "${safeRoundNo}회차 보너스 번호가 이미 저장되어 있어 덮어쓸 수 없습니다."
                    }
                    existingDraw.copy(
                        bonusNumber = sanitizedBonusNumber,
                        dataSource = when {
                            existingDraw.dataSource == lottoDrawSourceSeed -> existingDraw.dataSource
                            existingDraw.dataSource == lottoDrawSourceOfficial &&
                                sanitizedSourceReference == null -> existingDraw.dataSource
                            else -> dataSource
                        },
                        sourceReference = sanitizedSourceReference ?: existingDraw.sourceReference,
                        sourceContentHash = sanitizedSourceContentHash ?: existingDraw.sourceContentHash,
                    )
                }

                habitDao.upsertLottoDraw(drawToSave)
                updateLottoWinningStatsForRound(roundNo = safeRoundNo, draw = drawToSave)
                registerPurchasedLottoWinning(drawToSave)
            }
            safeRoundNo
        }.also { enqueueLotteryImprovement(LotteryProduct.LOTTO_645) }
    }

    suspend fun saveLottoTicket(numbers: List<Int>, sourceLabel: String, note: String? = null) {
        require(numbers.size == 6) { "저장할 번호는 6개여야 합니다." }
        val sanitizedNumbers = numbers.map { number ->
            require(number in 1..45) { "번호는 1부터 45 사이여야 합니다." }
            number
        }.sorted()
        require(sanitizedNumbers.distinct().size == 6) { "번호는 중복 없이 저장해 주세요." }
        val sanitizedNote = note?.trim()?.takeIf(String::isNotEmpty)
        persistChange {
            habitDao.insertLottoTicket(
                LottoTicketEntity.from(
                    sourceLabel = sourceLabel,
                    numbers = sanitizedNumbers,
                    note = sanitizedNote,
                    roundNo = sanitizedNote?.let(::extractLottoRoundNo),
                ),
            )
        }
    }

    suspend fun saveLottoPurchase(
        purchaseDate: LocalDate,
        lottoType: String,
        roundNo: Int?,
        amount: Int,
        memo: String?,
    ) {
        val safeType = lottoType.trim().ifEmpty { "로또" }
        require(safeType in listOf("로또", "연금")) { "복권 종류는 로또 또는 연금 중 선택해 주세요." }
        if (safeType == "로또") {
            require(roundNo != null && roundNo > 0) { "구입한 로또 회차를 입력해 주세요." }
        }
        require(amount > 0) { "구입 금액을 입력해 주세요." }
        persistChange {
            habitDao.insertLottoPurchase(
                LottoPurchaseEntity(
                    purchaseDate = purchaseDate,
                    lottoType = safeType,
                    roundNo = roundNo.takeIf { safeType == "로또" },
                    amount = amount,
                    memo = memo?.trim()?.takeIf(String::isNotEmpty),
                ),
            )
        }
    }

    suspend fun savePensionLotteryPurchase(
        purchaseDate: LocalDate,
        purchaseNumber: String,
    ): Int {
        val safePurchaseNumber = purchaseNumber.trim()
        require(safePurchaseNumber.length == 6 && safePurchaseNumber.all(Char::isDigit)) {
            "연금복권 구입 번호는 6자리 숫자로 입력해 주세요."
        }

        val daysUntilNextDraw =
            (DayOfWeek.THURSDAY.value - purchaseDate.dayOfWeek.value + 6) % 7 + 1
        val drawDate = purchaseDate.plusDays(daysUntilNextDraw.toLong())
        require(!drawDate.isBefore(pensionLotteryFirstDrawDate)) {
            "연금복권 720+ 발매 이후의 구입일을 입력해 주세요."
        }
        val roundNo = ChronoUnit.WEEKS.between(pensionLotteryFirstDrawDate, drawDate).toInt() + 1

        persistChange {
            database.withTransaction {
                val sourceGenerationNumberId = habitDao.findPensionLotteryGeneratedNumberId(
                    roundNo = roundNo,
                    winningNumber = safePurchaseNumber,
                )
                insertPensionPurchase(purchaseDate, roundNo, safePurchaseNumber, sourceGenerationNumberId)
                habitDao.getPensionLotteryDraw(roundNo)?.let { registerPurchasedPensionWinning(it, updateExisting = true) }
            }
        }
        return roundNo
    }

    internal suspend fun confirmPensionPurchases(
        numbers: List<PensionLotteryGeneratedNumber>,
        drafts: Map<String, List<PensionLotteryGeneratedNumberEntity>>,
    ): Int {
        val snapshot = requireNotNull(numbers.firstOrNull()?.generationSnapshot) { "구입할 연금번호를 확인해 주세요." }
        val round = snapshot.targetRoundNo
        require(numbers.distinctBy { it.winningNumber }.size == numbers.size && numbers.all {
            val generated = it.generationSnapshot
            generated != null && generated.targetRoundNo == round && generated.inputDataHash == snapshot.inputDataHash &&
                generated.usesAllGroups && it.winningNumber.length == 6 && it.winningNumber.all(Char::isDigit)
        }) { "${round}회 구입 번호와 생성 회차를 확인해 주세요." }

        return persistChange {
            database.withTransaction {
                val purchased = habitDao.getPensionLotteryPurchasesByRound(round).mapNotNull { it.pensionNumber }.toSet()
                val remaining = numbers.filterNot { it.winningNumber in purchased }
                if (remaining.isEmpty()) return@withTransaction 0
                val draws = habitDao.getAllPensionLotteryDraws()
                require(draws.firstOrNull()?.roundNo == snapshot.analysisThroughRound &&
                    pensionGenerationInputHash(draws) == snapshot.inputDataHash) {
                    "${round}회 생성 이후 분석 입력이 변경되었습니다. 번호를 다시 확인해 주세요."
                }
                // 구입일과 관계없이 사용자가 확인한 생성 회차에 연결한다.
                val purchaseDate = lotteryEvaluationNow().toLocalDate()
                for (number in remaining) {
                    val value = number.winningNumber
                    drafts[value]?.let { batch ->
                        insertPensionGeneration(batch, number.replacesSavedNumberId, draws)
                    }
                    val source = habitDao.findPensionLotteryGeneratedNumberId(round, value)
                        ?.let { habitDao.getPensionLotteryGeneratedNumber(it) }
                    require(source != null && !source.isHidden && source.generationSeed == number.generationSeed &&
                        source.inputDataHash == snapshot.inputDataHash && source.generationConfigJson == number.generationSnapshot?.configJson) {
                        "${round}회 저장 번호가 변경되었습니다. 구입할 번호를 다시 확인해 주세요."
                    }
                    insertPensionPurchase(purchaseDate, round, value, source.id)
                }
                remaining.size
            }
        }
    }

    private suspend fun insertPensionPurchase(date: LocalDate, round: Int, number: String, sourceId: Long?) {
        habitDao.insertLottoPurchase(
            LottoPurchaseEntity(
                purchaseDate = date,
                lottoType = "연금",
                roundNo = round,
                pensionNumber = number,
                sourceGenerationNumberId = sourceId,
                amount = PENSION_SET_PRICE,
            ),
        )
    }

    private suspend fun evaluatePensionLotteryNumbers(draw: PensionLotteryDrawEntity) {
        val bonusNumber = draw.bonusNumber ?: return
        val evaluatedAt = LocalDateTime.now()
        habitDao.getUnevaluatedPensionLotteryNumbers(draw.roundNo).forEach { generated ->
            val savedAt = generated.savedAt ?: return@forEach
            if (!savedAt.isBefore(lotteryEvaluationDeadline(LotteryProduct.PENSION_720, draw.roundNo))) return@forEach
            habitDao.updatePensionLotteryEvaluation(
                id = generated.id,
                evaluatedAt = evaluatedAt,
                matchedSuffixLength = pensionLotteryMatchingSuffixLength(
                    purchaseNumber = generated.winningNumber,
                    winningNumber = draw.winningNumber,
                ),
                positionMatchCount = generated.winningNumber
                    .zip(draw.winningNumber)
                    .count { (generatedDigit, winningDigit) -> generatedDigit == winningDigit },
                isBonusMatch = generated.winningNumber == bonusNumber,
            )
        }
    }

    /** QR의 구매 이력과 실제 게임 번호를 함께 저장해 둘 중 하나만 남는 상태를 막는다. */
    suspend fun importLottoQrPurchase(qrPurchase: LottoQrPurchase): LottoQrImportResult {
        require(qrPurchase.roundNo > 0) { "QR 구입 회차를 확인해 주세요." }
        require(qrPurchase.tickets.size in 1..5) { "QR에는 로또 번호가 1~5게임 포함되어야 합니다." }
        val sourceLabel = lottoQrSource
        val canonicalTickets = qrPurchase.tickets.map { numbers -> numbers.sorted().joinToString(",") }.sorted()
        val confirmedAt = LocalDateTime.now()

        return persistChange {
            database.withTransaction {
                val existingTickets = habitDao.getLottoTicketsBySourceAndRound(sourceLabel, qrPurchase.roundNo)
                val savedSet = existingTickets
                    .groupBy(LottoTicketEntity::setNo)
                    .values
                    .firstOrNull { saved ->
                        saved.map { ticket -> ticket.numbers().sorted().joinToString(",") }.sorted() == canonicalTickets
                    }
                if (savedSet != null) {
                    val hiddenIds = savedSet.filter(LottoTicketEntity::isHidden).map(LottoTicketEntity::id)
                    require(hiddenIds.isNotEmpty()) { "이미 등록한 로또 QR입니다. QR 구입번호 화면에서 확인해 주세요." }
                    val restoredCount = habitDao.restoreHiddenLottoQrTickets(hiddenIds, sourceLabel, qrPurchase.roundNo)
                    Log.i("LotteryEvaluation", "Lotto round=${qrPurchase.roundNo} phase=qr_restore restored=$restoredCount")
                    return@withTransaction LottoQrImportResult(savedSet.size, restoredCount)
                }

                val setNo = (existingTickets.mapNotNull(LottoTicketEntity::setNo).maxOrNull() ?: 0) + 1
                val setNote = buildLottoSetNote(qrPurchase.roundNo, setNo)
                habitDao.insertLottoPurchase(
                    LottoPurchaseEntity(
                        purchaseDate = LocalDate.now(),
                        lottoType = "로또",
                        roundNo = qrPurchase.roundNo,
                        amount = qrPurchase.tickets.size * 1_000,
                        memo = "QR 자동 등록 · ${qrPurchase.tickets.size}게임",
                    ),
                )
                qrPurchase.tickets.forEachIndexed { index, numbers ->
                    val ticket = LottoTicketEntity.from(
                        sourceLabel = sourceLabel,
                        numbers = numbers,
                        note = setNote,
                        roundNo = qrPurchase.roundNo,
                        setNo = setNo,
                        generationVersion = "qr",
                        recommendationRank = index + 1,
                    ).copy(
                        isPurchased = true,
                        purchaseConfirmedAt = confirmedAt,
                    )
                    habitDao.insertLottoTicket(ticket)
                }
                refreshLottoWinningStats(qrPurchase.roundNo, note = null)
                habitDao.getLottoDrawByRoundNo(qrPurchase.roundNo)?.let { registerPurchasedLottoWinning(it, updateExisting = true) }
                LottoQrImportResult(qrPurchase.tickets.size)
            }
        }
    }

    suspend fun deleteLottoPurchase(purchaseId: Long, lottoType: String) {
        persistChange {
            habitDao.deleteLottoPurchaseById(purchaseId, lottoType)
        }
    }

    suspend fun saveLottoWinning(roundNo: Int, amount: Long, memo: String?) {
        saveLottoWinning(roundNo = roundNo, lottoType = "로또", amount = amount, memo = memo)
    }

    suspend fun saveLottoWinning(roundNo: Int, lottoType: String, amount: Long, memo: String?) {
        require(roundNo > 0) { "회차 번호를 입력해 주세요." }
        require(amount > 0L) { "당첨 금액을 입력해 주세요." }
        val safeType = lottoType.trim().ifEmpty { "로또" }
        require(safeType in listOf("로또", "연금")) { "복권 종류는 로또 또는 연금 중 선택해 주세요." }
        persistChange {
            database.withTransaction {
                val alreadyAutomatic = habitDao.getLottoWinningsByRound(roundNo, safeType)
                    .any { it.sourceLabel == LottoWinningEntity.AUTO_RESULT_SOURCE }
                val annuityReceipt = alreadyAutomatic && safeType == "연금" &&
                    getPurchasedPensionLotteryResult(roundNo)?.winningRanks?.any { it.isAnnuity } == true
                require(!alreadyAutomatic || annuityReceipt) {
                    "이미 자동 등록된 당첨 이력이 있습니다. 실제 수령액을 입력하려면 자동 등록 내역을 먼저 삭제해 주세요."
                }
                habitDao.insertLottoWinning(
                    LottoWinningEntity(
                        roundNo = roundNo,
                        lottoType = safeType,
                        amount = amount,
                        sourceLabel = "기타",
                        memo = memo?.trim()?.takeIf(String::isNotEmpty),
                    ),
                )
            }
        }
    }

    suspend fun saveCardHistory(useDate: LocalDate, amount: Long, memo: String?) {
        require(amount != 0L) { "결제 예정 금액을 입력해 주세요." }
        persistChange {
            database.withTransaction {
                require(habitDao.findCardHistoryIdByDate(useDate) == null) {
                    "${useDate}에 저장된 카드 이력이 있습니다. 사용 내역에서 수정해 주세요."
                }
                habitDao.insertCardHistory(
                    CardHistoryEntity(
                        useDate = useDate,
                        amount = amount,
                        memo = memo?.trim()?.takeIf(String::isNotEmpty),
                    ),
                )
            }
        }
    }

    suspend fun updateCardHistory(historyId: Long, useDate: LocalDate, amount: Long, memo: String?) {
        require(amount != 0L) { "결제 예정 금액을 입력해 주세요." }
        persistChange {
            database.withTransaction {
                val existing = habitDao.getCardHistoryById(historyId)
                    ?: throw IllegalArgumentException("카드 이력 $historyId: 수정할 이력을 찾을 수 없습니다.")
                require(habitDao.findCardHistoryIdByDate(useDate, historyId) == null) {
                    "${useDate}에 저장된 다른 카드 이력이 있습니다."
                }
                habitDao.updateCardHistory(
                    existing.copy(
                        useDate = useDate,
                        amount = amount,
                        memo = memo?.trim()?.takeIf(String::isNotEmpty),
                    ),
                )
            }
        }
    }

    suspend fun deleteCardHistory(historyId: Long) {
        persistChange {
            habitDao.deleteCardHistoryById(historyId)
        }
    }

    suspend fun seedCardHistoriesIfEmpty() {
        if (habitDao.getCardHistoryCount() > 0) return
        persistChange {
            val today = LocalDate.now()
            val histories = CardHistorySeedData.entries
                .filter { seed -> !seed.useDate.isAfter(today) }
                .map { seed ->
                    CardHistoryEntity(
                        useDate = seed.useDate,
                        amount = seed.amount,
                    )
                }
            database.withTransaction {
                if (histories.isNotEmpty() && habitDao.getCardHistoryCount() == 0) {
                    habitDao.insertCardHistories(histories)
                }
            }
        }
        if (!cardPrefs.contains(cardPaymentDayKey)) {
            cardPrefs.edit().putInt(cardPaymentDayKey, 9).apply()
        }
    }

    fun getCardPaymentDay(): Int =
        cardPrefs.getInt(cardPaymentDayKey, 9)

    fun saveCardPaymentDay(day: Int) {
        require(day in 1..28) { "결제일은 1일부터 28일 사이로 입력해 주세요." }
        cardPrefs.edit().putInt(cardPaymentDayKey, day).apply()
    }

    suspend fun deleteLottoWinning(winningId: Long, lottoType: String) {
        persistChange {
            habitDao.deleteLottoWinningById(winningId, lottoType)
        }
    }

    suspend fun getSavedLottoBatchCount(roundNo: Int, sourceLabel: String): Int {
        require(roundNo > 0) { "회차 번호가 올바르지 않습니다." }
        return habitDao.getLottoTicketsBySourceAndRound(
            sourceLabel = sourceLabel,
            roundNo = roundNo,
        ).filterNot(LottoTicketEntity::isHidden).mapNotNull(LottoTicketEntity::note).distinct().size
    }

    suspend fun deleteLottoTicket(ticketId: Long) {
        persistChange {
            database.withTransaction {
                val ticket = habitDao.getLottoTicketById(ticketId)
                habitDao.deleteLottoTicketById(ticketId)
                if (ticket?.isPurchased == true || ticket?.isEvaluationTarget == true) {
                    refreshLottoWinningStats(
                        roundNo = ticket.roundNo,
                        note = ticket.note,
                    )
                }
            }
        }
    }

    suspend fun deleteLottoSet(sourceLabel: String, note: String) {
        require(sourceLabel.isNotBlank()) { "삭제할 세트 출처를 찾을 수 없습니다." }
        require(note.isNotBlank()) { "삭제할 세트를 찾을 수 없습니다." }
        persistChange {
            database.withTransaction {
                val tickets = habitDao.getLottoTicketsBySourceAndNote(sourceLabel, note).filterNot(LottoTicketEntity::isHidden)
                habitDao.deleteLottoTicketsBySourceAndNoteExact(sourceLabel, note)
                if (tickets.any { ticket -> ticket.isPurchased || ticket.isEvaluationTarget }) {
                    refreshLottoWinningStats(
                        roundNo = tickets.firstNotNullOfOrNull(LottoTicketEntity::roundNo),
                        note = note,
                    )
                }
            }
        }
    }

    suspend fun markLottoSetPurchased(sourceLabel: String, note: String) {
        require(sourceLabel.isNotBlank()) { "구매 처리할 세트 출처를 찾을 수 없습니다." }
        require(note.isNotBlank()) { "구매 처리할 세트를 찾을 수 없습니다." }
        persistChange {
            database.withTransaction {
                val tickets = habitDao.getLottoTicketsBySourceAndNote(sourceLabel, note).filterNot(LottoTicketEntity::isHidden)
                require(tickets.isNotEmpty()) { "구매 처리할 세트를 찾을 수 없습니다." }
                require(tickets.none(LottoTicketEntity::isPurchased)) { "이미 구매 처리된 세트입니다." }
                val roundNo = tickets.firstNotNullOfOrNull(LottoTicketEntity::roundNo)
                    ?: extractLottoRoundNo(note)
                    ?: throw IllegalArgumentException("구매 처리할 회차를 찾을 수 없습니다.")
                require(tickets.all { ticket -> (ticket.roundNo ?: roundNo) == roundNo }) {
                    "서로 다른 회차의 번호가 한 세트에 포함되어 있습니다."
                }
                val latestRoundNo = habitDao.getLatestLottoRoundNo()
                require(latestRoundNo != null && roundNo == latestRoundNo + 1) {
                    "구매 평가는 다음 회차인 ${(latestRoundNo ?: 0) + 1}회차 번호만 확정할 수 있습니다."
                }
                require(habitDao.getLottoDrawByRoundNo(roundNo) == null) {
                    "이미 추첨 결과가 저장된 회차는 성과 평가용 구매로 처리할 수 없습니다."
                }
                val confirmedAt = lotteryEvaluationNow()
                require(confirmedAt.isBefore(lotteryEvaluationDeadline(LotteryProduct.LOTTO_645, roundNo))) {
                    "${roundNo}회차 추첨 시각 이후에는 사전 구매 평가를 확정할 수 없습니다. 실제 구매는 구매 내역에서 등록해 주세요."
                }
                val updatedCount = habitDao.markLottoTicketsPurchasedBySourceAndNote(
                    sourceLabel = sourceLabel,
                    note = note,
                    confirmedAt = confirmedAt,
                )
                require(updatedCount > 0) { "구매 처리할 세트를 찾을 수 없습니다." }
                habitDao.insertLottoPurchase(
                    LottoPurchaseEntity(
                        purchaseDate = confirmedAt.toLocalDate(),
                        lottoType = "로또",
                        roundNo = roundNo,
                        amount = updatedCount * 1_000,
                        memo = "저장 번호 구매 완료 · ${updatedCount}게임",
                    ),
                )
            }
        }
    }

    suspend fun deleteLottoRound(roundNo: Int) {
        require(roundNo > 0) { "삭제할 회차를 확인해 주세요." }
        persistChange {
            database.withTransaction {
                habitDao.deleteLottoTicketsByRound(roundNo)
            }
        }
    }

    suspend fun saveLottoBatch(roundNo: Int, sourceLabel: String, tickets: List<LottoGeneratedTicket>): Int {
        require(roundNo > 0) { "저장할 회차를 확인해 주세요." }
        require(sourceLabel in activeLottoSources) { "지원하지 않는 번호 생성 방식입니다." }
        require(tickets.isNotEmpty()) { "저장할 추천 번호가 없습니다." }
        val snapshot = requireNotNull(tickets.first().generationSnapshot) {
            "생성 당시 입력 정보가 없습니다. 번호를 다시 생성해 주세요."
        }
        val config = JSONObject(snapshot.configJson)
        val frozenPortfolio = config.optString("fiveGameSelection") == LottoBatchCoverage.PORTFOLIO_POLICY
        val laboratorySource = LottoLaboratoryPool.sourceForPolicy(config.optJSONObject("candidateSampling")?.optString("method"))
        require(LottoLaboratoryPool.Variant.forSource(sourceLabel)?.source == laboratorySource &&
            (laboratorySource == null || frozenPortfolio)) {
            "실험실 추천은 실험실에서 발급한 번호만 저장할 수 있습니다."
        }
        val batch = if (frozenPortfolio) tickets else {
            require(tickets.size >= 5) { "기존 방식의 추천은 저장할 5게임이 필요합니다." }
            tickets.take(5)
        }
        require(batch.map { it.numbers.sorted() }.distinct().size == batch.size) {
            "${roundNo}회차 저장 배치에 같은 로또 번호가 중복되어 있습니다."
        }
        require(batch.all { it.generationSnapshot == snapshot } && roundNo == snapshot.targetRoundNo) {
            "생성 당시 대상 회차(${snapshot.targetRoundNo}회차)와 저장할 회차가 다릅니다. 번호를 다시 생성해 주세요."
        }

        if (frozenPortfolio) require(withContext(Dispatchers.IO) { candidateArchive.isFrozenLottoPage(snapshot, sourceLabel, batch) }) {
            "${roundNo}회차에 확정한 추천 번호와 저장할 번호가 다릅니다."
        }
        return persistChange {
            database.withTransaction {
                val latestRoundNo = habitDao.getLatestLottoRoundNo()
                require(latestRoundNo != null && roundNo == latestRoundNo + 1) {
                    "생성 번호는 다음 회차인 ${(latestRoundNo ?: 0) + 1}회차에만 저장할 수 있습니다."
                }
                require(habitDao.getLottoDrawByRoundNo(roundNo) == null) {
                    "이미 추첨 결과가 저장된 회차에는 생성 번호를 저장할 수 없습니다."
                }
                val mode = batch.map { it.generationMode }.distinct().singleOrNull()
                val usesAdaptive = sourceLabel == "균형형" && mode in listOf("BASIC", "PRECISE")
                val currentSnapshot = getLottoGenerationSnapshot(forBalancedGeneration = usesAdaptive,
                    mode = mode?.let { com.habittracker.data.lotto.LottoGenerationMode.valueOf(it) } ?: com.habittracker.data.lotto.LottoGenerationMode.BASIC)
                require(currentSnapshot.inputDataHash == snapshot.inputDataHash) {
                    "${roundNo}회차 생성 이후 분석 입력이 변경되었습니다. 번호를 다시 생성해 주세요."
                }
                require(frozenPortfolio || ((!usesAdaptive && mode != "PRECISE" || currentSnapshot.configJson == snapshot.configJson) &&
                    currentSnapshot.patternModel == snapshot.patternModel)) { "생성 이후 가중치가 변경되었습니다. 번호를 다시 생성해 주세요." }
                val savedAt = lotteryEvaluationNow()
                val isEvaluationTarget = savedAt.isBefore(
                    lotteryEvaluationDeadline(LotteryProduct.LOTTO_645, roundNo),
                )
                if (!isEvaluationTarget) {
                    Log.i("LotteryEvaluation", "Lotto round=$roundNo source=$sourceLabel phase=save reason=after_draw_deadline")
                }
                val roundTickets = habitDao.getLottoTicketsByRoundIncludingHidden(roundNo)
                val savedCombinations = roundTickets
                    .filter { normalizeWinningSource(it.sourceLabel) in generatedLottoSources }
                    .map { it.numbers().sorted() }.toSet()
                val duplicateRanks = batch.mapIndexedNotNull { index, ticket ->
                    (index + 1).takeIf { ticket.numbers.sorted() in savedCombinations }
                }
                if (duplicateRanks.isNotEmpty()) {
                    Log.i("LotteryEvaluation", "Lotto round=$roundNo source=$sourceLabel phase=save reason=duplicate_recommendation ranks=$duplicateRanks")
                }
                require(duplicateRanks.isEmpty()) {
                    "${roundNo}회차 ${duplicateRanks.joinToString(", ")}번 게임이 숨긴 기록을 포함한 추천 이력과 같습니다. 기존 기록은 보존됩니다. 번호를 다시 생성해 주세요."
                }
                val generationConfigHash = saveCurrentLottoGenerationConfig(snapshot.configJson, snapshot.generationVersion)
                val existingTickets = roundTickets.filter { normalizeWinningSource(it.sourceLabel) == sourceLabel }
                val nextSetIndex = nextLottoSetIndex(existingTickets.mapNotNull(LottoTicketEntity::note).distinct())
                val setNote = buildLottoSetNote(roundNo, nextSetIndex)
                batch.forEachIndexed { index, ticket ->
                    habitDao.insertLottoTicket(
                        LottoTicketEntity.from(
                            sourceLabel = sourceLabel,
                            numbers = ticket.numbers,
                            note = setNote,
                            roundNo = roundNo,
                            setNo = nextSetIndex,
                            isEvaluationTarget = isEvaluationTarget,
                            generationVersion = snapshot.generationVersion,
                            generationConfigHash = generationConfigHash,
                            historyThroughRound = snapshot.historyThroughRound,
                            inputDataHash = snapshot.inputDataHash,
                            generationSeed = ticket.generationSeed,
                            analysisScore = ticket.score?.totalScore,
                            dataScore = ticket.score?.dataScore,
                            patternScore = ticket.score?.patternScore,
                            distributionScore = ticket.score?.distributionScore,
                            avoidanceScore = ticket.score?.avoidanceScore,
                            validationScore = ticket.score?.validationScore,
                            featureSchemaVersion = ticket.featureSnapshotJson?.let {
                                LottoNumberGenerator.CURRENT_FEATURE_SNAPSHOT_SCHEMA_VERSION
                            },
                            featureSnapshotJson = ticket.featureSnapshotJson,
                            generationMode = ticket.generationMode,
                            recommendationRank = index + 1,
                            createdAt = savedAt,
                        ),
                    )
                }
                if (isEvaluationTarget) ensureRandomControlSet(roundNo, snapshot, generationConfigHash)
            }
            batch.size
        }
    }

    suspend fun saveMemoNote(memoId: Long?, title: String, content: String, isLocked: Boolean) {
        val sanitizedTitle = title.trim()
        val sanitizedContent = content.trim()
        require(sanitizedTitle.isNotEmpty() || sanitizedContent.isNotEmpty()) { "제목 또는 내용을 입력해 주세요." }

        val now = LocalDateTime.now()
        val existingMemo = if (memoId != null) {
            habitDao.getMemoNoteById(memoId)
        } else {
            null
        }
        persistChange {
            if (existingMemo == null) {
                habitDao.insertMemoNote(
                    MemoNoteEntity(
                        title = sanitizedTitle.ifEmpty { "제목 없음" },
                        content = sanitizedContent,
                        isLocked = isLocked,
                        passwordHash = null,
                        createdAt = now,
                        updatedAt = now,
                    ),
                )
            } else {
                habitDao.updateMemoNote(
                    existingMemo.copy(
                        title = sanitizedTitle.ifEmpty { "제목 없음" },
                        content = sanitizedContent,
                        isLocked = isLocked,
                        passwordHash = null,
                        updatedAt = now,
                    ),
                )
            }
        }
    }

    suspend fun deleteMemoNote(memoId: Long) {
        require(memoId > 0) { "삭제할 메모를 찾을 수 없습니다." }
        persistChange {
            habitDao.deleteMemoNoteById(memoId)
        }
    }

    suspend fun updateMemoPinned(memoId: Long, isPinned: Boolean) {
        persistChange {
            habitDao.updateMemoPinned(memoId = memoId, isPinned = isPinned, updatedAt = LocalDateTime.now())
        }
    }

    suspend fun savePlant(
        plantId: Long?,
        name: String,
        imageUri: String?,
        memo: String?,
        wateringMonths: Int,
        wateringDays: Int,
        lastWateredDate: LocalDate,
    ) {
        val sanitizedName = name.trim()
        val sanitizedMemo = memo?.trim()?.takeIf(String::isNotEmpty)
        val sanitizedImageUri = imageUri?.trim()?.takeIf(String::isNotEmpty)
        require(sanitizedName.isNotEmpty()) { "할 일 이름을 입력해 주세요." }
        require(wateringMonths >= 0 && wateringDays >= 0) { "반복 주기는 0 이상이어야 합니다." }

        val intervalDays = (wateringMonths * 30) + wateringDays
        require(intervalDays > 0) { "반복 주기를 입력해 주세요." }

        val now = LocalDateTime.now()
        val nextWateringDate = lastWateredDate.plusDays(intervalDays.toLong())
        val existingPlant = if (plantId != null) habitDao.getPlantById(plantId) else null

        persistChange {
            if (existingPlant == null) {
                habitDao.insertPlant(
                    PlantEntity(
                        name = sanitizedName,
                        imageUri = sanitizedImageUri,
                        memo = sanitizedMemo,
                        wateringIntervalDays = intervalDays,
                        lastWateredDate = lastWateredDate,
                        nextWateringDate = nextWateringDate,
                        createdAt = now,
                        updatedAt = now,
                    ),
                )
            } else {
                habitDao.updatePlant(
                    existingPlant.copy(
                        name = sanitizedName,
                        imageUri = sanitizedImageUri,
                        memo = sanitizedMemo,
                        wateringIntervalDays = intervalDays,
                        lastWateredDate = lastWateredDate,
                        nextWateringDate = nextWateringDate,
                        updatedAt = now,
                    ),
                )
            }
        }
    }

    suspend fun completePlantWatering(plantId: Long, wateredDate: LocalDate = LocalDate.now()) {
        val existingPlant = habitDao.getPlantById(plantId) ?: throw IllegalArgumentException("반복 할 일 $plantId 정보를 찾을 수 없습니다.")
        persistChange {
            habitDao.updatePlant(
                existingPlant.copy(
                    lastWateredDate = wateredDate,
                    nextWateringDate = wateredDate.plusDays(existingPlant.wateringIntervalDays.toLong()),
                    updatedAt = LocalDateTime.now(),
                ),
            )
        }
    }

    suspend fun increasePlantWateringIntervalOneDay(plantId: Long) {
        val existingPlant = habitDao.getPlantById(plantId) ?: throw IllegalArgumentException("반복 할 일 $plantId 정보를 찾을 수 없습니다.")
        persistChange {
            habitDao.updatePlant(
                existingPlant.copy(
                    wateringIntervalDays = existingPlant.wateringIntervalDays + 1,
                    nextWateringDate = existingPlant.nextWateringDate.plusDays(1),
                    updatedAt = LocalDateTime.now(),
                ),
            )
        }
    }

    suspend fun deletePlant(plantId: Long) {
        val existingPlant = habitDao.getPlantById(plantId) ?: throw IllegalArgumentException("삭제할 반복 할 일 $plantId 정보를 찾을 수 없습니다.")
        persistChange {
            habitDao.deletePlant(existingPlant)
        }
    }

    suspend fun saveKisApiConfig(config: KisApiConfig) {
        val sanitizedAppKey = config.appKey.trim()
        val sanitizedAppSecret = config.appSecret.trim()
        val sanitizedAccountNumber = config.accountNumber.filter(Char::isDigit)
        val sanitizedAccountProductCode = config.accountProductCode.filter(Char::isDigit)

        require(sanitizedAppKey.isNotEmpty()) { "App Key를 입력해 주세요." }
        require(sanitizedAppSecret.isNotEmpty()) { "App Secret을 입력해 주세요." }
        require(sanitizedAccountNumber.length == 8) { "계좌번호 앞 8자리를 입력해 주세요." }
        require(sanitizedAccountProductCode.length == 2) { "계좌상품코드 2자리를 입력해 주세요." }

        persistChange {
            habitDao.upsertKisApiConfig(
                KisApiConfigEntity(
                    environment = config.environment.apiValue,
                    encryptedAppKey = kisConfigCipher.encrypt(sanitizedAppKey),
                    encryptedAppSecret = kisConfigCipher.encrypt(sanitizedAppSecret),
                    encryptedAccountNumber = kisConfigCipher.encrypt(sanitizedAccountNumber),
                    encryptedAccountProductCode = kisConfigCipher.encrypt(sanitizedAccountProductCode),
                    encryptedHtsId = null,
                    encryptedAccessToken = null,
                    accessTokenExpiredAt = null,
                    updatedAt = LocalDateTime.now(),
                ),
            )
        }
        invalidateKisBalanceCache()
    }

    suspend fun saveVocabularyWord(wordId: Long?, word: String, meaning: String, pronunciation: String?) {
        val sanitizedWord = word.trim()
        val sanitizedMeaning = meaning.trim()
        val sanitizedPronunciation = pronunciation?.trim()?.takeIf(String::isNotEmpty)
        require(sanitizedWord.isNotEmpty()) { "단어를 입력해 주세요." }
        require(sanitizedMeaning.isNotEmpty()) { "뜻을 입력해 주세요." }
        require(habitDao.countDuplicateVocabulary(sanitizedWord, sanitizedMeaning, wordId) == 0) { "이미 같은 단어와 뜻이 등록되어 있습니다." }

        val now = LocalDateTime.now()
        val existingWord = if (wordId != null) habitDao.getVocabularyWordById(wordId) else null
        persistChange {
            if (existingWord == null) {
                habitDao.insertVocabularyWord(
                    VocabularyWordEntity(
                        word = sanitizedWord,
                        meaning = sanitizedMeaning,
                        pronunciation = sanitizedPronunciation,
                        createdAt = now,
                        updatedAt = now,
                    ),
                )
            } else {
                habitDao.updateVocabularyWord(
                    existingWord.copy(
                        word = sanitizedWord,
                        meaning = sanitizedMeaning,
                        pronunciation = sanitizedPronunciation,
                        updatedAt = now,
                    ),
                )
            }
        }
    }

    suspend fun deleteVocabularyWord(wordId: Long) {
        val existingWord = habitDao.getVocabularyWordById(wordId) ?: throw IllegalArgumentException("삭제할 단어를 찾을 수 없습니다.")
        persistChange {
            habitDao.deleteVocabularyWord(existingWord)
        }
    }

    suspend fun bulkInsertVocabulary(rawInput: String): BulkVocabularyInsertResult {
        val lines = rawInput.lineSequence().map(String::trim).filter(String::isNotEmpty).toList()
        require(lines.isNotEmpty()) { "등록할 단어를 입력해 주세요." }

        val now = LocalDateTime.now()
        val existingPairs = habitDao.getAllVocabularyWords()
            .asSequence()
            .map { it.word.trim().lowercase() to it.meaning.trim().lowercase() }
            .toMutableSet()
        val seenPairs = mutableSetOf<Pair<String, String>>()

        var skippedDuplicateCount = 0
        val entries = lines.mapNotNull { line ->
            val parts = line.split('\t', ',', '|').map(String::trim)
            require(parts.size >= 2) { "대량 등록 형식은 단어,뜻,발음 입니다." }
            val word = parts[0]
            val meaning = parts[1]
            val pronunciation = parts.getOrNull(2)?.takeIf(String::isNotBlank)
            require(word.isNotBlank() && meaning.isNotBlank()) { "단어와 뜻은 비워둘 수 없습니다." }
            val pair = word.lowercase() to meaning.lowercase()
            if (pair in existingPairs || !seenPairs.add(pair)) {
                skippedDuplicateCount += 1
                null
            } else {
                VocabularyWordEntity(
                word = word,
                meaning = meaning,
                pronunciation = pronunciation,
                createdAt = now,
                updatedAt = now,
            )
            }
        }

        require(entries.isNotEmpty()) { "이미 등록된 단어만 포함되어 있습니다." }
        return persistChange {
            val insertResults = habitDao.insertVocabularyWords(entries)
            val insertedCount = insertResults.count { it > 0L }
            val duplicateCount = skippedDuplicateCount + (insertResults.size - insertedCount)
            BulkVocabularyInsertResult(insertedCount = insertedCount, duplicateCount = duplicateCount)
        }
    }

    suspend fun recordVocabularyExposure(wordId: Long, isCorrect: Boolean) {
        recordVocabularyStudySession(
            records = listOf(VocabularyStudyRecord(wordId = wordId, isCorrect = isCorrect)),
        )
    }

    suspend fun recordVocabularyStudySession(
        records: List<VocabularyStudyRecord>,
        flashcardSeconds: Int = 0,
        testSeconds: Int = 0,
    ) {
        if (records.isEmpty()) return

        val flashcardShares = distributeStudySeconds(records.size, flashcardSeconds)
        val testShares = distributeStudySeconds(records.size, testSeconds)
        val aggregates = linkedMapOf<Long, VocabularyStudyAggregate>()

        records.forEachIndexed { index, record ->
            val aggregate = aggregates.getOrPut(record.wordId) { VocabularyStudyAggregate() }
            when (record.isCorrect) {
                true -> {
                    aggregate.correctCount += 1
                    aggregate.exposureCount += 1
                }
                false -> {
                    aggregate.wrongCount += 1
                    aggregate.exposureCount += 1
                }
                null -> Unit
            }
            aggregate.flashcardStudySeconds += flashcardShares[index]
            aggregate.testStudySeconds += testShares[index]
        }

        val now = LocalDateTime.now()
        persistChange {
            database.withTransaction {
                aggregates.forEach { (wordId, aggregate) ->
                    val existingWord = habitDao.getVocabularyWordById(wordId) ?: return@forEach
                    habitDao.updateVocabularyWord(
                        existingWord.copy(
                            correctCount = existingWord.correctCount + aggregate.correctCount,
                            wrongCount = existingWord.wrongCount + aggregate.wrongCount,
                            exposureCount = existingWord.exposureCount + aggregate.exposureCount,
                            flashcardStudySeconds = existingWord.flashcardStudySeconds + aggregate.flashcardStudySeconds,
                            testStudySeconds = existingWord.testStudySeconds + aggregate.testStudySeconds,
                            updatedAt = now,
                        ),
                    )
                }
            }
        }
    }

    suspend fun seedDefaultTaskItemsIfEmpty() {
        val defaultTaskItems = listOf(
            TaskItemMasterEntity(code = "PUSH_UP", name = "푸시업", category = "운동", valueType = ValueType.NUMBER, unit = "회", description = "푸시업 횟수를 기록합니다.", sortOrder = 10),
        )
        persistChange {
            habitDao.insertTaskItems(defaultTaskItems)
        }
    }

    suspend fun syncManagedTaskItems() {
        val allowedValueTypes = managedTaskValueTypes.map(ValueType::name)
        persistChange {
            habitDao.deactivateTaskItemsByUnsupportedValueTypes(allowedValueTypes)
        }
        seedDefaultTaskItemsIfEmpty()
    }

    suspend fun addTaskItem(name: String, category: String, valueType: ValueType, unit: String?, description: String?, colorHex: String) {
        val sanitizedName = name.trim()
        val sanitizedCategory = category.trim().ifEmpty { "기타" }
        require(sanitizedName.isNotEmpty()) { "항목 이름을 입력해 주세요." }
        val codeBase = sanitizedName.uppercase().replace(" ", "_").replace(Regex("[^A-Z0-9_가-힣]"), "").take(24).ifEmpty { "TASK" }
        val code = "${codeBase}_${System.currentTimeMillis() % 100000}"
        val nextSortOrder = habitDao.getMaxSortOrder() + 10
        val normalizedUnit = when (valueType) {
            ValueType.NUMBER -> unit?.trim()?.takeIf(String::isNotEmpty)
            ValueType.EXERCISE -> "km/min"
            else -> null
        }
        persistChange {
            val insertedId = habitDao.insertTaskItem(
                TaskItemMasterEntity(
                    code = code,
                    name = sanitizedName,
                    category = sanitizedCategory,
                    valueType = valueType,
                    unit = normalizedUnit,
                    description = description?.trim()?.takeIf(String::isNotEmpty),
                    sortOrder = nextSortOrder,
                ),
            )
            if (insertedId > 0L) {
                saveTaskColor(taskItemId = insertedId, taskName = sanitizedName, colorHex = colorHex)
            }
        }
    }

    suspend fun updateTaskItem(taskItemId: Long, name: String, category: String, valueType: ValueType, unit: String?, description: String?) {
        require(name.trim().isNotEmpty()) { "항목 이름을 입력해 주세요." }
        val safeCurrentItem = habitDao.getTaskItemById(taskItemId) ?: throw IllegalArgumentException("수정할 항목을 찾지 못했습니다.")
        persistChange {
            habitDao.updateTaskItem(
                safeCurrentItem.copy(
                    name = name.trim(),
                    category = category.trim().ifEmpty { "기타" },
                    valueType = valueType,
                    unit = when (valueType) {
                        ValueType.NUMBER -> unit?.trim()?.takeIf(String::isNotEmpty)
                        ValueType.EXERCISE -> "km/min"
                        else -> null
                    },
                    description = description?.trim()?.takeIf(String::isNotEmpty),
                ),
            )
        }
    }

    suspend fun deleteTaskItem(taskItemId: Long) {
        persistChange {
            habitDao.deactivateTaskItem(taskItemId)
        }
    }

    fun getTaskColorHex(taskItemId: Long, taskName: String): String {
        val stored = taskColorPrefs.getString(taskColorPrefKey(taskItemId), null)
        return TaskColorPalette.sanitize(stored, fallbackSeed = "$taskItemId-$taskName")
    }

    fun sanitizeTaskColor(colorHex: String?, taskName: String): String =
        TaskColorPalette.sanitize(colorHex, fallbackSeed = taskName)

    private fun saveTaskColor(taskItemId: Long, taskName: String, colorHex: String) {
        taskColorPrefs.edit().putString(
            taskColorPrefKey(taskItemId),
            TaskColorPalette.sanitize(colorHex, fallbackSeed = "$taskItemId-$taskName"),
        ).apply()
    }

    private fun taskColorPrefKey(taskItemId: Long): String = "task_color_$taskItemId"

    suspend fun saveDiary(diaryDate: LocalDate, title: String, body: String, weather: String, imageUris: List<String>) {
        require(title.isNotBlank() || body.isNotBlank()) { "일기 제목 또는 내용을 입력해 주세요." }
        val currentDiary = habitDao.getDiaryByDate(diaryDate)
        persistChange {
            habitDao.upsertDiary(
                DailyDiaryEntity(
                    id = currentDiary?.id ?: 0L,
                    diaryDate = diaryDate,
                    title = title.trim().ifEmpty { "무제" },
                    body = body,
                    weather = weather,
                    imageUris = imageUris.joinToString("\n"),
                    updatedAt = LocalDateTime.now(),
                ),
            )
        }
    }

    suspend fun saveDailyRecord(recordDate: LocalDate, memo: String?, isHoliday: Boolean, itemInputs: List<DailyRecordItemInput>) {
        persistChange {
            dailyRecords.save(recordDate, memo, isHoliday, itemInputs)
        }
    }

    private fun distributeStudySeconds(itemCount: Int, totalSeconds: Int): List<Int> {
        if (itemCount <= 0 || totalSeconds <= 0) return List(itemCount.coerceAtLeast(0)) { 0 }
        val baseSeconds = totalSeconds / itemCount
        val remainder = totalSeconds % itemCount
        return List(itemCount) { index ->
            baseSeconds + if (index < remainder) 1 else 0
        }
    }

    private fun buildLottoRoundNote(roundNo: Int): String = "$lottoRoundNotePrefix$roundNo"

    private fun buildLottoSetNote(roundNo: Int, setIndex: Int): String =
        "${buildLottoRoundNote(roundNo)}$lottoSetNoteSeparator$setIndex"

    private fun buildRandomControlNote(roundNo: Int): String =
        "${buildLottoRoundNote(roundNo)}$lottoSetNoteSeparator$randomControlSetId:${LottoNumberGenerator.CURRENT_GENERATION_VERSION}"

    private fun extractLottoRoundNo(note: String): Int? =
        note
            .takeIf { it.startsWith(lottoRoundNotePrefix) }
            ?.removePrefix(lottoRoundNotePrefix)
            ?.substringBefore(lottoSetNoteSeparator)
            ?.toIntOrNull()

    private suspend fun saveCurrentLottoGenerationConfig(
        configJson: String = LottoNumberGenerator.configurationSnapshot(),
        generationVersion: String = LottoNumberGenerator.CURRENT_GENERATION_VERSION,
    ): String {
        val configHash = MessageDigest.getInstance("SHA-256")
            .digest(configJson.toByteArray())
            .joinToString(separator = "") { byte -> "%02x".format(byte) }
        val existingConfig = habitDao.getLottoGenerationConfig(
            generationVersion = generationVersion,
            configHash = configHash,
        )
        val currentConfig = LottoGenerationConfigEntity(
            generationVersion = generationVersion,
            configJson = configJson,
            configHash = configHash,
        )
        if (existingConfig == null) {
            habitDao.upsertLottoGenerationConfig(currentConfig)
        }
        return configHash
    }

    private suspend fun ensureRandomControlSet(
        roundNo: Int,
        snapshot: LottoGenerationSnapshot,
        generationConfigHash: String,
    ) {
        val existingControls = habitDao.getLottoTicketsBySourceAndRound(
            sourceLabel = randomControlSource,
            roundNo = roundNo,
        )
        if (existingControls.any { ticket ->
                ticket.generationVersion == snapshot.generationVersion && ticket.generationConfigHash == generationConfigHash
            }) return

        val setNote = "${buildRandomControlNote(roundNo)}:$generationConfigHash"
        val createdAt = lotteryEvaluationNow()
        LottoNumberGenerator.generateRandomControl().forEachIndexed { index, ticket ->
            habitDao.insertLottoTicket(
                LottoTicketEntity.from(
                    sourceLabel = randomControlSource,
                    numbers = ticket.numbers,
                    note = setNote,
                    roundNo = roundNo,
                    isEvaluationTarget = createdAt.isBefore(lotteryEvaluationDeadline(LotteryProduct.LOTTO_645, roundNo)),
                    generationVersion = snapshot.generationVersion,
                    generationConfigHash = generationConfigHash,
                    historyThroughRound = snapshot.historyThroughRound,
                    inputDataHash = snapshot.inputDataHash,
                    generationSeed = ticket.generationSeed,
                    generationMode = ticket.generationMode,
                    recommendationRank = index + 1,
                    createdAt = createdAt,
                ),
            )
        }
    }

    private suspend fun refreshLottoWinningStats(roundNo: Int?, note: String?) {
        val resolvedRoundNo = roundNo ?: note?.let(::extractLottoRoundNo) ?: return
        val draw = habitDao.getLottoDrawByRoundNo(resolvedRoundNo) ?: return
        updateLottoWinningStatsForRound(resolvedRoundNo, draw)
    }

    private suspend fun updateLottoWinningStatsForRound(roundNo: Int, draw: LottoDrawEntity) {
        val roundTickets = habitDao.getPurchasedLottoTicketsByRound(roundNo)
        val roundStats = buildLottoRoundStats(roundNo, draw, roundTickets)

        habitDao.deleteLottoWinningStatRoundsByRound(roundNo)
        if (roundStats.isNotEmpty()) {
            habitDao.upsertLottoWinningStatRounds(roundStats)
        }

        replaceLottoWinningStatTotals(habitDao.getAllLottoWinningStatRounds())
    }

    private suspend fun recalculateAllLottoWinningStats() {
        val draws = habitDao.getAllLottoDrawsDesc()
        val roundStats = draws.flatMap { draw ->
            val roundTickets = habitDao.getPurchasedLottoTicketsByRound(draw.roundNo)
            buildLottoRoundStats(draw.roundNo, draw, roundTickets)
        }

        habitDao.deleteAllLottoWinningStatRounds()
        if (roundStats.isNotEmpty()) {
            habitDao.upsertLottoWinningStatRounds(roundStats)
        }

        replaceLottoWinningStatTotals(roundStats)
    }

    private fun buildLottoRoundStats(
        roundNo: Int,
        draw: LottoDrawEntity,
        tickets: List<LottoTicketEntity>,
    ): List<LottoWinningStatRoundEntity> = tickets
        .groupBy { ticket -> normalizeWinningSource(ticket.sourceLabel) to ticket.generationVersion }
        .map { (sourceAndVersion, sourceTickets) ->
            val (sourceLabel, generationVersion) = sourceAndVersion
            val counts = IntArray(5)
            val styleEvaluations = sourceTickets.map { ticket -> evaluateTicketStyle(sourceLabel, ticket.numbers()) }
            val winningNumbers = draw.numbers()
            val matchCounts = sourceTickets.map { ticket -> ticket.numbers().count(winningNumbers::contains) }
            sourceTickets.forEach { ticket ->
                when (calculateWinningRank(ticket, draw)) {
                    5 -> counts[0] += 1
                    4 -> counts[1] += 1
                    3 -> counts[2] += 1
                    2 -> counts[3] += 1
                    1 -> counts[4] += 1
                }
            }
            val analysisScores = sourceTickets.mapNotNull(LottoTicketEntity::analysisScore)
            LottoWinningStatRoundEntity(
                roundNo = roundNo,
                sourceLabel = sourceLabel,
                generationVersion = generationVersion,
                rank5Count = counts[0],
                rank4Count = counts[1],
                rank3Count = counts[2],
                rank2Count = counts[3],
                rank1Count = counts[4],
                evaluatedTicketCount = sourceTickets.size,
                stylePassCount = styleEvaluations.count(TicketStyleEvaluation::passed),
                styleScoreTotal = styleEvaluations.sumOf(TicketStyleEvaluation::score),
                scoredTicketCount = analysisScores.size,
                analysisScoreTotal = analysisScores.sum(),
                matchCountTotal = matchCounts.sum(),
            )
        }

    private suspend fun replaceLottoWinningStatTotals(roundStats: List<LottoWinningStatRoundEntity>) {
        val totals = roundStats
            .groupBy { stat -> stat.sourceLabel to stat.generationVersion }
            .map { (sourceAndVersion, sourceRounds) ->
                val (sourceLabel, generationVersion) = sourceAndVersion
                LottoWinningStatEntity(
                    sourceLabel = sourceLabel,
                    generationVersion = generationVersion,
                    rank5Count = sourceRounds.sumOf(LottoWinningStatRoundEntity::rank5Count),
                    rank4Count = sourceRounds.sumOf(LottoWinningStatRoundEntity::rank4Count),
                    rank3Count = sourceRounds.sumOf(LottoWinningStatRoundEntity::rank3Count),
                    rank2Count = sourceRounds.sumOf(LottoWinningStatRoundEntity::rank2Count),
                    rank1Count = sourceRounds.sumOf(LottoWinningStatRoundEntity::rank1Count),
                    evaluatedTicketCount = sourceRounds.sumOf(LottoWinningStatRoundEntity::evaluatedTicketCount),
                    stylePassCount = sourceRounds.sumOf(LottoWinningStatRoundEntity::stylePassCount),
                    styleScoreTotal = sourceRounds.sumOf(LottoWinningStatRoundEntity::styleScoreTotal),
                    scoredTicketCount = sourceRounds.sumOf(LottoWinningStatRoundEntity::scoredTicketCount),
                    analysisScoreTotal = sourceRounds.sumOf(LottoWinningStatRoundEntity::analysisScoreTotal),
                    matchCountTotal = sourceRounds.sumOf(LottoWinningStatRoundEntity::matchCountTotal),
                )
            }
        habitDao.deleteAllLottoWinningStats()
        if (totals.isNotEmpty()) {
            habitDao.upsertLottoWinningStats(totals)
        }
    }

    private fun buildLottoControlComparisons(
        tickets: List<LottoTicketEntity>,
        draws: List<LottoDrawEntity>,
    ): List<LottoControlComparison> {
        val drawMap = draws.associateBy(LottoDrawEntity::roundNo)
        val evaluationTickets = tickets.filter { ticket ->
            val round = ticket.roundNo
            round != null && drawMap.containsKey(round) &&
                ticket.createdAt.isBefore(lotteryEvaluationDeadline(LotteryProduct.LOTTO_645, round))
        }
        val controls = evaluationTickets
            .filter { it.sourceLabel == randomControlSource }
            .groupBy { listOf(it.roundNo, it.generationVersion, it.generationConfigHash) }

        return evaluationTickets
            .filter { ticket ->
                normalizeWinningSource(ticket.sourceLabel) in generatedLottoSources
            }
            .groupBy { listOf(normalizeWinningSource(it.sourceLabel), it.generationVersion, it.generationConfigHash, it.generationMode) }
            .mapNotNull comparison@ { (_, sourceTickets) ->
                val first = sourceTickets.first()
                val pairedMatches = sourceTickets.groupBy(LottoTicketEntity::roundNo).mapNotNull sample@ { (round, roundTickets) ->
                    val control = controls[listOf(round, first.generationVersion, first.generationConfigHash)] ?: return@sample null
                    val winningNumbers = drawMap.getValue(requireNotNull(round)).numbers()
                    val strategyAverage = roundTickets.map { it.numbers().count(winningNumbers::contains) }.average()
                    val controlAverage = control.map { it.numbers().count(winningNumbers::contains) }.average()
                    strategyAverage to controlAverage
                }
                if (pairedMatches.isEmpty()) return@comparison null

                val differences = pairedMatches.map { (strategy, control) -> strategy - control }
                val averageDifference = differences.average()
                val confidenceMargin = if (differences.size >= 2) {
                    val sampleVariance = differences.sumOf { difference ->
                        val deviation = difference - averageDifference
                        deviation * deviation
                    } / (differences.size - 1)
                    1.96 * sqrt(sampleVariance / differences.size)
                } else {
                    null
                }
                LottoControlComparison(
                    sourceLabel = normalizeWinningSource(first.sourceLabel),
                    generationVersion = first.generationVersion,
                    generationConfigHash = first.generationConfigHash,
                    generationMode = first.generationMode,
                    pairedRoundCount = pairedMatches.size,
                    strategyAverageMatchCount = pairedMatches.map { pair -> pair.first }.average(),
                    controlAverageMatchCount = pairedMatches.map { pair -> pair.second }.average(),
                    averageMatchDifference = averageDifference,
                    differenceConfidenceLow = confidenceMargin?.let { averageDifference - it },
                    differenceConfidenceHigh = confidenceMargin?.let { averageDifference + it },
                    betterRoundCount = differences.count { difference -> difference > 0.000_001 },
                    tiedRoundCount = differences.count { difference -> kotlin.math.abs(difference) <= 0.000_001 },
                    worseRoundCount = differences.count { difference -> difference < -0.000_001 },
                )
            }
            .sortedWith(
                compareBy<LottoControlComparison> { comparison ->
                    if (comparison.generationVersion == "legacy") 1 else 0
                }.thenByDescending(LottoControlComparison::generationVersion)
                    .thenBy { comparison ->
                        if (comparison.sourceLabel == "균형형") 0 else 1
                    },
            )
    }

    private fun normalizeWinningSource(sourceLabel: String): String = when {
        sourceLabel == lottoQrSource -> lottoQrStatsSource
        sourceLabel.contains("분산형") ||
            sourceLabel.contains("gemini", ignoreCase = true) ||
            sourceLabel.contains("제미나이") -> "분산형"
        sourceLabel.contains("균형형") || sourceLabel.contains("chatgpt", ignoreCase = true) || sourceLabel.contains("gpt", ignoreCase = true) -> "균형형"
        else -> sourceLabel
    }

    private fun calculateWinningRank(ticket: LottoTicketEntity, draw: LottoDrawEntity): Int? {
        val winningNumbers = draw.numbers()
        val matchCount = ticket.numbers().count(winningNumbers::contains)
        val bonusMatched = draw.bonusNumber?.let(ticket.numbers()::contains) == true
        return when {
            matchCount == 6 -> 1
            matchCount == 5 && bonusMatched -> 2
            matchCount == 5 -> 3
            matchCount == 4 -> 4
            matchCount == 3 -> 5
            else -> null
        }
    }

    private fun evaluateTicketStyle(sourceLabel: String, numbers: List<Int>): TicketStyleEvaluation = when (sourceLabel) {
        "균형형" -> evaluateBalancedTicket(numbers)
        "분산형", LottoLaboratoryPool.SOURCE_LABEL, LottoLaboratoryPool.SECOND_SOURCE_LABEL,
        LottoLaboratoryPool.THIRD_SOURCE_LABEL -> evaluateDiversifiedTicket(numbers)
        else -> TicketStyleEvaluation(score = 0, passed = false)
    }

    private fun evaluateBalancedTicket(numbers: List<Int>): TicketStyleEvaluation {
        if (numbers.size != 6) return TicketStyleEvaluation(score = 0, passed = false)
        val sorted = numbers.sorted()
        val spread = sorted.last() - sorted.first()
        val oddCount = sorted.count { it % 2 != 0 }
        val lowCount = sorted.count { it <= 22 }
        val highCount = sorted.count { it >= 32 }
        val bucketCounts = sorted.groupingBy { (it - 1) / 10 }.eachCount()
        val variance = ticketVariance(sorted)
        val lowMiddleHighGap = countGap(
            sorted.count { it <= 15 },
            sorted.count { it in 16..30 },
            sorted.count { it >= 31 },
        )

        var score = 0
        if (oddCount in 2..4) score += 20
        if (lowCount in 2..4) score += 20
        if (highCount in 1..3) score += 15
        if (spread in 24..38) score += 15
        if (bucketCounts.size >= 4 && bucketCounts.values.none { it > 2 }) score += 15
        if (variance in 70.0..185.0) score += 10
        if (lowMiddleHighGap <= 2) score += 5

        return TicketStyleEvaluation(score = score, passed = score >= 70)
    }

    private fun evaluateDiversifiedTicket(numbers: List<Int>): TicketStyleEvaluation {
        if (numbers.size != 6) return TicketStyleEvaluation(score = 0, passed = false)
        val sorted = numbers.sorted()
        val spread = sorted.last() - sorted.first()
        val highCount = sorted.count { it >= 32 }
        val bucketCount = sorted.map { (it - 1) / 10 }.distinct().size
        val tailDuplicates = sorted.groupBy { it % 10 }.values.maxOfOrNull(List<Int>::size) ?: 1
        val variance = ticketVariance(sorted)
        val ac = acValue(sorted)

        var score = 0
        if (highCount >= 2) score += 25
        if (bucketCount >= 4) score += 20
        if (spread >= 30) score += 20
        if (tailDuplicates <= 2) score += 10
        if (ac >= 6) score += 15
        if (variance >= 120.0) score += 10

        return TicketStyleEvaluation(score = score, passed = score >= 70)
    }

    private fun ticketVariance(numbers: List<Int>): Double {
        val average = numbers.average()
        return numbers.sumOf { number ->
            val diff = number - average
            diff * diff
        } / numbers.size
    }

    private fun acValue(numbers: List<Int>): Int {
        val sorted = numbers.sorted()
        val diffs = mutableSetOf<Int>()
        for (firstIndex in sorted.indices) {
            for (secondIndex in firstIndex + 1 until sorted.size) {
                diffs += abs(sorted[secondIndex] - sorted[firstIndex])
            }
        }
        return diffs.size - (sorted.size - 1)
    }

    private fun countGap(first: Int, second: Int, third: Int): Int {
        val maxValue = max(first, max(second, third))
        val minValue = minOf(first, second, third)
        return maxValue - minValue
    }

    private data class TicketStyleEvaluation(
        val score: Int,
        val passed: Boolean,
    )

    private fun nextLottoSetIndex(notes: List<String>): Int {
        val highest = notes.maxOfOrNull { note ->
            note.substringAfter(lottoSetNoteSeparator, missingDelimiterValue = "1").toIntOrNull() ?: 1
        } ?: 0
        return highest + 1
    }
}

private fun KisApiConfigEntity.toKisApiConfig(cipher: AndroidKeystoreStringCipher): KisApiConfig {
    val kisEnvironment = KisEnvironment.values().firstOrNull { it.apiValue == environment }
        ?: throw IllegalStateException("지원하지 않는 KIS 환경입니다: $environment")

    return KisApiConfig(
        environment = kisEnvironment,
        appKey = cipher.decrypt(encryptedAppKey),
        appSecret = cipher.decrypt(encryptedAppSecret),
        accountNumber = cipher.decrypt(encryptedAccountNumber),
        accountProductCode = cipher.decrypt(encryptedAccountProductCode),
    )
}

data class BulkVocabularyInsertResult(
    val insertedCount: Int,
    val duplicateCount: Int,
)

data class DailyRecordItemInput(
    val taskItemMasterId: Long,
    val numberValue: Double? = null,
    val booleanValue: Boolean? = null,
    val textValue: String? = null,
    val durationMinutes: Int? = null,
    val checked: Boolean = false,
    val note: String? = null,
) {
    fun hasMeaningfulValue(): Boolean {
        return checked || booleanValue == true || (numberValue != null && numberValue > 0) || (durationMinutes != null && durationMinutes > 0) || !textValue.isNullOrBlank() || !note.isNullOrBlank()
    }
}

data class VocabularyStudyRecord(
    val wordId: Long,
    val isCorrect: Boolean?,
)

private data class VocabularyStudyAggregate(
    var correctCount: Int = 0,
    var wrongCount: Int = 0,
    var exposureCount: Int = 0,
    var flashcardStudySeconds: Int = 0,
    var testStudySeconds: Int = 0,
)
