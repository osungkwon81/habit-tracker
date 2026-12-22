package com.habittracker.ui.stock

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.data.stock.StockAutomationService
import com.habittracker.data.stock.StockBroker
import com.habittracker.data.stock.StockExitRuleType
import com.habittracker.data.stock.StockRuleAction
import com.habittracker.data.stock.StockRuleAccount
import com.habittracker.data.stock.isCrashGuardOrderBlock
import com.habittracker.data.stock.isFixedPriceRule
import com.habittracker.ui.components.AppConfirmDialog
import com.habittracker.ui.components.AppEmptyCard
import com.habittracker.ui.components.AppPrimaryButton
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSecondaryButton
import com.habittracker.ui.components.AppSectionCard
import com.habittracker.ui.components.AppSpacing
import com.habittracker.ui.components.AppStatusText
import com.habittracker.ui.components.AppSupportText
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.roundToLong

@Composable
internal fun StockAutomationScreen(viewModel: StockViewModel, namuh: NamuhViewModel? = null) {
    val uiState = viewModel.accountState(namuh)
    val broker = if (namuh == null) StockBroker.KIS else StockBroker.NAMUH
    val ready = uiState.isConfigSaved
    var showMonitoring by rememberSaveable { mutableStateOf(false) }
    val loadIssue = namuh?.state?.collectAsStateWithLifecycle()?.value?.loadError
    val context = LocalContext.current
    var notificationPermissionDenied by remember { mutableStateOf(false) }
    var importing by rememberSaveable { mutableStateOf(false) }
    var resumeId by remember { mutableStateOf<Long?>(null) }
    var deleteId by remember { mutableStateOf<Long?>(null) }
    StockStatusDialog(uiState, viewModel::clearStatusMessage)

    fun startMonitoring() {
        viewModel.setMonitoringEnabled(true) { success ->
            if (success) StockAutomationService.start(context)
        }
    }

    val notificationPermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission(),
    ) { granted ->
        notificationPermissionDenied = !granted
        if (granted) startMonitoring()
    }

    LaunchedEffect(ready) {
        if (ready) {
            if (namuh == null) viewModel.loadReferenceStocks(force = true) else viewModel.loadMarketCapStocks()
        }
    }

    LaunchedEffect(ready, uiState.safetyConfig.monitoringEnabled) {
        if (ready && uiState.safetyConfig.monitoringEnabled) {
            val canPostNotifications =
                Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU ||
                    ContextCompat.checkSelfPermission(
                        context,
                        Manifest.permission.POST_NOTIFICATIONS,
                    ) == PackageManager.PERMISSION_GRANTED
            if (canPostNotifications) {
                StockAutomationService.start(context)
            } else {
                notificationPermissionDenied = true
            }
        }
    }

    if (importing) {
        var account by remember { mutableStateOf<StockRuleAccount?>(null) }
        var issue by remember { mutableStateOf<String?>(null) }
        LaunchedEffect(uiState.isConfigSaved) {
            if (uiState.isConfigSaved) {
                try {
                    account = viewModel.stockRuleAccount(broker)
                    if (account == null) issue = "연결된 실전 계좌를 확인해 주세요."
                } catch (cancelled: kotlinx.coroutines.CancellationException) {
                    throw cancelled
                } catch (error: Exception) {
                    android.util.Log.e("StockAutomation", "텍스트 등록 계좌 확인 실패", error)
                    issue = "실전 계좌를 불러오지 못했습니다. 계좌 설정을 확인해 주세요."
                }
            }
        }
        StockTextRegistration(
            viewModel, uiState, broker, automatic = true, accountLabel = account?.label, accountKey = account?.key,
            monitoringReady = ready,
            existing = remember(uiState.exitRules) { uiState.exitRules.filter { it.isFixedPriceRule } },
            referenceIssue = issue ?: loadIssue, onClose = { importing = false }, onSaved = { importing = false },
        )
        return
    }
    uiState.exitRules.firstOrNull { it.id == resumeId && !it.enabled }?.let { rule ->
        AppConfirmDialog(
            title = "자동 매매 다시 사용",
            message = "${broker.label} · ${rule.productName} (${rule.productCode})\n" +
                "${rule.triggerPrice.toWon()} ${if (rule.ruleType == StockExitRuleType.PRICE_ABOVE.name) "이상" else "이하"} " +
                "${if (rule.actionMode == StockRuleAction.AUTO_BUY.name) "매수" else "매도"} ${rule.plannedQuantity}주\n" +
                "조건이 맞으면 추가 확인 없이 실전 주문합니다. 이전 주문의 체결 상태를 확인해 주세요.",
            confirmText = "다시 사용",
            onConfirm = { resumeId = null; viewModel.toggleExitRule(rule) },
            onDismiss = { resumeId = null },
        )
    }
    uiState.exitRules.firstOrNull { it.id == deleteId }?.let { rule ->
        AppConfirmDialog(
            title = "규칙 삭제", message = "${broker.label} · ${rule.productName} (${rule.productCode}) 규칙을 삭제할까요? 이미 접수된 주문은 취소되지 않습니다.",
            confirmText = "삭제", onConfirm = { deleteId = null; viewModel.deleteExitRule(rule.id) },
            onDismiss = { deleteId = null },
        )
    }
    AppScreen {
        item { StockPageHeader(broker, "자동 매매") }
        item { StockMonitoringSummary(uiState) }
        item {
            Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                AppPrimaryButton("매매 조건 텍스트 등록", { importing = true }, Modifier.fillMaxWidth(), enabled = ready)
                if (!ready) AppSupportText("계좌·안전 설정에서 ${broker.label} 계좌를 연결해 주세요.")
                loadIssue?.let { AppStatusText(it) }
                Row(horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                    AppSecondaryButton(if (showMonitoring) "감시 관리 닫기" else "감시 관리",
                        { showMonitoring = !showMonitoring }, Modifier.weight(1f))
                    if (!uiState.safetyConfig.globalOrderBlocked) {
                        AppSecondaryButton("긴급 차단", { viewModel.setGlobalOrderBlock(true) }, Modifier.weight(1f))
                    }
                }
                if (uiState.safetyConfig.globalOrderBlocked) {
                    if (uiState.safetyConfig.isCrashGuardOrderBlock()) AppSupportText("급락 안전장치가 발동했습니다.")
                    AppSecondaryButton("계좌 상태 확인 후 차단 해제", { viewModel.setGlobalOrderBlock(false) }, Modifier.fillMaxWidth())
                }
                AppSupportText("감시와 긴급 차단은 두 증권사에 함께 적용됩니다.")
                if (notificationPermissionDenied && !showMonitoring) AppStatusText("감시 관리에서 알림 권한을 허용해 주세요.")
            }
        }
        if (showMonitoring) item {
            AppSectionCard {
                StockSectionTitle("시세 감시 관리")
                AppSupportText("개장일 정규장 09:00~15:30 · NXT 15:40~20:00")
                AppSupportText("한국투자 → 나무 → 네이버 순으로 시세를 확인합니다. 주문 전에는 선택한 증권사에서 가격과 수량을 다시 확인합니다.")
                if (notificationPermissionDenied) {
                    Text(
                        "알림 권한이 거부되어 모니터링을 시작하지 않았습니다.",
                        color = MaterialTheme.colorScheme.error,
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs),
                ) {
                    AppPrimaryButton(
                        text = if (uiState.safetyConfig.monitoringEnabled) "다시 시작" else "시작",
                        onClick = {
                            if (
                                Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
                                ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
                            ) {
                                notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                            } else {
                                startMonitoring()
                            }
                        },
                        modifier = Modifier.weight(1f),
                        enabled = ready,
                    )
                    AppSecondaryButton(
                        text = "중지",
                        onClick = {
                            viewModel.setMonitoringEnabled(false) { success ->
                                if (success) StockAutomationService.stop(context)
                            }
                        },
                        modifier = Modifier.weight(1f),
                        enabled = uiState.safetyConfig.monitoringEnabled,
                    )
                }
                AppSecondaryButton(
                    text = if (uiState.isRunningAutomation) "확인 중" else "이 계좌 규칙 지금 실행",
                    onClick = { viewModel.runAutomationOnce(broker) },
                    modifier = Modifier.fillMaxWidth(),
                    enabled = ready && uiState.safetyConfig.monitoringEnabled && !uiState.isRunningAutomation,
                )
            }
        }
        item {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) { StockSectionTitle("등록 규칙 ${uiState.exitRules.size}건") }
                StockRefreshIconButton(
                    isLoading = uiState.isLoadingOwnedStocks,
                    onClick = { if (namuh != null) namuh.refresh() else viewModel.loadOwnedStocks(force = true) },
                    enabled = uiState.isConfigSaved && !uiState.isLoadingOwnedStocks,
                )
            }
        }
        if (uiState.exitRules.isEmpty()) {
            item { AppEmptyCard("아직 등록한 매매 조건이 없습니다.") }
        }
        items(
            count = uiState.exitRules.size,
            key = { index -> uiState.exitRules[index].id },
        ) { index ->
            val rule = uiState.exitRules[index]
            val buyLot = rule.buyOrderId?.let { buyOrderId -> uiState.orders.firstOrNull { it.id == buyOrderId } }
            val type = StockExitRuleType.values().firstOrNull { it.name == rule.ruleType }
            val action = StockRuleAction.values().firstOrNull { it.name == rule.actionMode }
            val balance = uiState.ownedStocks.firstOrNull { it.productCode == rule.productCode }
            val currentPrice = balance?.currentPrice?.toDoubleOrNull()?.roundToLong()
            val averagePrice = buyLot?.let { (it.filledAveragePrice ?: it.referencePrice).toDouble() }
                ?: balance?.averagePrice?.toDoubleOrNull()
            val triggerPrice = rule.triggerPrice ?: when (type) {
                StockExitRuleType.STOP_LOSS ->
                    averagePrice
                        ?.times(1.0 - rule.triggerValue / 100.0)
                        ?.let { floor(it).toLong().toStockTickDown() }
                StockExitRuleType.TAKE_PROFIT ->
                    averagePrice
                        ?.times(1.0 + rule.triggerValue / 100.0)
                        ?.let { ceil(it).toLong().toStockTickUp() }
                StockExitRuleType.TRAILING_STOP ->
                    (rule.referenceHighPrice ?: currentPrice)
                        ?.times(1.0 - rule.triggerValue / 100.0)
                        ?.let { floor(it).toLong().toStockTickDown() }
                StockExitRuleType.TIME_EXIT,
                StockExitRuleType.INTRADAY_RISE,
                StockExitRuleType.PRICE_ABOVE,
                StockExitRuleType.PRICE_BELOW,
                null -> null
            }
            val holdingQuantity = balance?.quantity?.toLongOrNull()?.let { accountQuantity ->
                if (buyLot == null) accountQuantity else minOf(accountQuantity, buyLot.remainingQuantity)
            }
            val currentValuationAmount = if (holdingQuantity != null && currentPrice != null) {
                runCatching { Math.multiplyExact(holdingQuantity, currentPrice) }.getOrNull()
            } else {
                null
            }
            val fixed = type?.isFixedPriceRule == true
            val estimatedSellQuantity = if (fixed) {
                rule.plannedQuantity?.takeIf { action == StockRuleAction.AUTO_SELL && it > 0 && it <= (holdingQuantity ?: 0L) }
            } else if (
                action == StockRuleAction.AUTO_SELL && holdingQuantity != null && holdingQuantity > 0L
            ) {
                floor(holdingQuantity * rule.sellQuantityPercent / 100.0)
                    .toLong()
                    .coerceAtLeast(1L)
                    .coerceAtMost(holdingQuantity)
            } else {
                null
            }
            val estimatedSellUnitPrice = triggerPrice ?: currentPrice
            val estimatedSellAmount = if (estimatedSellQuantity != null && estimatedSellUnitPrice != null) {
                runCatching { Math.multiplyExact(estimatedSellQuantity, estimatedSellUnitPrice) }.getOrNull()
            } else {
                null
            }
            Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                StockConditionHeading(rule.productName, rule.productCode, if (rule.enabled) "활성" else "중지", rule.enabled)
                if (rule.buyOrderId != null) {
                    AppSupportText("매수 주문 ${buyLot?.orderNumber ?: rule.buyOrderId} · 잔여 ${buyLot?.remainingQuantity ?: "-"}주 기준")
                }
                Text(
                    if (fixed) {
                        val direction = if (type == StockExitRuleType.PRICE_ABOVE) "이상" else "이하"
                        "${triggerPrice.toWon()} $direction · ${action?.label ?: rule.actionMode} ${rule.plannedQuantity ?: "-"}주"
                    } else buildString {
                        append(type?.label ?: rule.ruleType)
                        rule.triggerPrice?.let { append(" ${it.toWon()}") }
                            ?: append(" ${rule.triggerValue}${type?.unit.orEmpty()}")
                        if (action != null && action != StockRuleAction.NOTIFY_ONLY) {
                            append(" · ${rule.sellQuantityPercent}% ${if (action == StockRuleAction.AUTO_BUY) "매수" else "매도"}")
                        }
                        append(" · ${action?.label ?: rule.actionMode}")
                    },
                    style = if (fixed) MaterialTheme.typography.titleLarge else MaterialTheme.typography.bodyMedium,
                )
                if (!fixed || currentPrice != null) AppSupportText(
                    "현재가 ${currentPrice.toWon()} · 보유평가액 ${currentValuationAmount.toWon()}",
                )
                when (type) {
                    StockExitRuleType.PRICE_ABOVE, StockExitRuleType.PRICE_BELOW -> Unit
                    StockExitRuleType.STOP_LOSS,
                    StockExitRuleType.TAKE_PROFIT -> Text(
                        "발동가 ${triggerPrice.toWon()} · ${if (buyLot == null) "평균단가" else "매수 체결가"} ${averagePrice?.roundToLong().toWon()}",
                    )
                    StockExitRuleType.TRAILING_STOP -> Text(
                        if (rule.triggerPrice != null) {
                            "발동가 ${triggerPrice.toWon()}"
                        } else {
                            "발동 예상가 ${triggerPrice.toWon()} · 기준 고점 ${(rule.referenceHighPrice ?: currentPrice).toWon()}"
                        },
                    )
                    StockExitRuleType.TIME_EXIT -> AppSupportText("금액 기준 없이 ${rule.triggerValue.toLong()}일 보유 시 발동합니다.")
                    StockExitRuleType.INTRADAY_RISE -> AppSupportText("전일 종가 대비 +${rule.triggerValue}% 이상이면 발동합니다.")
                    null -> Unit
                }
                if (
                    type == StockExitRuleType.TRAILING_STOP &&
                    rule.triggerPrice == null &&
                    rule.referenceHighPrice == null
                ) {
                    AppSupportText("추적된 고점이 없어 현재가를 초기 기준으로 계산했습니다.")
                }
                if (fixed && action == StockRuleAction.AUTO_SELL && estimatedSellQuantity == null) {
                    AppSupportText("지정한 수량만큼 보유하고 있는지 확인해 주세요.")
                } else if (action == StockRuleAction.AUTO_SELL) {
                    Text(
                        "예상 매도금액 ${estimatedSellAmount.toWon()}" +
                            (estimatedSellQuantity?.let { " (${it}주 기준)" } ?: ""),
                        style = MaterialTheme.typography.bodyMedium,
                    )
                    if (type == StockExitRuleType.TIME_EXIT) {
                        AppSupportText("예상 매도금액은 현재가 기준이며 실제 체결가와 다를 수 있습니다.")
                    }
                    if (!fixed) AppSupportText("실제 주문 시점의 KIS 매도 가능 수량을 다시 조회해 비율을 적용합니다.")
                } else if (action == StockRuleAction.AUTO_BUY && !fixed) {
                    AppSupportText("발동 시 KIS 매수 가능 수량과 1회·일일 안전 한도를 다시 확인한 후 ${rule.sellQuantityPercent}%를 매수합니다.")
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs),
                ) {
                    AppSecondaryButton(
                        text = if (rule.enabled) "중지" else "다시 사용",
                        onClick = { if (!rule.enabled && fixed) resumeId = rule.id else viewModel.toggleExitRule(rule) },
                        modifier = Modifier.weight(1f),
                    )
                    AppSecondaryButton(
                        text = "삭제",
                        onClick = { deleteId = rule.id },
                        modifier = Modifier.weight(1f),
                    )
                }
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
            }
        }
    }
}

private fun Long.toStockTickDown(): Long {
    val tickSize = stockTickSize()
    return this - this % tickSize
}

private fun Long.toStockTickUp(): Long {
    val tickSize = stockTickSize()
    val remainder = this % tickSize
    return if (remainder == 0L) this else this + tickSize - remainder
}

private fun Long.stockTickSize(): Long = when {
    this < 2_000L -> 1L
    this < 5_000L -> 5L
    this < 20_000L -> 10L
    this < 50_000L -> 50L
    this < 200_000L -> 100L
    this < 500_000L -> 500L
    else -> 1_000L
}
