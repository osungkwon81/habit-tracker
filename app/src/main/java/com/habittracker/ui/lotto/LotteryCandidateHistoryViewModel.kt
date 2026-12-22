package com.habittracker.ui.lotto

import android.util.Log
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.habittracker.data.lotto.CandidateRoundResult
import com.habittracker.data.lotto.LotteryProduct
import com.habittracker.data.lotto.LastSlotStudy
import com.habittracker.data.repository.HabitRepository
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

internal data class CandidateHistoryState(
    val rows: List<CandidateRoundResult> = emptyList(),
    val loaded: Boolean = false, val loading: Boolean = false, val hasOlder: Boolean = false, val error: String? = null,
    val lastSlotCounts: Map<LastSlotStudy, Map<Int, Int>> = emptyMap(),
)

internal class LotteryCandidateHistoryViewModel(private val repository: HabitRepository) : ViewModel() {
    private val state = MutableStateFlow(CandidateHistoryState())
    val uiState = state.asStateFlow()

    fun load(product: LotteryProduct, older: Boolean = false) {
        val previous = state.value
        if (previous.loading || older && !previous.hasOlder) return
        val before = if (older) previous.rows.lastOrNull()?.round else null
        state.value = previous.copy(loading = true, error = null)
        viewModelScope.launch {
            try {
                val page = repository.getCandidateHistoryPage(product, before)
                state.value = CandidateHistoryState(if (older) previous.rows + page.rows else page.rows, loaded = true,
                    hasOlder = page.hasOlder, lastSlotCounts = page.lastSlotCounts)
            } catch (cancelled: CancellationException) { throw cancelled }
            catch (error: Exception) {
                Log.e("LotteryCandidates", "product=$product before=$before phase=history-load", error)
                val message = if (product == LotteryProduct.PENSION_720) "당첨 결과를 읽지 못했습니다. 다시 시도해 주세요."
                    else "후보 기록을 읽지 못했습니다. 다시 시도해 주세요."
                state.value = previous.copy(loading = false, error = message)
            }
        }
    }
}
