package com.habittracker.ui.home

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.habittracker.data.repository.HabitRepository
import com.habittracker.data.reminder.ReminderRepository
import com.habittracker.data.local.entity.ReminderEntity
import com.habittracker.data.exchange.ExchangeCurrency
import com.habittracker.data.exchange.ExchangeRepository
import com.habittracker.ui.card.billingCycleMonth
import com.habittracker.ui.card.cycleStart
import com.habittracker.ui.card.cycleEnd
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import java.math.BigDecimal
import java.time.LocalDate
import java.time.LocalDateTime

@OptIn(ExperimentalCoroutinesApi::class)
class HomeViewModel(
    private val repository: HabitRepository,
    reminderRepository: ReminderRepository,
    exchangeRepository: ExchangeRepository,
) : ViewModel() {
    private val today = MutableStateFlow(LocalDate.now())
    private val paymentDay = MutableStateFlow(repository.getCardPaymentDay())
    private val cardCycle = combine(today, paymentDay) { date, day -> billingCycleMonth(date, day) to day }

    val stockAsset = repository.observeStockAssetSnapshots(limit = 1).map { it.lastOrNull() }
        .dashboardValue("주식 평가금액")
    private val _namuhStockAsset = MutableStateFlow<Result<Pair<BigDecimal, LocalDateTime>?>?>(null)
    val namuhStockAsset = _namuhStockAsset.asStateFlow()
    private var namuhAssetRefresh: Job? = null
    val cardPayment = cardCycle.flatMapLatest { (month, day) ->
        repository.observeLatestCardHistory(month.cycleStart(day), month.cycleEnd(day))
    }.dashboardValue("카드 결제 예정 금액")
    val previousCardPayment = cardCycle.flatMapLatest { (month, day) ->
        val previousMonth = month.minusMonths(1)
        repository.observeLatestCardHistory(previousMonth.cycleStart(day), previousMonth.cycleEnd(day))
    }.dashboardValue("전월 카드 결제 금액")
    val exchangeBalances = exchangeRepository.observeLedger().map { snapshot ->
        snapshot.balances.filter { balance ->
            !snapshot.records[balance.currency].isNullOrEmpty() || !snapshot.expenses[balance.currency].isNullOrEmpty()
        }
    }.dashboardValue("외화 잔액")
    val exchangeRate = exchangeRepository.observeLatestRate(ExchangeCurrency.USD).dashboardValue("달러 환율")
    val yenExchangeRate = exchangeRepository.observeLatestRate(ExchangeCurrency.JPY).dashboardValue("엔화 환율")

    private fun <T> Flow<T>.dashboardValue(label: String): StateFlow<Result<T>?> =
        map { Result.success(it) }
            .catch { error ->
                if (error is CancellationException) throw error
                android.util.Log.e("HomeViewModel", "$label 조회 실패", error)
                emit(Result.failure(error))
            }
            .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)
    val uiState: StateFlow<HomeUiState> = combine(reminderRepository.observeReminders(), today) { reminders, date ->
        HomeUiState(
            reminders = reminders.filter { it.completedAt == null && it.remindAt.toLocalDate() == date },
            remindersLoading = false,
        )
    }
        .catch { error ->
            if (error is CancellationException) throw error
            android.util.Log.e("HomeViewModel", "오늘 리마인더 조회 실패", error)
            emit(HomeUiState(remindersLoading = false, remindersError = "오늘 할 일을 불러오지 못했습니다."))
        }
        .stateIn(
            scope = viewModelScope,
            started = SharingStarted.WhileSubscribed(5_000),
            initialValue = HomeUiState(),
        )

    init {
        viewModelScope.launch {
            repository.syncManagedTaskItems()
        }
    }

    fun refreshToday() {
        today.value = LocalDate.now()
        paymentDay.value = repository.getCardPaymentDay()
        refreshNamuhStockAsset()
    }

    private fun refreshNamuhStockAsset() {
        if (namuhAssetRefresh?.isActive == true) return
        _namuhStockAsset.value = null
        namuhAssetRefresh = viewModelScope.launch {
            try {
                val trading = repository.namuhTrading
                val asset = if (trading.isConfigured()) {
                    val valuation = trading.holdings().fold(BigDecimal.ZERO) { sum, stock ->
                        val quantity = stock.quantity.trim().toBigDecimal()
                        val price = stock.currentPrice.trim().toBigDecimal()
                        check(quantity.signum() > 0 && price.signum() >= 0) { "나무 보유 주식 평가금액을 확인할 수 없습니다." }
                        sum.add(quantity.multiply(price))
                    }
                    valuation to LocalDateTime.now()
                } else null
                _namuhStockAsset.value = Result.success(asset)
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                android.util.Log.e("HomeViewModel", "나무 주식 평가금액 조회 실패 (${error.javaClass.simpleName})")
                _namuhStockAsset.value = Result.failure(error)
            }
        }
    }
}

data class HomeUiState(
    val reminders: List<ReminderEntity> = emptyList(),
    val remindersLoading: Boolean = true,
    val remindersError: String? = null,
)
