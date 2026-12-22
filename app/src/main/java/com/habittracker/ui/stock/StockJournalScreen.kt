package com.habittracker.ui.stock

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextAlign
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.data.local.entity.NamuhOrderAttempt
import com.habittracker.data.local.entity.StockOrderEntity
import com.habittracker.data.stock.StockBroker
import com.habittracker.data.stock.KisOrderSide
import com.habittracker.data.stock.StockOrderSource
import com.habittracker.data.stock.StockOrderStatus
import com.habittracker.ui.digitsOnly
import com.habittracker.ui.components.AppPrimaryButton
import com.habittracker.ui.components.AppConfirmDialog
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSecondaryButton
import com.habittracker.ui.components.AppSelectableChip
import com.habittracker.ui.components.AppSectionCard
import com.habittracker.ui.components.AppSpacing
import com.habittracker.ui.components.AppStatusText
import com.habittracker.ui.components.AppSupportText
import com.habittracker.ui.components.AppTextField

@Composable
internal fun StockJournalScreen(viewModel: StockViewModel, namuh: NamuhViewModel? = null) {
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()
    val broker = if (namuh == null) StockBroker.KIS else StockBroker.NAMUH
    val account = namuh?.state?.collectAsStateWithLifecycle()?.value
    var resolving by remember { mutableStateOf<NamuhOrderAttempt?>(null) }
    var showLog by remember { mutableStateOf(false) }
    if (namuh != null && account != null) {
        NamuhOrderConfirmation(namuh, account, resolving) { resolving = null }
    }
    var unknownToResolve by remember { mutableStateOf<StockOrderEntity?>(null) }
    var showClearAutomationEventsDialog by remember { mutableStateOf(false) }
    var isManualTradeExpanded by remember { mutableStateOf(false) }
    val allocationsBySellOrder = remember(uiState.sellAllocations) {
        uiState.sellAllocations.groupBy { it.sellOrderId }
    }
    val allocatedOrderIds = remember(uiState.sellAllocations) {
        buildSet {
            uiState.sellAllocations.forEach { allocation ->
                add(allocation.sellOrderId)
                add(allocation.buyOrderId)
            }
        }
    }
    val openBuyLotsByProduct = remember(uiState.orders) {
        uiState.orders
            .asSequence()
            .filter { it.side == KisOrderSide.BUY.name && it.remainingQuantity > 0L }
            .sortedWith(compareBy(StockOrderEntity::orderDate, StockOrderEntity::orderTime))
            .groupBy(StockOrderEntity::productCode)
    }
    StockStatusDialog(uiState, viewModel::clearStatusMessage)

    LaunchedEffect(uiState.isConfigSaved) {
        if (namuh == null && uiState.isConfigSaved) {
            viewModel.loadOwnedStocks()
            viewModel.refreshJournal()
        }
    }

    LaunchedEffect(uiState.manualTradeEditingOrderId) {
        if (uiState.manualTradeEditingOrderId != null) {
            isManualTradeExpanded = true
        }
    }

    unknownToResolve?.let { order ->
        AppConfirmDialog(
            title = "KIS 주문내역 확인 완료",
            message = "${order.productName} ${order.requestedQuantity}주 주문이 KIS 주문내역에 접수되지 않은 것을 직접 확인한 경우에만 처리하세요. " +
                "실제로 접수된 주문이면 중복 주문 위험이 있습니다.",
            confirmText = "미접수로 처리",
            onConfirm = {
                viewModel.resolveUnknownOrder(order.id)
                unknownToResolve = null
            },
            onDismiss = { unknownToResolve = null },
        )
    }

    if (showClearAutomationEventsDialog) {
        AppConfirmDialog(
            title = "주식 알림·오류 기록 삭제",
            message = "두 증권사의 공통 모니터링 기록을 모두 삭제할까요? 삭제한 기록은 되돌릴 수 없습니다.",
            confirmText = "전체 삭제",
            onConfirm = {
                viewModel.clearStockAutomationEvents()
                showClearAutomationEventsDialog = false
            },
            onDismiss = { showClearAutomationEventsDialog = false },
        )
    }

    AppScreen {
        item { StockPageHeader(broker, "매매일지", if (showLog) "두 증권사의 감시 기록" else "주문과 체결 내역") }
        item {
            val loading = account?.busy ?: uiState.isLoadingJournal
            Row(horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                AppSecondaryButton(
                    text = if (loading) "갱신 중" else "체결 갱신",
                    onClick = { if (namuh == null) viewModel.refreshJournal() else namuh.refresh() },
                    modifier = Modifier.weight(1f),
                    enabled = (if (namuh == null) uiState.isConfigSaved else account?.configured == true) && !loading,
                )
                AppSecondaryButton(if (showLog) "주문 내역" else "모니터링 기록", { showLog = !showLog }, Modifier.weight(1f))
            }
        }
        if (showLog) {
            item {
                StockSectionTitle("두 증권사 공통 알림·오류 기록")
            }
            item {
                AppSecondaryButton(
                    text = "기록 전체 삭제",
                    onClick = { showClearAutomationEventsDialog = true },
                    modifier = Modifier.fillMaxWidth(),
                    enabled = uiState.automationEvents.isNotEmpty(),
                )
            }
            if (uiState.automationEvents.isEmpty()) {
                item { AppSectionCard { AppSupportText("저장된 주식 알림·오류 기록이 없습니다.") } }
            }
            items(
                count = uiState.automationEvents.size,
                key = { index -> uiState.automationEvents[index].id },
            ) { index ->
                val event = uiState.automationEvents[index]
                if (index == uiState.automationEvents.lastIndex && uiState.canLoadMoreAutomationEvents) {
                    LaunchedEffect(event.id, uiState.automationEvents.size) {
                        viewModel.loadMoreStockAutomationEvents()
                    }
                }
                AppSectionCard {
                    Text(
                        "${event.level} · ${event.eventType}",
                        style = MaterialTheme.typography.labelLarge,
                        color = if (event.level == "ERROR") {
                            MaterialTheme.colorScheme.error
                        } else {
                            MaterialTheme.colorScheme.onSurface
                        },
                    )
                    Text(
                        event.createdAt.toString().replace('T', ' ').take(19),
                        modifier = Modifier.fillMaxWidth(),
                        textAlign = TextAlign.End,
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    Text(event.message, style = MaterialTheme.typography.bodyMedium)
                }
            }
            return@AppScreen
        }
        if (account != null) {
            namuhOrders(account) { resolving = it }
            return@AppScreen
        }
        if (uiState.manualTradeEditingOrderId != null) item {
            AppSectionCard {
                StockSectionTitle("수동 체결 기록 수정")
                AppSecondaryButton(
                    text = if (isManualTradeExpanded) "입력 닫기" else "입력 펼치기",
                    onClick = { isManualTradeExpanded = !isManualTradeExpanded },
                    modifier = Modifier.fillMaxWidth(),
                )
                if (isManualTradeExpanded) {
                    StockProductDropdown(
                        label = "종목",
                        selectedCode = uiState.manualTradeProductCode,
                        options = uiState.manualTradeProductOptions(),
                        enabled = !uiState.isLoadingOwnedStocks,
                        onSelect = { viewModel.selectManualTradeProduct(it.code, it.name) },
                    )
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs),
                    ) {
                        KisOrderSide.values().forEach { side ->
                            AppSelectableChip(
                                label = side.label,
                                selected = uiState.manualTradeSide == side,
                                onClick = { viewModel.selectManualTradeSide(side) },
                                modifier = Modifier.weight(1f),
                            )
                        }
                    }
                    AppTextField(
                        value = uiState.manualTradeDate,
                        onValueChange = viewModel::updateManualTradeDate,
                        label = "실제 체결일 (YYYY-MM-DD)",
                        singleLine = true,
                    )
                    AppTextField(
                        value = uiState.manualTradeQuantity,
                        onValueChange = viewModel::updateManualTradeQuantity,
                        label = "실제 체결 수량",
                        singleLine = true,
                    )
                    AppTextField(
                        value = uiState.manualTradePrice,
                        onValueChange = viewModel::updateManualTradePrice,
                        label = "실제 체결 단가 (원)",
                        singleLine = true,
                    )
                    AppPrimaryButton(
                        text = "수정 저장",
                        onClick = viewModel::saveManualTrade,
                        modifier = Modifier.fillMaxWidth(),
                        enabled = uiState.manualTradeProductCode.isNotBlank() &&
                            uiState.manualTradeQuantity.toLongOrNull()?.let { it > 0L } == true &&
                            uiState.manualTradePrice.toLongOrNull()?.let { it > 0L } == true,
                    )
                    if (uiState.manualTradeEditingOrderId != null) {
                        AppSecondaryButton(
                            text = "수정 취소",
                            onClick = viewModel::cancelManualTradeEditing,
                            modifier = Modifier.fillMaxWidth(),
                        )
                    }
                    AppSupportText("손익은 입력하지 않습니다. 매도 기록에서 매수 건을 연결하면 앱이 자동 계산합니다.")
                }
            }
        }
        uiState.journalAnalysis?.let { analysis ->
            item {
                AppSectionCard {
                    StockSectionTitle("자동 분석")
                    JournalMetric("체결 매수", "${analysis.filledBuyCount}건")
                    JournalMetric("체결 매도", "${analysis.filledSellCount}건")
                    JournalMetric("수익 매도", "${analysis.profitableTradeCount}/${analysis.realizedTradeCount}건")
                    JournalMetric("승률", analysis.winRatePercent?.toPercent() ?: "-")
                    JournalMetric("실현손익(수수료 전)", analysis.estimatedRealizedProfit.toWon())
                    if (analysis.sourceCounts.isNotEmpty()) {
                        Text("주문 출처", style = MaterialTheme.typography.titleSmall)
                        analysis.sourceCounts.forEach { (source, count) ->
                            Text("${source.label} ${count}건", style = MaterialTheme.typography.bodyMedium)
                        }
                    }
                    AppSupportText(
                        "실현손익은 사용자가 연결한 매수 lot과 실제 매도 체결가로 계산한 세금·수수료 미반영 금액입니다.",
                    )
                }
            }
        }
        item { StockSectionTitle("주문 기록") }
        if (uiState.orders.isEmpty()) {
            item { AppSectionCard { AppSupportText("저장된 주문 기록이 없습니다.") } }
        }
        item {
            AppSupportText("KIS 외부 주문은 KIS 앱·HTS 등 이 앱 밖의 체결이며, 세부 주문 채널은 구분하지 않습니다.")
        }
        items(
            count = uiState.orders.size,
            key = { index -> uiState.orders[index].id },
        ) { index ->
            val order = uiState.orders[index]
            val source = StockOrderSource.values().firstOrNull { it.name == order.source }
            val allocations = allocationsBySellOrder[order.id].orEmpty()
            val hasAllocation = order.id in allocatedOrderIds
            val canEditManualOrder = order.source == StockOrderSource.MANUAL_ENTRY.name &&
                !hasAllocation &&
                if (order.side == KisOrderSide.BUY.name) {
                    order.remainingQuantity == order.filledQuantity
                } else {
                    order.appliedFilledQuantity == 0L
                }
            val unallocatedQuantity = (order.filledQuantity - order.appliedFilledQuantity).coerceAtLeast(0L)
            var allocationQuantity by remember(order.id, unallocatedQuantity) {
                mutableStateOf(unallocatedQuantity.toString())
            }
            val availableBuyLots = openBuyLotsByProduct[order.productCode]
                .orEmpty()
                .filter { buyOrder -> !buyOrder.orderDate.isAfter(order.orderDate) }
            AppSectionCard {
                Text("${order.productName} (${order.productCode})", style = MaterialTheme.typography.titleMedium)
                Text(
                    "${order.orderDate} ${order.orderTime} · ${source?.label ?: order.source}",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                Text(
                    "${if (order.side == KisOrderSide.BUY.name) "매수" else "매도"} 주문 ${order.requestedQuantity}주 · 체결 ${order.filledQuantity}주",
                    style = MaterialTheme.typography.bodyLarge,
                )
                Text(
                    "주문 ${order.requestedUnitPrice.toWon()} · 체결 ${order.filledAveragePrice.toWon()}",
                    style = MaterialTheme.typography.bodyMedium,
                )
                if (order.side == KisOrderSide.BUY.name && order.filledQuantity > 0L) {
                    AppStatusText("매수 lot 남은 수량 ${order.remainingQuantity}주")
                }
                AppStatusText(order.status.toKoreanOrderStatus())
                if (order.source == StockOrderSource.MANUAL_ENTRY.name) {
                    AppSecondaryButton(
                        text = "수동 기록 수정",
                        onClick = { viewModel.startEditingManualTrade(order) },
                        modifier = Modifier.fillMaxWidth(),
                        enabled = canEditManualOrder,
                    )
                    if (!canEditManualOrder) {
                        AppSupportText("매수 건 연결을 먼저 취소하면 이 기록을 수정할 수 있습니다.")
                    }
                }
                order.estimatedRealizedProfit?.let { profit ->
                    Text(
                        "연결 손익 ${profit.toWon()}",
                        color = if (profit >= 0L) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.error,
                        style = MaterialTheme.typography.titleSmall,
                    )
                }
                if (order.side == KisOrderSide.SELL.name && order.filledQuantity > 0L) {
                    allocations.forEach { allocation ->
                        Text(
                            "${allocation.quantity}주 · 매수 ${allocation.buyUnitPrice.toWon()} → " +
                                "매도 ${allocation.sellUnitPrice.toWon()} · 손익 ${allocation.realizedProfit.toWon()}",
                            style = MaterialTheme.typography.bodyMedium,
                            color = if (allocation.realizedProfit >= 0L) {
                                MaterialTheme.colorScheme.primary
                            } else {
                                MaterialTheme.colorScheme.error
                            },
                        )
                        AppSecondaryButton(
                            text = "매수 건 연결 취소",
                            onClick = { viewModel.deleteSellAllocation(allocation) },
                            modifier = Modifier.fillMaxWidth(),
                        )
                    }
                    if (unallocatedQuantity > 0L) {
                        AppStatusText("매수 건 미연결 ${unallocatedQuantity}주")
                        AppTextField(
                            value = allocationQuantity,
                            onValueChange = { allocationQuantity = it.digitsOnly() },
                            label = "연결할 수량",
                            singleLine = true,
                        )
                        availableBuyLots.forEach { buyLot ->
                            val buyPrice = buyLot.filledAveragePrice ?: buyLot.referencePrice
                            AppSecondaryButton(
                                text = "${buyLot.orderDate} · ${buyPrice.toWon()} · " +
                                    "남은 ${buyLot.remainingQuantity}주에서 선택",
                                onClick = {
                                    allocationQuantity.toLongOrNull()?.let { quantity ->
                                        viewModel.allocateSellToBuyLot(order.id, buyLot.id, quantity)
                                    }
                                },
                                modifier = Modifier.fillMaxWidth(),
                                enabled = allocationQuantity.toLongOrNull()?.let { quantity ->
                                    quantity > 0L &&
                                        quantity <= unallocatedQuantity &&
                                        quantity <= buyLot.remainingQuantity
                                } == true,
                            )
                        }
                        if (availableBuyLots.isEmpty()) {
                            AppSupportText("연결 가능한 매수 기록이 없습니다. 체결 내역을 갱신해 주세요.")
                        }
                    } else {
                        AppStatusText("매수 건 연결 완료")
                    }
                }
                order.message?.takeIf(String::isNotBlank)?.let { AppSupportText(it) }
                if (order.status == StockOrderStatus.UNKNOWN.name) {
                    AppPrimaryButton(
                        text = "KIS 주문내역 확인 후 처리",
                        onClick = { unknownToResolve = order },
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            }
        }
    }
}

private fun StockUiState.manualTradeProductOptions(): List<StockProductOption> =
    (ownedProductOptions() + orders.map { order ->
        StockProductOption(
            code = order.productCode,
            name = order.productName,
            description = "",
        )
    }).distinctBy(StockProductOption::code)

@Composable
private fun JournalMetric(label: String, value: String) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        Text(label, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Text(value, style = MaterialTheme.typography.titleSmall)
    }
}

private fun String.toKoreanOrderStatus(): String = when (this) {
    StockOrderStatus.SUBMITTED.name -> "접수·체결 확인 대기"
    StockOrderStatus.PARTIALLY_FILLED.name -> "일부 체결"
    StockOrderStatus.FILLED.name -> "전량 체결"
    StockOrderStatus.CANCELED.name -> "취소"
    StockOrderStatus.UNKNOWN.name -> "응답 불명확·KIS 직접 확인 필요"
    StockOrderStatus.REJECTED.name -> "미접수 또는 거절"
    else -> this
}
