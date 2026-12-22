package com.habittracker.ui.stock

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.ui.Alignment
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.data.stock.StockBroker
import com.habittracker.ui.components.AppLoadingCard
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSecondaryButton
import com.habittracker.ui.components.AppSectionCard
import com.habittracker.ui.components.AppSpacing
import com.habittracker.ui.components.AppSupportText

@Composable
internal fun StockPortfolioScreen(viewModel: StockViewModel, namuh: NamuhViewModel? = null) {
    val uiState = viewModel.accountState(namuh)
    val broker = if (namuh == null) StockBroker.KIS else StockBroker.NAMUH
    StockStatusDialog(uiState, viewModel::clearStatusMessage)

    LaunchedEffect(uiState.isConfigSaved) {
        if (namuh == null && uiState.isConfigSaved) viewModel.loadPortfolioData()
    }
    val loading = if (namuh == null) uiState.isLoadingPortfolio else uiState.isLoadingOwnedStocks
    val loadIssue = namuh?.state?.collectAsStateWithLifecycle()?.value?.loadError
    AppScreen {
        item { StockPageHeader(broker, "보유 주식") }
        if (loading) item { AppLoadingCard("보유 주식을 확인하고 있습니다.") }
        if (loadIssue != null) item { AppSupportText(loadIssue) }
        if (!uiState.isConfigSaved) item { AppSupportText("계좌·안전 설정에서 실전 계좌를 연결해 주세요.") }
        item {
            AppSectionCard {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        StockSectionTitle(if (!loading && loadIssue == null && uiState.isConfigSaved) "보유 ${uiState.ownedStocks.size}종목" else "보유 종목")
                    }
                    StockRefreshIconButton(
                        isLoading = loading,
                        onClick = { if (namuh == null) viewModel.loadPortfolioData(forceRefresh = true) else namuh.refresh() },
                        enabled = uiState.isConfigSaved && !loading, label = "체결·현재가 갱신",
                    )
                }
                uiState.ownedStocks.forEachIndexed { index, stock ->
                    if (index > 0) {
                        androidx.compose.material3.HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                    }
                    Row(
                        Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(AppSpacing.sm),
                        verticalAlignment = Alignment.Top,
                    ) {
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                            Text(stock.productName, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                            Text("${stock.productCode} · ${stock.quantity}주", style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Column(Modifier.weight(1f), horizontalAlignment = Alignment.End,
                            verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                            Text("현재가", style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.onSurfaceVariant)
                            Text(stock.currentPrice.toWon(), style = MaterialTheme.typography.titleLarge,
                                textAlign = TextAlign.End)
                            Text("평균단가 ${stock.averagePrice.toWon()}", style = MaterialTheme.typography.bodySmall,
                                textAlign = TextAlign.End, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                }
                if (uiState.isConfigSaved && !loading && loadIssue == null && uiState.ownedStocks.isEmpty()) {
                    AppSupportText("조회된 보유 종목이 없습니다.")
                }
            }
        }
        if (namuh != null) return@AppScreen
        item { StockSectionTitle("매수 주문별 수익률") }
        if (uiState.buyLotRows.isEmpty() && !uiState.isLoadingPortfolio) {
            item {
                AppSectionCard {
                    AppSupportText("오늘 이후 동기화된 KIS 매수 체결이나 수동 입력 기록이 없습니다. 기존 보유분은 KIS가 제공하는 평균단가로 위에서 표시됩니다.")
                }
            }
        }
        items(
            count = uiState.buyLotRows.size,
            key = { index -> uiState.buyLotRows[index].order.id },
        ) { index ->
            val row = uiState.buyLotRows[index]
            val order = row.order
            val lotRule = uiState.exitRules.firstOrNull { it.buyOrderId == order.id }
            AppSectionCard {
                Text(
                    "${order.productName} (${order.productCode})",
                    style = MaterialTheme.typography.titleMedium,
                )
                Text(
                    "${order.orderDate} ${order.orderTime} · 주문번호 ${order.orderNumber}",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                Text(
                    "매수 ${order.filledQuantity}주 · 잔여 ${order.remainingQuantity}주",
                    style = MaterialTheme.typography.bodyLarge,
                )
                Text(
                    if (order.remainingQuantity > 0L) {
                        "매수 체결가 ${(order.filledAveragePrice ?: order.referencePrice).toWon()} · 현재가 ${row.currentPrice.toWon()}"
                    } else {
                        "매수 체결가 ${(order.filledAveragePrice ?: order.referencePrice).toWon()}"
                    },
                    style = MaterialTheme.typography.bodyMedium,
                )
                if (order.remainingQuantity > 0L) {
                    Text(
                        "잔여 수익률 ${row.estimatedReturnPercent?.toPercent() ?: "-"}",
                        style = MaterialTheme.typography.titleSmall,
                        color = when {
                            (row.estimatedReturnPercent ?: 0.0) > 0.0 -> MaterialTheme.colorScheme.primary
                            (row.estimatedReturnPercent ?: 0.0) < 0.0 -> MaterialTheme.colorScheme.error
                            else -> MaterialTheme.colorScheme.onSurface
                        },
                    )
                    if (lotRule != null) {
                        AppSupportText(
                            "자동 매도 목표 +${lotRule.triggerValue}% · ${when {
                                !lotRule.enabled -> "규칙 중지됨"
                                !uiState.safetyConfig.monitoringEnabled -> "모니터링 시작 필요"
                                !uiState.safetyConfig.automaticOrderEnabled -> "자동 주문 실행 켜기 필요"
                                else -> "감시 중"
                            }}",
                        )
                    }
                }
                if (row.soldQuantity > 0L) {
                    Text(
                        "매도 완료 ${row.soldQuantity}주 · 평균 체결가 ${row.realizedAverageSellPrice.toWon()}",
                        style = MaterialTheme.typography.bodyMedium,
                    )
                    Text(
                        "실현손익 ${row.realizedProfit.toWon()} · 실현 수익률 ${row.realizedReturnPercent?.toPercent() ?: "-"}",
                        style = MaterialTheme.typography.titleSmall,
                        color = when {
                            (row.realizedProfit ?: 0L) > 0L -> MaterialTheme.colorScheme.primary
                            (row.realizedProfit ?: 0L) < 0L -> MaterialTheme.colorScheme.error
                            else -> MaterialTheme.colorScheme.onSurface
                        },
                    )
                }
            }
        }
        item {
            AppSupportText("잔여 수익률은 현재가 기준이고, 매도 완료분은 실제 매도 체결가로 고정됩니다. 세금·수수료는 반영하지 않습니다.")
        }
    }
}
