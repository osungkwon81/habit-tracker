package com.habittracker.ui.stock

import android.util.Log
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.data.local.entity.NamuhOrderAttempt
import com.habittracker.data.stock.*
import com.habittracker.ui.components.*
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

internal data class NamuhState(
    val configured: Boolean? = null, val snapshot: NamuhSnapshot? = null, val busy: Boolean = false,
    val message: String? = null, val loadError: String? = null,
    val authIssue: String? = null, val accountKey: String? = null,
)

internal class NamuhViewModel(private val trading: NamuhTrading) : ViewModel() {
    private val mutable = MutableStateFlow(NamuhState())
    val state = mutable.asStateFlow()
    init { refresh() }

    private fun action(label: String, block: suspend () -> Unit) {
        if (mutable.value.busy) return
        mutable.update { it.copy(busy = true) }
        viewModelScope.launch {
            try { block() }
            catch (cancelled: CancellationException) { throw cancelled }
            catch (error: NamuhAuthException) {
                val message = error.message ?: "나무 토큰 발급에 실패했습니다."
                Log.w("NamuhTrading", "$label · $message")
                mutable.update { it.copy(authIssue = message, message = message) }
            }
            catch (error: Exception) {
                Log.e("NamuhTrading", "$label 실패 (${error.javaClass.simpleName})")
                mutable.update { it.copy(message = "$label 실패 · ${error.message.orEmpty()}") }
            } finally { mutable.update { it.copy(busy = false) } }
        }
    }

    fun refresh() = action("나무 계좌 조회") {
        val account = trading.ruleAccount()
        mutable.update { it.copy(configured = account != null, accountKey = account?.key,
            snapshot = it.snapshot?.takeIf { snapshot -> snapshot.accountKey == account?.key }) }
        if (account != null) load()
    }

    private suspend fun load() {
        try {
            val snapshot = trading.snapshot()
            mutable.update { it.copy(snapshot = snapshot, accountKey = snapshot.accountKey, loadError = null) }
        } catch (cancelled: CancellationException) { throw cancelled }
        catch (error: Exception) {
            mutable.update { it.copy(snapshot = null, loadError = "계좌 조회 실패 · ${error.message.orEmpty()}") }
            throw error
        }
    }

    fun connect(key: String, secret: String, number: String, saved: () -> Unit) = action("나무 PLUG 연결") {
        mutable.update { it.copy(authIssue = null) }
        trading.connect(key, secret, number)
        val account = trading.ruleAccount()
        mutable.update { it.copy(configured = true, accountKey = account?.key, snapshot = null, message = "나무 실전 계좌를 연결했습니다.") }
        saved()
        load()
    }

    fun resolve(row: NamuhOrderAttempt, receipt: String) = action("주문 확인 기록 갱신") {
        trading.resolve(row, receipt)
        load()
    }
    fun dismiss() = mutable.update { it.copy(message = null) }
}

@Composable
internal fun StockViewModel.accountState(namuh: NamuhViewModel?): StockUiState {
    val state by uiState.collectAsStateWithLifecycle()
    if (namuh == null) {
        val rules = remember(state.exitRules, state.kisRuleAccountKey) {
            state.exitRules.filter { it.reviewBroker == null ||
                (it.reviewBroker == StockBroker.KIS && it.reviewAccount == state.kisRuleAccountKey) }
        }
        return state.copy(exitRules = rules)
    }
    val account by namuh.state.collectAsStateWithLifecycle()
    val snapshot = account.snapshot
    AppActionNotice(account.message, namuh::dismiss)
    val rules = remember(state.exitRules, account.accountKey) {
        state.exitRules.filter { it.reviewBroker == StockBroker.NAMUH && it.reviewAccount == account.accountKey }
    }
    return StockUiState(
        isConfigSaved = account.configured == true, isLoadingOwnedStocks = account.busy,
        ownedStocks = snapshot?.balance?.holdings.orEmpty(), hasLoadedOwnedStocks = snapshot != null,
        marketCapStocks = state.marketCapStocks, isLoadingMarketCapStocks = state.isLoadingMarketCapStocks,
        safetyConfig = state.safetyConfig, exitRules = rules, isRunningAutomation = state.isRunningAutomation,
        statusMessage = state.statusMessage,
    )
}

@Composable
internal fun NamuhOrderConfirmation(vm: NamuhViewModel, state: NamuhState, resolving: NamuhOrderAttempt?, close: () -> Unit) {
    val s = state.snapshot
    AppActionNotice(state.message, vm::dismiss)
    resolving?.let { row ->
        var receipt by remember(row.id) { mutableStateOf("") }
        val unknown = row.orderNumber == null
        AppConfirmDialog(title = "나무 주문 결과 확인", message = "${s?.maskedAccount} · ${row.code} ${row.quantity}주\n" +
            if (unknown) "접수됐다면 나무 주문번호를 입력해 주세요. 미접수를 직접 확인한 경우에만 빈칸으로 확인해 주세요."
            else "나무증권에서 주문의 체결 또는 취소가 끝났는지 확인해 주세요.",
            confirmText = if (!unknown) "종료 확인" else if (receipt.isBlank()) "미접수 확인" else "주문번호 연결",
            onConfirm = { vm.resolve(row, receipt); close() }, onDismiss = close,
            content = { if (unknown) AppTextField(receipt, { receipt = it.filter(Char::isDigit) }, "나무 주문번호", singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)) })
    }
}

internal fun LazyListScope.namuhOrders(state: NamuhState, resolve: (NamuhOrderAttempt) -> Unit) {
    val snapshot = state.snapshot
    state.loadError?.let { item { AppStatusText(it) } }
    if (state.configured == false) item { AppSupportText("계좌·안전 설정에서 실전 계좌를 연결해 주세요.") }
    if (snapshot == null) return
    items(snapshot.pending, key = { it.id }) { row ->
        AppSectionCard {
            StockSectionTitle("주문 확인 대기")
            AppSupportText("${row.day} · ${row.code} · ${KisOrderSide.valueOf(row.side).label} ${row.quantity}주 · ${row.orderNumber ?: "접수 여부 확인 필요"}")
            AppSecondaryButton("나무 주문 내역 확인 완료", { resolve(row) }, enabled = !state.busy)
        }
    }
    item { StockSectionTitle("오늘 주문·체결") }
    if (snapshot.executionIssue != null) item { AppStatusText(snapshot.executionIssue) }
    else if (snapshot.executions.isEmpty()) item { AppSupportText("오늘 주문 내역이 없습니다.") }
    items(snapshot.executions) { order ->
        AppSectionCard {
            Text("${order.name} (${order.code})")
            AppSupportText("${order.side} 주문 ${order.ordered}주 · 체결 ${order.filled}주 · 미체결 ${order.open}주")
            AppSupportText("주문번호 ${order.number}")
        }
    }
}

@Composable
internal fun NamuhAccountForm(vm: NamuhViewModel) {
    val state by vm.state.collectAsStateWithLifecycle()
    var expanded by rememberSaveable { mutableStateOf(false) }
    var key by remember { mutableStateOf("") }
    var secret by remember { mutableStateOf("") }
    var account by remember { mutableStateOf("") }
    val guard = LocalAppNavigationGuard.current
    SideEffect { guard.hasUnsavedChanges = key.isNotEmpty() || secret.isNotEmpty() || account.isNotEmpty() }
    DisposableEffect(guard) { onDispose { guard.hasUnsavedChanges = false } }
    AppSectionCard {
        StockSectionTitle("나무증권 실전 계좌")
        AppStatusText(state.snapshot?.maskedAccount ?: when (state.configured) {
            true -> "실전 계좌 설정 저장됨"
            false -> "설정 필요"
            null -> "설정 확인 중"
        })
        AppSecondaryButton(if (expanded) "입력 닫기" else "설정 입력", {
            guard.navigate {
                key = ""; secret = ""; account = ""
                expanded = !expanded
            }
        }, Modifier.fillMaxWidth(), !state.busy)
        if (expanded) {
                state.authIssue?.let { AppStatusText(it) }
                AppTextField(key, { key = it }, "나무 App Key", singleLine = true, enabled = !state.busy,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), visualTransformation = PasswordVisualTransformation())
                AppTextField(secret, { secret = it }, "나무 App Secret", singleLine = true, enabled = !state.busy,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), visualTransformation = PasswordVisualTransformation())
                AppTextField(account, { account = it.filter(Char::isDigit).take(11) }, "나무 계좌번호 11자리", singleLine = true,
                    enabled = !state.busy, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
            AppSaveButton({ vm.connect(key, secret, account) { key = ""; secret = ""; account = ""; expanded = false } },
                Modifier.fillMaxWidth(), "실전 계좌 설정 저장", !state.busy && key.isNotBlank() && secret.isNotBlank() && account.length == 11)
        }
    }
}
