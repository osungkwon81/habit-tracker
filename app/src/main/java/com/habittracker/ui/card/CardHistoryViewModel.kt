package com.habittracker.ui.card

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.habittracker.data.local.entity.CardHistoryEntity
import com.habittracker.data.repository.HabitRepository
import com.habittracker.ui.digitsOnly
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import java.time.temporal.ChronoUnit
import java.time.LocalDate
import java.time.YearMonth

class CardHistoryViewModel(
    private val repository: HabitRepository,
) : ViewModel() {
    private val paymentDay = MutableStateFlow(repository.getCardPaymentDay())
    private val selectedMonth = MutableStateFlow(billingCycleMonth(LocalDate.now(), paymentDay.value))
    private val statusMessage = MutableStateFlow<String?>(null)
    private val isSaving = MutableStateFlow(false)

    private val contentState = combine(
        repository.observeCardHistories(),
        selectedMonth,
        paymentDay,
    ) { histories, month, day ->
        val series = (listOf(month, month.minusMonths(1), month.minusMonths(2), month.minusYears(1)))
            .distinct().associateWith { it.toSeries(histories, day) }
        CardHistoryUiState(
            selectedMonth = month,
            paymentDay = day,
            isLoaded = true,
            histories = histories,
            recentHistories = histories
                .filter { billingCycleMonth(it.useDate, day) == month },
            threeMonthSeries = listOf(month.minusMonths(2), month.minusMonths(1), month).map { series.getValue(it) }.filter { it.points.isNotEmpty() },
            yearComparisonSeries = listOf(month, month.minusYears(1)).map { series.getValue(it) }.filter { it.points.isNotEmpty() },
        )
    }.flowOn(Dispatchers.Default)
    val uiState: StateFlow<CardHistoryUiState> = combine(contentState, statusMessage, isSaving) { state, message, saving ->
        state.copy(statusMessage = message, isSaving = saving)
    }.stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5_000),
        initialValue = CardHistoryUiState(selectedMonth = selectedMonth.value, paymentDay = paymentDay.value),
    )

    init {
        viewModelScope.launch {
            repository.seedCardHistoriesIfEmpty()
            paymentDay.value = repository.getCardPaymentDay()
        }
    }

    fun goToPreviousMonth() {
        selectedMonth.value = selectedMonth.value.minusMonths(1)
    }

    fun goToNextMonth() {
        selectedMonth.value = selectedMonth.value.plusMonths(1)
    }

    fun updatePaymentDay(value: String) {
        val parsed = value.digitsOnly().toIntOrNull()
        if (parsed == null || parsed !in 1..28) {
            statusMessage.value = "결제일은 1일부터 28일 사이로 입력해 주세요."
            return
        }
        repository.saveCardPaymentDay(parsed)
        paymentDay.value = parsed
        statusMessage.value = "결제일 기준이 저장되었습니다."
    }

    fun saveHistory(historyId: Long?, useDate: String, amount: String, memo: String, onSuccess: (() -> Unit)? = null) {
        if (isSaving.value) return
        isSaving.value = true
        viewModelScope.launch {
            try {
                val parsedUseDate = LocalDate.parse(useDate)
                val parsedAmount = amount.digitsOnly().toLongOrNull() ?: 0L
                if (historyId == null) {
                    repository.saveCardHistory(parsedUseDate, parsedAmount, memo)
                } else {
                    repository.updateCardHistory(historyId, parsedUseDate, parsedAmount, memo)
                }
                selectedMonth.value = billingCycleMonth(parsedUseDate, paymentDay.value)
                statusMessage.value = if (historyId == null) "카드 이력이 저장되었습니다." else "카드 이력이 수정되었습니다."
                onSuccess?.invoke()
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                statusMessage.value = error.message ?: "카드 이력 저장에 실패했습니다."
            } finally {
                isSaving.value = false
            }
        }
    }

    fun clearStatusMessage() {
        statusMessage.value = null
    }
}

data class CardHistoryUiState(
    val selectedMonth: YearMonth = billingCycleMonth(LocalDate.now(), 9),
    val paymentDay: Int = 9,
    val histories: List<CardHistoryEntity> = emptyList(),
    val recentHistories: List<CardHistoryEntity> = emptyList(),
    val threeMonthSeries: List<CardMonthSeries> = emptyList(),
    val yearComparisonSeries: List<CardMonthSeries> = emptyList(),
    val statusMessage: String? = null,
    val isSaving: Boolean = false,
    val isLoaded: Boolean = false,
)

data class CardTopSummary(
    val currentAmount: Long = 0L,
    val currentDate: LocalDate? = null,
    val averageDate: LocalDate = LocalDate.now(),
    val sameDayYearAverage: Long = 0L,
    val sameDayYearAverageCount: Int = 0,
)

data class CardMonthSeries(
    val label: String,
    val points: List<CardChartPoint>,
    val cycleLength: Int,
)

data class CardChartPoint(
    val dayIndex: Int,
    val amount: Long,
)

private fun YearMonth.toSeries(histories: List<CardHistoryEntity>, paymentDay: Int): CardMonthSeries {
    val cycleStartDate = cycleStart(paymentDay)
    val cycleEndDate = cycleEnd(paymentDay)
    val monthHistories = histories
        .filter { !it.useDate.isBefore(cycleStartDate) && !it.useDate.isAfter(cycleEndDate) }
        .sortedBy(CardHistoryEntity::useDate)

    val points = monthHistories.map { history ->
        CardChartPoint(
            dayIndex = ChronoUnit.DAYS.between(cycleStartDate, history.useDate).toInt() + 1,
            amount = history.amount,
        )
    }

    return CardMonthSeries(
        label = "${year}년 ${monthValue}월",
        points = points,
        cycleLength = ChronoUnit.DAYS.between(cycleStartDate, cycleEndDate).toInt() + 1,
    )
}

internal fun billingCycleMonth(date: LocalDate, paymentDay: Int): YearMonth =
    if (date.dayOfMonth <= paymentDay) YearMonth.from(date) else YearMonth.from(date).plusMonths(1)

internal fun YearMonth.cycleStart(paymentDay: Int): LocalDate =
    minusMonths(1).atDay(paymentDay + 1)

internal fun YearMonth.cycleEnd(paymentDay: Int): LocalDate =
    atDay(paymentDay.coerceAtMost(lengthOfMonth()))
