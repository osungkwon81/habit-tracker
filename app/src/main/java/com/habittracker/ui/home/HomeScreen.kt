package com.habittracker.ui.home

import android.content.Context
import androidx.annotation.DrawableRes
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.data.exchange.ExchangeBalance
import com.habittracker.data.exchange.ExchangeCurrency
import com.habittracker.data.local.entity.ExchangeRateEntity
import com.habittracker.ui.components.AppErrorState
import com.habittracker.ui.components.AppHeroCard
import com.habittracker.ui.components.AppIconButton
import com.habittracker.ui.components.AppNavigationRow
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSectionHeader
import com.habittracker.ui.components.AppSpacing
import com.habittracker.ui.components.AppSummaryCard
import java.text.NumberFormat
import java.math.RoundingMode
import java.util.Locale
import java.time.LocalDate
import com.habittracker.ui.navigation.AppDestination
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import androidx.compose.foundation.lazy.items
import java.time.format.DateTimeFormatter
import androidx.compose.material3.TextButton
import androidx.compose.ui.semantics.Role

@Composable
fun HomeScreen(
    viewModel: HomeViewModel,
    onOpenDestination: (AppDestination) -> Unit,
) {
    // 화면이 STARTED 이상일 때만 Flow를 수집해 백그라운드의 불필요한 작업을 막는다.
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()
    var menuRefresh by remember { mutableStateOf(0) }
    LifecycleEventEffect(Lifecycle.Event.ON_RESUME) {
        viewModel.refreshToday()
        menuRefresh++
    }
    val today = LocalDate.now()

    AppScreen {
        item {
            AppHeroCard(
                title = "홈",
                status = today.format(DateTimeFormatter.ofPattern("yyyy년 M월 d일 EEEE", Locale.KOREA)),
                trailingAction = {
                    AppIconButton(AppDestination.CAMERA.iconRes, "카메라 열기", { onOpenDestination(AppDestination.CAMERA) })
                },
            )
        }
        item {
            WorkspaceSection(refresh = menuRefresh, onOpenDestination = onOpenDestination)
        }
        item {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    AppSectionHeader(title = "오늘 해야 할 일")
                }
                TextButton(onClick = { onOpenDestination(AppDestination.REMINDER) }) { Text("전체 보기") }
            }
        }
        val remindersError = uiState.remindersError
        when {
            uiState.remindersLoading -> item {
                com.habittracker.ui.components.AppLoadingCard("오늘 할 일을 불러오고 있습니다.")
            }
            remindersError != null -> item {
                AppErrorState(remindersError)
            }
            uiState.reminders.isEmpty() -> item {
                AppSummaryCard { Text("오늘 예정된 할 일이 없습니다.", style = MaterialTheme.typography.bodyMedium) }
            }
            else -> items(uiState.reminders, key = { "reminder-${it.id}" }) { reminder ->
                androidx.compose.material3.ListItem(
                    headlineContent = { Text(reminder.title, style = MaterialTheme.typography.titleMedium) },
                    supportingContent = {
                        Text("${reminder.remindAt.format(DateTimeFormatter.ofPattern("HH:mm"))} · ${reminder.repeatIntervalMinutes}분 간격으로 알림")
                    },
                    trailingContent = { com.habittracker.ui.components.AppChevron() },
                    modifier = Modifier.clip(MaterialTheme.shapes.large)
                        .clickable { onOpenDestination(AppDestination.REMINDER) },
                )
            }
        }
        item {
            HomeFinanceSection(viewModel, onOpenDestination)
        }
    }
}

@Composable
private fun HomeFinanceSection(viewModel: HomeViewModel, onOpenDestination: (AppDestination) -> Unit) {
    val stock by viewModel.stockAsset.collectAsStateWithLifecycle()
    val namuhStock by viewModel.namuhStockAsset.collectAsStateWithLifecycle()
    val card by viewModel.cardPayment.collectAsStateWithLifecycle()
    val previousCard by viewModel.previousCardPayment.collectAsStateWithLifecycle()
    val exchangeBalances by viewModel.exchangeBalances.collectAsStateWithLifecycle()
    val exchange by viewModel.exchangeRate.collectAsStateWithLifecycle()
    val yenExchange by viewModel.yenExchangeRate.collectAsStateWithLifecycle()
    val format = remember { NumberFormat.getNumberInstance(Locale.KOREA) }
    val dateFormat = remember { DateTimeFormatter.ofPattern("M월 d일") }
    val dateTimeFormat = remember { DateTimeFormatter.ofPattern("M월 d일 HH:mm") }
    Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
        AppSectionHeader(title = "내 금융")
        AppSummaryCard {
            AppNavigationRow(
                title = "주식 평가금액",
                subtitle = "한국투자증권 · " + stock.dashboardText {
                    "${format.format(it.valuationAmount)}원 · ${it.snapshotDate.format(dateFormat)} 기준"
                } + "\n나무증권 · " + namuhStock.dashboardText(emptyText = "계좌 연결 필요") { (amount, queriedAt) ->
                    "${format.format(amount)}원 · ${queriedAt.format(dateTimeFormat)} 조회"
                },
                onClick = { onOpenDestination(AppDestination.STOCK) },
            )
            AppNavigationRow(
                title = "카드 결제 예정",
                subtitle = "이번 결제 · " + card.dashboardText {
                    "${format.format(it.amount)}원 · ${it.useDate.format(dateFormat)} 기록"
                } + "\n전월 결제 · " + previousCard.dashboardText {
                    "${format.format(it.amount)}원 · ${it.useDate.format(dateFormat)} 기록"
                },
                onClick = { onOpenDestination(AppDestination.CARD) },
            )
            AppNavigationRow(
                title = "외화 자산",
                subtitle = exchangeBalances.exchangeAssetText(ExchangeCurrency.USD, exchange, format) + "\n" +
                    exchangeBalances.exchangeAssetText(ExchangeCurrency.JPY, yenExchange, format),
                onClick = { onOpenDestination(AppDestination.EXCHANGE) },
            )
        }
    }
}

private fun Result<List<ExchangeBalance>>?.exchangeAssetText(
    currency: ExchangeCurrency,
    quote: Result<ExchangeRateEntity?>?,
    format: NumberFormat,
): String = "${currency.name} · " + dashboardText { balances ->
    val balance = balances.firstOrNull { it.currency == currency } ?: return@dashboardText "저장된 내역 없음"
    val remaining = balance.remainingAmount
    val amount = format.format(remaining.setScale(2, RoundingMode.HALF_UP))
    if (remaining.signum() < 0) return@dashboardText "$amount · 잔액 확인 필요"
    val valuation = when {
        quote == null -> "원화 환산 중"
        quote.isFailure -> "환율 조회 실패"
        else -> {
            val rate = quote.getOrNull()?.rate?.toBigDecimalOrNull()?.takeIf { it.signum() > 0 }
            rate?.let {
                val won = remaining.multiply(it).divide(currency.unit.toBigDecimal()).setScale(0, RoundingMode.HALF_UP)
                "약 ${format.format(won)}원"
            } ?: "원화 환산액 없음"
        }
    }
    "$amount · $valuation"
}

private fun <T : Any> Result<T?>?.dashboardText(emptyText: String = "저장된 내역 없음", format: (T) -> String): String = when {
    this == null -> "불러오는 중"
    isFailure -> "조회 실패"
    else -> getOrNull()?.let(format) ?: emptyText
}

@Composable
private fun WorkspaceSection(
    refresh: Int,
    onOpenDestination: (AppDestination) -> Unit,
) {
    val context = LocalContext.current
    val defaultOrder = remember {
        val preferred = listOf(AppDestination.STOCK, AppDestination.CARD, AppDestination.LOTTO, AppDestination.PLANT, AppDestination.MEMO)
        preferred + AppDestination.entries.filter {
            it.parent == null && it !in preferred && it != AppDestination.HOME && it != AppDestination.MORE &&
                it != AppDestination.CAMERA && it != AppDestination.ENTRY && !AppDestination.NOTIFICATION_ASSISTANT.matches(it.route)
        }
    }
    var menuOrder by remember { mutableStateOf(defaultOrder.take(6)) }
    LaunchedEffect(context, refresh) {
        menuOrder = withContext(Dispatchers.IO) { HomeMenuUsageStore.currentOrder(context, defaultOrder).take(6) }
    }
    Column(verticalArrangement = Arrangement.spacedBy(AppSpacing.sm)) {
        AppSectionHeader(title = "빠른 실행")
        val actions = menuOrder.map { destination ->
            HomeQuickAction(
                id = destination.route,
                iconRes = destination.iconRes,
                title = destination.label,
                onClick = { onOpenDestination(destination) },
            )
        }
        val columnCount = if (androidx.compose.ui.platform.LocalDensity.current.fontScale > 1.3f) 2 else 3
        actions.chunked(columnCount).forEach { rowItems ->
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                rowItems.forEach { action ->
                    QuickActionCard(action, modifier = Modifier.weight(1f))
                }
                if (rowItems.size < columnCount) Box(Modifier.weight(1f))
            }
        }
    }
}

private data class HomeQuickAction(
    val id: String,
    @DrawableRes val iconRes: Int,
    val title: String,
    val onClick: () -> Unit,
)

internal object HomeMenuUsageStore {
    private const val preferencesName = "home-quick-menu-usage"
    private const val dayPrefix = "screen-day-"

    fun currentOrder(context: Context, defaultOrder: List<AppDestination>): List<AppDestination> {
        val values = context.applicationContext.getSharedPreferences(preferencesName, Context.MODE_PRIVATE).all
        val today = LocalDate.now()
        val groupedDestinations = AppDestination.entries.groupBy { destination ->
            var main = destination
            while (main.parent != null) main = requireNotNull(main.parent)
            main
        }
        val counts = defaultOrder.associateWith { destination ->
            (0L..6L).sumOf { offset ->
                groupedDestinations[destination].orEmpty().sumOf { child ->
                    (values["$dayPrefix${today.minusDays(offset)}|${child.route}"] as? Int ?: 0).toLong()
                }
            }
        }
        return defaultOrder.sortedByDescending { counts.getValue(it) }
    }

    fun recordVisit(context: Context, destination: AppDestination) {
        if (destination == AppDestination.HOME || destination == AppDestination.MORE) return
        val preferences = context.applicationContext.getSharedPreferences(preferencesName, Context.MODE_PRIVATE)
        val today = LocalDate.now()
        val key = "$dayPrefix$today|${destination.route}"
        val editor = preferences.edit().putInt(key, preferences.getInt(key, 0) + 1)
        val cutoff = today.minusDays(6).toString()
        preferences.all.keys.filter {
            it.startsWith(dayPrefix) && it.removePrefix(dayPrefix).substringBefore('|') < cutoff
        }.forEach(editor::remove)
        editor.apply()
    }
}

@Composable
private fun QuickActionCard(
    action: HomeQuickAction,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier.clip(MaterialTheme.shapes.medium)
            .background(MaterialTheme.colorScheme.surface)
            .clickable(role = Role.Button, onClick = action.onClick)
            .padding(vertical = AppSpacing.compact, horizontal = AppSpacing.xxs),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(AppSpacing.xs),
    ) {
        FeatureIcon(action = action, size = 40)
        Text(action.title, style = MaterialTheme.typography.labelLarge,
            color = MaterialTheme.colorScheme.onSurface, textAlign = TextAlign.Center)
    }
}

@Composable
private fun FeatureIcon(action: HomeQuickAction, size: Int) {
    com.habittracker.ui.components.AppFeatureIcon(action.id, action.iconRes, Modifier.size(size.dp))
}
