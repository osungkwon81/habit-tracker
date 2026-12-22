package com.habittracker.ui.lotto

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.habittracker.data.local.entity.LottoPurchaseEntity
import com.habittracker.data.local.entity.LottoWinningEntity
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import com.habittracker.data.local.model.LottoPeriodStatRow
import com.habittracker.data.repository.HabitRepository
import com.habittracker.data.lotto.LotteryProduct
import com.habittracker.data.lotto.LotterySyncStatus
import com.habittracker.data.lotto.PensionLotteryPrizeHit
import com.habittracker.data.lotto.PensionLabReport
import com.habittracker.data.lotto.calculatePensionLotteryPrizeHits
import com.habittracker.data.lotto.pensionLotteryMatchingSuffixLength
import com.habittracker.data.lotto.toLotterySyncUserMessage
import com.habittracker.ui.digitsOnly
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.flow.onEach
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.flow.distinctUntilChanged

enum class PensionLotteryTab(val label: String) {
    LAB("실험실"),
    INPUT("당첨번호 입력"),
    MATCH("번호 일치"),
    STATS("당첨번호 통계"),
    SCORE("번호 점수"),
    PURCHASE("구입 이력"),
    WINNING("당첨 이력"),
    ACCOUNTING_STATS("구입·당첨 통계"),
}

enum class PensionLotteryRange(val weeks: Int, val label: String) {
    FOUR(4, "4주"),
    EIGHT(8, "8주"),
    TWELVE(12, "12주"),
    SIXTEEN(16, "16주"),
    TWENTY_FOUR(24, "24주"),
    FIFTY_TWO(52, "52주"),
}

private data class PensionLotteryInputState(
    val selectedTab: PensionLotteryTab,
    val selectedRange: PensionLotteryRange,
    val roundInput: String,
    val groupInput: String,
    val numberInputs: List<String>,
)

private data class PensionLotteryListState(
    val recentDrawLimit: Int,
    val matchNumberInput: String,
    val statusMessage: String?,
)

private data class PensionLotteryAccountingTotalsState(
    val totalPurchaseAmount: Long,
    val totalWinningAmount: Long,
)

private data class PensionLotteryPeriodStatsState(
    val weekly: List<LottoPeriodStatRow>,
    val monthly: List<LottoPeriodStatRow>,
    val yearly: List<LottoPeriodStatRow>,
    val selectedRange: LotteryAccountingStatsRange,
)

private data class PensionLotteryAccountingState(
    val purchases: List<LottoPurchaseEntity>,
    val winnings: List<LottoWinningEntity>,
    val totals: PensionLotteryAccountingTotalsState,
    val periods: PensionLotteryPeriodStatsState,
)

@OptIn(ExperimentalCoroutinesApi::class)
class PensionLotteryViewModel(
    private val repository: HabitRepository,
) : ViewModel() {
    private val selectedTab = MutableStateFlow(PensionLotteryTab.INPUT)
    internal val laboratory: StateFlow<PensionLabReport?> = repository.pensionLaboratory.observe()
        .catch { error ->
            if (error is CancellationException) throw error
            android.util.Log.e("PensionLaboratory", "phase=observe", error)
            emit(PensionLabReport(issue = "실험 기록을 불러오지 못했습니다. 실험실을 다시 열어 주세요."))
        }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)
    private var menuTabInitialized = false
    private val selectedRange = MutableStateFlow(PensionLotteryRange.SIXTEEN)
    private val roundInput = MutableStateFlow("")
    private val groupInput = MutableStateFlow("")
    private val numberInputs = MutableStateFlow(List(6) { "" })
    private val recentDrawLimit = MutableStateFlow(RECENT_DRAW_PAGE_SIZE)
    private val matchNumberInput = MutableStateFlow("")
    private val statusMessage = MutableStateFlow<String?>(null)
    private val purchaseHistoryLimit = MutableStateFlow(HISTORY_PAGE_SIZE)
    private val winningHistoryLimit = MutableStateFlow(HISTORY_PAGE_SIZE)
    private val selectedAccountingStatsRange = MutableStateFlow(LotteryAccountingStatsRange.WEEKLY)
    private val _isOfficialSyncing = MutableStateFlow(false)
    val isOfficialSyncing: StateFlow<Boolean> = _isOfficialSyncing
    val officialSyncStatus: StateFlow<LotterySyncStatus> = repository
        .observeLotterySyncStatus(LotteryProduct.PENSION_720)
        .stateIn(
            scope = viewModelScope,
            started = SharingStarted.WhileSubscribed(5_000),
            initialValue = LotterySyncStatus(LotteryProduct.PENSION_720),
        )

    private val draws = repository.observeAllPensionLotteryDraws()
        .onEach { savedDraws ->
            if (roundInput.value.isBlank() && savedDraws.isNotEmpty()) {
                roundInput.value = (savedDraws.first().roundNo + 1).toString()
            }
        }

    private val inputState = combine(
        selectedTab,
        selectedRange,
        roundInput,
        groupInput,
        numberInputs,
    ) { tab, range, round, group, numbers ->
        PensionLotteryInputState(tab, range, round, group, numbers)
    }

    private val listState = combine(
        recentDrawLimit,
        matchNumberInput,
        statusMessage,
    ) { recentLimit, matchNumber, message ->
        PensionLotteryListState(recentLimit, matchNumber, message)
    }

    private val purchases = combine(selectedTab, purchaseHistoryLimit) { tab, limit -> tab to limit }
        .flatMapLatest { (tab, limit) ->
            if (tab == PensionLotteryTab.PURCHASE) {
                repository.observeLottoPurchases(PENSION_LOTTERY_TYPE, limit)
            } else {
                flowOf(emptyList())
            }
        }

    private val winnings = combine(selectedTab, winningHistoryLimit) { tab, limit -> tab to limit }
        .flatMapLatest { (tab, limit) ->
            if (tab == PensionLotteryTab.WINNING) {
                repository.observeLottoWinnings(PENSION_LOTTERY_TYPE, limit)
            } else {
                flowOf(emptyList())
            }
        }

    private val totalPurchaseAmount = selectedTab.flatMapLatest { tab ->
        if (tab == PensionLotteryTab.ACCOUNTING_STATS) {
            repository.observeTotalLottoPurchaseAmount(PENSION_LOTTERY_TYPE)
        } else {
            flowOf(0L)
        }
    }

    private val totalWinningAmount = selectedTab.flatMapLatest { tab ->
        if (tab == PensionLotteryTab.ACCOUNTING_STATS) {
            repository.observeTotalLottoWinningAmount(PENSION_LOTTERY_TYPE)
        } else {
            flowOf(0L)
        }
    }

    private val weeklyStats = selectedTab.flatMapLatest { tab ->
        if (tab == PensionLotteryTab.ACCOUNTING_STATS) {
            repository.observeLottoWeeklyStats(PENSION_LOTTERY_TYPE, limit = 12)
        } else {
            flowOf(emptyList())
        }
    }

    private val monthlyStats = selectedTab.flatMapLatest { tab ->
        if (tab == PensionLotteryTab.ACCOUNTING_STATS) {
            repository.observeLottoMonthlyStats(PENSION_LOTTERY_TYPE, limit = 12)
        } else {
            flowOf(emptyList())
        }
    }

    private val yearlyStats = selectedTab.flatMapLatest { tab ->
        if (tab == PensionLotteryTab.ACCOUNTING_STATS) {
            repository.observeLottoYearlyStats(PENSION_LOTTERY_TYPE, limit = 12)
        } else {
            flowOf(emptyList())
        }
    }

    private val accountingTotalsState = combine(
        totalPurchaseAmount,
        totalWinningAmount,
    ) { purchaseAmount, winningAmount ->
        PensionLotteryAccountingTotalsState(purchaseAmount, winningAmount)
    }

    private val periodStatsState = combine(
        weeklyStats,
        monthlyStats,
        yearlyStats,
        selectedAccountingStatsRange,
    ) { weekly, monthly, yearly, range ->
        PensionLotteryPeriodStatsState(weekly, monthly, yearly, range)
    }

    private val accountingState = combine(
        purchases,
        winnings,
        accountingTotalsState,
        periodStatsState,
    ) { purchases, winnings, totals, periods ->
        PensionLotteryAccountingState(purchases, winnings, totals, periods)
    }

    private val drawAnalysis = draws.distinctUntilChanged()
        .map { it to buildSixteenWeekScoreBandSummary(it) }
        .flowOn(Dispatchers.Default)
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList<PensionLotteryDrawEntity>() to buildSixteenWeekScoreBandSummary(emptyList()))

    private val statistics = combine(drawAnalysis, selectedRange, recentDrawLimit, matchNumberInput) { (savedDraws, summary), range, limit, match ->
        val rangeDraws = savedDraws.take(range.weeks)
        val recentDraws = savedDraws.take(limit)
        PensionLotteryUiState(
            selectedRange = range,
            matchNumberInput = match,
            latestRoundNo = savedDraws.firstOrNull()?.roundNo,
            totalDrawCount = savedDraws.size,
            recentDraws = recentDraws,
            hasMoreRecentDraws = recentDraws.size < savedDraws.size,
            recentDigitScores = buildRecentDigitScores(savedDraws, recentDraws, range.weeks),
            sixteenWeekScoreBandStats = summary.stats,
            sixteenWeekScoreBandDrawCount = summary.drawCount,
            sixteenWeekScoreBandsByRound = summary.bandsByRound,
            sixteenWeekZeroScoreCountStats = summary.zeroScoreCountStats,
            matchResults = buildMatchResults(rangeDraws, match),
            exactMatchRounds = findExactMatchRounds(savedDraws, match),
            matchDigitScores = calculatePensionNumberScores(rangeDraws, match),
            duplicateStats = buildDuplicateStats(rangeDraws, savedDraws),
            positionStats = buildPositionStats(rangeDraws, savedDraws),
            positionScores = buildPositionScores(rangeDraws),
        )
    }.flowOn(Dispatchers.Default)

    val uiState: StateFlow<PensionLotteryUiState> = combine(
        statistics, inputState, listState, accountingState, drawAnalysis,
    ) { stats, input, list, accounting, (savedDraws, _) ->
        val drawsByRound = savedDraws.associateBy(PensionLotteryDrawEntity::roundNo)
        stats.copy(
            selectedTab = input.selectedTab,
            roundInput = input.roundInput,
            groupInput = input.groupInput,
            numberInputs = input.numberInputs,
            statusMessage = list.statusMessage,
            purchaseResults = accounting.purchases.map { purchase ->
                PensionLotteryPurchaseResult(
                    purchase = purchase,
                    draw = purchase.roundNo?.let(drawsByRound::get),
                )
            },
            winnings = accounting.winnings,
            canLoadMorePurchases = accounting.purchases.size >= purchaseHistoryLimit.value,
            canLoadMoreWinnings = accounting.winnings.size >= winningHistoryLimit.value,
            totalPurchaseAmount = accounting.totals.totalPurchaseAmount,
            totalWinningAmount = accounting.totals.totalWinningAmount,
            selectedAccountingStatsRange = accounting.periods.selectedRange,
            accountingStats = when (accounting.periods.selectedRange) {
                LotteryAccountingStatsRange.WEEKLY -> accounting.periods.weekly
                LotteryAccountingStatsRange.MONTHLY -> accounting.periods.monthly
                LotteryAccountingStatsRange.YEARLY -> accounting.periods.yearly
            },
        )
    }.stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5_000),
        initialValue = PensionLotteryUiState(),
    )

    fun selectTab(tab: PensionLotteryTab) {
        selectedTab.value = tab
        statusMessage.value = null
    }

    fun initializeMenuTab(tab: PensionLotteryTab) {
        if (menuTabInitialized) return
        menuTabInitialized = true
        selectTab(tab)
    }

    fun clearStatusMessage() {
        statusMessage.value = null
    }

    fun selectRange(range: PensionLotteryRange) {
        selectedRange.value = range
    }

    fun updateRoundInput(value: String) {
        roundInput.value = value.digitsOnly()
    }

    fun updateGroupInput(value: String) {
        groupInput.value = value.digitsOnly().take(1)
    }

    fun updateNumberInput(index: Int, value: String) {
        if (index !in 0..5) return
        numberInputs.value = numberInputs.value.toMutableList().also { inputs ->
            inputs[index] = value.digitsOnly().takeLast(1)
        }
    }

    fun updateMatchNumberInput(value: String) {
        matchNumberInput.value = value.digitsOnly().take(6)
    }

    fun loadMoreRecentDraws() {
        recentDrawLimit.value += RECENT_DRAW_PAGE_SIZE
    }

    fun loadMorePurchases() {
        if (!uiState.value.canLoadMorePurchases) return
        purchaseHistoryLimit.value += HISTORY_PAGE_SIZE
    }

    fun loadMoreWinnings() {
        if (!uiState.value.canLoadMoreWinnings) return
        winningHistoryLimit.value += HISTORY_PAGE_SIZE
    }

    fun selectAccountingStatsRange(range: LotteryAccountingStatsRange) {
        selectedAccountingStatsRange.value = range
    }

    fun savePurchase(
        purchaseDate: String,
        purchaseNumber: String,
        onSuccess: (() -> Unit)? = null,
    ) {
        viewModelScope.launch {
            runCatching {
                repository.savePensionLotteryPurchase(
                    purchaseDate = java.time.LocalDate.parse(purchaseDate),
                    purchaseNumber = purchaseNumber,
                )
            }.onSuccess { roundNo ->
                statusMessage.value = "${roundNo}회 연금복권 구입 번호가 저장되었습니다."
                onSuccess?.invoke()
            }.onFailure { error ->
                statusMessage.value = error.message ?: "연금복권 구입 이력 저장에 실패했습니다."
            }
        }
    }

    fun deletePurchase(purchaseId: Long) {
        viewModelScope.launch {
            runCatching { repository.deleteLottoPurchase(purchaseId, PENSION_LOTTERY_TYPE) }
                .onSuccess { statusMessage.value = "연금복권 구입 이력을 삭제했습니다." }
                .onFailure { error ->
                    statusMessage.value = error.message ?: "연금복권 구입 이력 삭제에 실패했습니다."
                }
        }
    }

    fun saveWinning(
        roundNo: String,
        amount: String,
        memo: String,
        onSuccess: (() -> Unit)? = null,
    ) {
        viewModelScope.launch {
            runCatching {
                repository.saveLottoWinning(
                    roundNo = roundNo.toIntOrNull() ?: 0,
                    lottoType = PENSION_LOTTERY_TYPE,
                    amount = amount.digitsOnly().toLongOrNull() ?: 0L,
                    memo = memo,
                )
            }.onSuccess {
                statusMessage.value = "연금복권 당첨 이력이 저장되었습니다."
                onSuccess?.invoke()
            }.onFailure { error ->
                statusMessage.value = error.message ?: "연금복권 당첨 이력 저장에 실패했습니다."
            }
        }
    }

    fun deleteWinning(winningId: Long) {
        viewModelScope.launch {
            runCatching { repository.deleteLottoWinning(winningId, PENSION_LOTTERY_TYPE) }
                .onSuccess { statusMessage.value = "연금복권 당첨 이력을 삭제했습니다." }
                .onFailure { error ->
                    statusMessage.value = error.message ?: "연금복권 당첨 이력 삭제에 실패했습니다."
                }
        }
    }

    fun saveDraw() {
        val roundNo = roundInput.value.toIntOrNull()
        val groupNo = groupInput.value.toIntOrNull()
        val winningNumber = numberInputs.value.joinToString("")
        viewModelScope.launch {
            runCatching {
                require(roundNo != null && roundNo > 0) { "회차를 1 이상으로 입력해 주세요." }
                require(groupNo != null && groupNo in 1..5) { "조는 1부터 5 사이로 입력해 주세요." }
                require(winningNumber.length == 6) { "1등 당첨번호 6자리를 모두 입력해 주세요." }
                repository.savePensionLotteryDraw(roundNo, groupNo, winningNumber)
            }.onSuccess {
                roundInput.value = (roundNo!! + 1).toString()
                numberInputs.value = List(6) { "" }
                statusMessage.value = "${roundNo}회 연금복권 1등 당첨번호가 저장되었습니다."
            }.onFailure { error ->
                statusMessage.value = error.message ?: "연금복권 당첨번호 저장에 실패했습니다."
            }
        }
    }

    fun syncOfficialDrawsNow() {
        if (_isOfficialSyncing.value) return
        _isOfficialSyncing.value = true
        repository.markLotterySyncRunning(LotteryProduct.PENSION_720)
        viewModelScope.launch {
            try {
                val result = repository.syncOfficialLotteryDraws(LotteryProduct.PENSION_720)
                repository.markLotterySyncSuccess(result)
                roundInput.value = (result.latestOfficialRound + 1).toString()
                statusMessage.value = (if (result.savedCount > 0) {
                    "공식 연금복권 당첨번호 ${result.savedCount}개 회차를 저장했습니다."
                } else {
                    "${result.latestOfficialRound}회 공식 번호까지 확인했습니다."
                }) + if (result.pensionPrizeReviewRounds.isNotEmpty()) {
                    " 당첨금 수동 확인 필요: ${result.pensionPrizeReviewRounds.joinToString(", ")}회"
                } else ""
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                val message = error.toLotterySyncUserMessage()
                repository.markLotterySyncFailure(
                    LotteryProduct.PENSION_720,
                    com.habittracker.data.lotto.LotteryDrawSyncScheduler.expectedDrawDate(LotteryProduct.PENSION_720),
                    message,
                )
                statusMessage.value = message
            } finally {
                _isOfficialSyncing.value = false
            }
        }
    }

    private companion object {
        const val RECENT_DRAW_PAGE_SIZE = 12
        const val HISTORY_PAGE_SIZE = 20
        const val PENSION_LOTTERY_TYPE = "연금"
    }
}

data class PensionLotteryUiState(
    val selectedTab: PensionLotteryTab = PensionLotteryTab.INPUT,
    val selectedRange: PensionLotteryRange = PensionLotteryRange.SIXTEEN,
    val roundInput: String = "",
    val groupInput: String = "",
    val numberInputs: List<String> = List(6) { "" },
    val matchNumberInput: String = "",
    val statusMessage: String? = null,
    val latestRoundNo: Int? = null,
    val totalDrawCount: Int = 0,
    val recentDraws: List<PensionLotteryDrawEntity> = emptyList(),
    val hasMoreRecentDraws: Boolean = false,
    val recentDigitScores: Map<Int, List<Int>> = emptyMap(),
    val sixteenWeekScoreBandStats: List<PensionLotteryScoreBandStat> = emptyList(),
    val sixteenWeekScoreBandDrawCount: Int = 0,
    val sixteenWeekScoreBandsByRound: Map<Int, String> = emptyMap(),
    val sixteenWeekZeroScoreCountStats: List<PensionLotteryZeroScoreCountStat> = emptyList(),
    val matchResults: List<PensionLotteryMatchResult> = emptyList(),
    val exactMatchRounds: List<Int> = emptyList(),
    val matchDigitScores: List<Int> = emptyList(),
    val duplicateStats: List<PensionLotteryDuplicateStat> = emptyList(),
    val positionStats: List<PensionLotteryPositionStat> = emptyList(),
    val positionScores: List<PensionLotteryPositionScore> = emptyList(),
    val purchaseResults: List<PensionLotteryPurchaseResult> = emptyList(),
    val winnings: List<LottoWinningEntity> = emptyList(),
    val canLoadMorePurchases: Boolean = false,
    val canLoadMoreWinnings: Boolean = false,
    val totalPurchaseAmount: Long = 0L,
    val totalWinningAmount: Long = 0L,
    val selectedAccountingStatsRange: LotteryAccountingStatsRange = LotteryAccountingStatsRange.WEEKLY,
    val accountingStats: List<LottoPeriodStatRow> = emptyList(),
)

data class PensionLotteryPurchaseResult(
    val purchase: LottoPurchaseEntity,
    val draw: PensionLotteryDrawEntity?,
) {
    val mainMatchingSuffixLength: Int = pensionLotteryMatchingSuffixLength(
        purchaseNumber = purchase.pensionNumber,
        winningNumber = draw?.winningNumber,
    )
    val isBonusMatch: Boolean =
        purchase.pensionNumber != null && purchase.pensionNumber == draw?.bonusNumber
    val prizeHits: List<PensionLotteryPrizeHit> = calculatePensionLotteryPrizeHits(
        purchaseNumber = purchase.pensionNumber,
        winningNumber = draw?.winningNumber,
        bonusNumber = draw?.bonusNumber,
    )
}

data class PensionLotteryMatchResult(
    val draw: PensionLotteryDrawEntity,
    val matchedPositions: Set<Int>,
) {
    val matchCount: Int = matchedPositions.size
}

data class PensionLotteryDigitCount(
    val digit: Int,
    val count: Int,
    val totalCount: Int,
)

data class PensionLotteryScoreBandStat(
    val label: String,
    val drawCount: Int,
)

data class PensionLotteryZeroScoreCountStat(
    val zeroScoreCount: Int,
    val drawCount: Int,
)

data class PensionLotteryDuplicateStat(
    val label: String,
    val count: Int,
    val totalCount: Int,
)

data class PensionLotteryPositionStat(
    val position: Int,
    val digits: List<PensionLotteryDigitCount>,
)

data class PensionLotteryDigitScore(
    val digit: Int,
    val score: Int,
)

data class PensionLotteryPositionScore(
    val position: Int,
    val digits: List<PensionLotteryDigitScore>,
)

private fun buildMatchResults(
    draws: List<PensionLotteryDrawEntity>,
    winningNumber: String,
): List<PensionLotteryMatchResult> {
    if (winningNumber.length != 6) return emptyList()
    return draws.map { draw ->
        PensionLotteryMatchResult(
            draw = draw,
            matchedPositions = winningNumber.indices
                .filter { index -> winningNumber[index] == draw.winningNumber[index] }
                .toSet(),
        )
    }
}

private fun findExactMatchRounds(
    draws: List<PensionLotteryDrawEntity>,
    winningNumber: String,
): List<Int> = if (winningNumber.length == 6) {
    draws.filter { draw -> draw.winningNumber == winningNumber }.map(PensionLotteryDrawEntity::roundNo)
} else {
    emptyList()
}

internal fun calculatePensionNumberScores(
    draws: List<PensionLotteryDrawEntity>,
    winningNumber: String,
): List<Int> {
    if (winningNumber.length != 6) return emptyList()
    val scoresByPosition = List(6) { IntArray(10) }
    draws.forEachIndexed { index, draw ->
        val weight = draws.size - index
        draw.winningNumber.forEachIndexed { position, digit ->
            scoresByPosition[position][digit.digitToInt()] += weight
        }
    }
    return winningNumber.mapIndexed { position, digit ->
        scoresByPosition[position][digit.digitToInt()]
    }
}

private fun buildPositionStats(
    draws: List<PensionLotteryDrawEntity>,
    allDraws: List<PensionLotteryDrawEntity>,
): List<PensionLotteryPositionStat> =
    (0 until 6).map { position ->
        PensionLotteryPositionStat(
            position = position,
            digits = (0..9).map { digit ->
                PensionLotteryDigitCount(
                    digit = digit,
                    count = draws.count { draw -> draw.winningNumber[position].digitToInt() == digit },
                    totalCount = allDraws.count { draw -> draw.winningNumber[position].digitToInt() == digit },
                )
            },
        )
    }

private fun buildDuplicateStats(
    draws: List<PensionLotteryDrawEntity>,
    allDraws: List<PensionLotteryDrawEntity>,
): List<PensionLotteryDuplicateStat> = PENSION_DUPLICATE_LABELS.map { label ->
    PensionLotteryDuplicateStat(
        label = label,
        count = draws.count { draw -> pensionDuplicateLabel(draw.winningNumber) == label },
        totalCount = allDraws.count { draw -> pensionDuplicateLabel(draw.winningNumber) == label },
    )
}

internal fun pensionDuplicateLabel(winningNumber: String): String {
    val duplicateCounts = winningNumber.groupingBy { digit -> digit }.eachCount().values
    val maxDuplicateCount = duplicateCounts.maxOrNull() ?: 0
    val pairCount = duplicateCounts.count { count -> count == 2 }
    return when {
        maxDuplicateCount >= 3 -> "3자리 이상"
        pairCount >= 2 -> "2자리 2쌍 이상"
        pairCount == 1 -> "2자리 1쌍"
        else -> "중복 없음"
    }
}

internal val PENSION_DUPLICATE_LABELS = listOf("3자리 이상", "2자리 2쌍 이상", "2자리 1쌍", "중복 없음")

private fun buildPositionScores(draws: List<PensionLotteryDrawEntity>): List<PensionLotteryPositionScore> =
    (0 until 6).map { position ->
        val scores = IntArray(10)
        draws.forEachIndexed { index, draw ->
            val weight = draws.size - index
            scores[draw.winningNumber[position].digitToInt()] += weight
        }
        PensionLotteryPositionScore(
            position = position,
            digits = scores.mapIndexed { digit, score -> PensionLotteryDigitScore(digit, score) }
                .sortedWith(compareByDescending<PensionLotteryDigitScore> { it.score }.thenBy { it.digit }),
        )
    }

private fun buildRecentDigitScores(
    draws: List<PensionLotteryDrawEntity>,
    recentDraws: List<PensionLotteryDrawEntity>,
    weeks: Int,
): Map<Int, List<Int>> {
    return recentDraws.mapIndexed { startIndex, draw ->
        val scoringDraws = draws.subList(startIndex + 1, minOf(draws.size, startIndex + 1 + weeks))
        val scoresByPosition = List(6) { IntArray(10) }
        scoringDraws.forEachIndexed { index, scoringDraw ->
            val weight = scoringDraws.size - index
            scoringDraw.winningNumber.forEachIndexed { position, digit ->
                scoresByPosition[position][digit.digitToInt()] += weight
            }
        }
        draw.roundNo to draw.winningNumber.mapIndexed { position, digit ->
            scoresByPosition[position][digit.digitToInt()]
        }
    }.toMap()
}

private fun buildSixteenWeekScoreBandSummary(
    draws: List<PensionLotteryDrawEntity>,
): PensionLotteryScoreBandSummary {
    val scoresByRound = draws.mapIndexedNotNull { startIndex, draw ->
        val scoringDraws = draws.subList(startIndex + 1, minOf(draws.size, startIndex + 1 + PensionLotteryRange.SIXTEEN.weeks))
        if (scoringDraws.size < PensionLotteryRange.SIXTEEN.weeks) {
            null
        } else {
            draw.roundNo to calculatePensionNumberScores(scoringDraws, draw.winningNumber)
        }
    }
    return PensionLotteryScoreBandSummary(
        drawCount = scoresByRound.size,
        stats = PENSION_SCORE_BAND_LABELS.map { label ->
            PensionLotteryScoreBandStat(
                label = label,
                drawCount = scoresByRound.count { (_, scores) -> pensionScoreBandLabel(scores.sum()) == label },
            )
        },
        bandsByRound = scoresByRound.associate { (roundNo, scores) ->
            roundNo to pensionScoreBandLabel(scores.sum())
        },
        zeroScoreCountStats = (0..6).map { zeroScoreCount ->
            PensionLotteryZeroScoreCountStat(
                zeroScoreCount = zeroScoreCount,
                drawCount = scoresByRound.count { (_, scores) ->
                    scores.count { score -> score == 0 } == zeroScoreCount
                },
            )
        },
    )
}

internal fun pensionScoreBandLabel(score: Int): String = when {
    score <= 50 -> "50점 이하"
    score <= 70 -> "51~70점"
    score <= 90 -> "71~90점"
    score <= 110 -> "91~110점"
    else -> "111점 이상"
}

internal val PENSION_SCORE_BAND_LABELS = listOf(
    "50점 이하",
    "51~70점",
    "71~90점",
    "91~110점",
    "111점 이상",
)

private data class PensionLotteryScoreBandSummary(
    val drawCount: Int,
    val stats: List<PensionLotteryScoreBandStat>,
    val bandsByRound: Map<Int, String>,
    val zeroScoreCountStats: List<PensionLotteryZeroScoreCountStat>,
)
