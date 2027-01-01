package com.habittracker.ui.lotto

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.sizeIn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.HorizontalDivider
import com.habittracker.ui.components.AppOutlinedTextField as OutlinedTextField
import androidx.compose.material3.Surface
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
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.compositeOver
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import com.habittracker.data.local.model.LottoPeriodStatRow
import com.habittracker.data.lotto.PensionLabComparison
import com.habittracker.data.lotto.PensionLabRound
import com.habittracker.data.lotto.PensionLabVersion
import com.habittracker.data.lotto.PensionLabSet
import com.habittracker.data.lotto.PensionLabTotals
import com.habittracker.data.lotto.PensionLotteryPrizeRank
import com.habittracker.ui.digitsOnly
import com.habittracker.ui.components.AppActionNotice
import com.habittracker.ui.components.AppDatePicker
import com.habittracker.ui.components.AppEmptyCard
import com.habittracker.ui.components.AppLoadingCard
import com.habittracker.ui.components.AppSaveButton
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSectionCard
import com.habittracker.ui.components.AppSectionHeader
import com.habittracker.ui.components.AppSecondaryButton
import com.habittracker.ui.components.AppSelectableChip
import com.habittracker.ui.components.AppSpacing
import com.habittracker.ui.navigation.AppDestination
import com.habittracker.ui.components.AppStatusText
import com.habittracker.ui.components.AppSupportText
import com.habittracker.ui.components.AppTableRow
import java.time.LocalDate
import kotlin.math.roundToInt

private val PensionStatHighBackground = Color(0xFFFFE1D6)
private val PensionStatHighText = Color(0xFF8A2D13)
private val PensionStatLowBackground = Color(0xFFDCEBFF)
private val PensionStatLowText = Color(0xFF174E80)
// 동행복권 연금720+ 추첨 결과의 왼쪽부터 자리별 테두리 색상.
private val PensionPositionColors = listOf(
    Color(0xFFDE4C0E), Color(0xFFF08200), Color(0xFFF3C00F),
    Color(0xFF2A9BDB), Color(0xFFA87AD7), Color(0xFFADB0BA),
)

@Composable
fun PensionLotteryScreen(
    viewModel: PensionLotteryViewModel,
    onBackToLotteryHome: () -> Unit,
    onOpenDestination: (AppDestination) -> Unit,
    initialTab: PensionLotteryTab? = null,
) {
    androidx.compose.runtime.LaunchedEffect(viewModel, initialTab) {
        initialTab?.let(viewModel::initializeMenuTab)
    }
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()
    val laboratory = if (uiState.selectedTab == PensionLotteryTab.LAB) {
        viewModel.laboratory.collectAsStateWithLifecycle().value
    } else null
    val officialSyncStatus by viewModel.officialSyncStatus.collectAsStateWithLifecycle()
    val isOfficialSyncing by viewModel.isOfficialSyncing.collectAsStateWithLifecycle()
    var showManualDraw by rememberSaveable { mutableStateOf(false) }
    var showPositionScores by rememberSaveable { mutableStateOf(false) }
    AppActionNotice(uiState.statusMessage, viewModel::clearStatusMessage)

    AppScreen {
        if (uiState.selectedTab != PensionLotteryTab.LAB) {
            item {
                LotteryScreenHeader(
                    lottery = AppDestination.PENSION_LOTTO,
                    latestRoundNo = uiState.latestRoundNo,
                )
            }
        }
        item {
            PensionLotteryTabSelector(
                selectedTab = uiState.selectedTab,
                onSelect = viewModel::selectTab,
                onOpenDestination = onOpenDestination,
            )
        }

        when (uiState.selectedTab) {
            PensionLotteryTab.LAB -> {
                if (laboratory == null) {
                    item { AppLoadingCard("실험 기록 불러오는 중") }
                } else {
                    laboratory.issue?.let { item { AppStatusText(it) } }
                    laboratory.comparisons.forEach { comparison ->
                        if (comparison.count > 0) item { PensionLaboratorySummary(comparison) }
                        val latestResult = comparison.rounds.firstOrNull { it.draw != null }
                        items(comparison.rounds, key = { "lab-${it.round}" }) { row ->
                            if (row.round == latestResult?.round) {
                                AppTableRow(listOf("회차", "실제 구매") + row.version.visible.map { it.label }, header = true)
                            }
                            PensionLaboratoryRound(row, showMethods = comparison.count == 0)
                        }
                    }
                }
            }

            PensionLotteryTab.INPUT -> {
                item {
                    LotterySyncStatusCard(
                        product = com.habittracker.data.lotto.LotteryProduct.PENSION_720,
                        status = officialSyncStatus,
                        isSyncing = isOfficialSyncing,
                        onSyncNow = viewModel::syncOfficialDrawsNow,
                    )
                }
                item {
                    AppSecondaryButton(text = if (showManualDraw) "당첨번호 직접 입력 접기" else "당첨번호 직접 입력",
                        onClick = { showManualDraw = !showManualDraw })
                }
                if (showManualDraw) item {
                    PensionLotteryInputCard(
                        roundInput = uiState.roundInput,
                        groupInput = uiState.groupInput,
                        numberInputs = uiState.numberInputs,
                        statusMessage = uiState.statusMessage,
                        onRoundChange = viewModel::updateRoundInput,
                        onGroupChange = viewModel::updateGroupInput,
                        onNumberChange = viewModel::updateNumberInput,
                        onSave = viewModel::saveDraw,
                    )
                }
                item {
                    AppSectionHeader(
                        title = "최근 당첨번호",
                    )
                }
                if (uiState.recentDraws.isEmpty()) {
                    item { AppEmptyCard("저장된 연금복권 당첨번호가 없습니다.") }
                } else {
                    items(uiState.recentDraws, key = { draw -> draw.roundNo }) { draw ->
                        PensionLotteryDrawCard(
                            draw = draw,
                        )
                    }
                    if (uiState.hasMoreRecentDraws) {
                        item(key = "recent-draw-page-${uiState.recentDraws.size}") {
                            LaunchedEffect(uiState.recentDraws.size) {
                                viewModel.loadMoreRecentDraws()
                            }
                            Text(
                                text = "다음 회차를 불러오는 중입니다.",
                                modifier = Modifier.fillMaxWidth(),
                                textAlign = TextAlign.Center,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    }
                }
            }

            PensionLotteryTab.MATCH -> {
                item {
                    PensionLotteryMatchInputCard(
                        selectedRange = uiState.selectedRange,
                        numberInput = uiState.matchNumberInput,
                        onRangeSelect = viewModel::selectRange,
                        onNumberChange = viewModel::updateMatchNumberInput,
                    )
                }
                if (uiState.matchNumberInput.length != 6) {
                    item { AppEmptyCard("확인할 6자리 번호를 입력해 주세요.") }
                } else {
                    item {
                        MatchSummaryCard(
                            totalDrawCount = uiState.totalDrawCount,
                            exactMatchRounds = uiState.exactMatchRounds,
                        )
                    }
                    item {
                        PensionLotteryMatchScoreCard(
                            winningNumber = uiState.matchNumberInput,
                            selectedRange = uiState.selectedRange,
                            digitScores = uiState.matchDigitScores,
                        )
                    }
                    items(uiState.matchResults, key = { result -> result.draw.roundNo }) { result ->
                        PensionLotteryMatchCard(result)
                    }
                }
            }

            PensionLotteryTab.STATS, PensionLotteryTab.SCORE -> {
                item { PensionLotteryRangeCard(uiState.selectedRange, viewModel::selectRange) }
                item { PensionLotteryDuplicateStatsCard(uiState.duplicateStats) }
                item {
                    PensionLotteryScoreBandStatsCard(uiState.sixteenWeekScoreBandStats, uiState.sixteenWeekScoreBandDrawCount)
                }
                item {
                    PensionLotteryZeroScoreCountStatsCard(uiState.sixteenWeekZeroScoreCountStats, uiState.sixteenWeekScoreBandDrawCount)
                }
                items(uiState.positionStats, key = { stat -> "frequency-${stat.position}" }) { stat ->
                    PensionLotteryPositionStatsCard(stat)
                }
                item {
                    AppSecondaryButton(text = if (showPositionScores) "자리별 점수 접기" else "자리별 점수 상세",
                        onClick = { showPositionScores = !showPositionScores })
                }
                if (showPositionScores) {
                item {
                    AppSectionCard {
                        AppSectionHeader(
                            title = "점수 계산 기준",
                            subtitle = "선택 구간의 최신 회차는 구간 수만큼, 이전 회차는 1점씩 낮춰 가장 오래된 회차를 1점으로 계산합니다.",
                        )
                    }
                }
                items(uiState.positionScores, key = { score -> "score-${score.position}" }) { score ->
                    PensionLotteryPositionScoreCard(score)
                }
                }
            }

            PensionLotteryTab.PURCHASE -> {
                item {
                    PensionLotteryPurchaseSection(onSave = viewModel::savePurchase)
                }
                if (uiState.purchaseResults.isEmpty()) {
                    item { AppEmptyCard("연금복권 구입 이력이 없습니다.") }
                } else {
                    val purchaseGroups = uiState.purchaseResults
                        .groupBy { result -> result.purchase.roundNo }
                        .entries
                        .sortedByDescending { entry -> entry.key }
                    itemsIndexed(purchaseGroups, key = { _, entry -> entry.key ?: 0 }) { index, entry ->
                        if (index == purchaseGroups.lastIndex && uiState.canLoadMorePurchases) {
                            LaunchedEffect(entry.key, uiState.purchaseResults.size) {
                                viewModel.loadMorePurchases()
                            }
                        }
                        PensionLotteryPurchaseRoundCard(results = entry.value, onDelete = viewModel::deletePurchase)
                    }
                }
            }

            PensionLotteryTab.WINNING -> {
                item {
                    LotteryWinningSection(
                        lotteryName = "연금복권",
                        defaultRoundNo = uiState.latestRoundNo,
                        onSave = viewModel::saveWinning,
                    )
                }
                if (uiState.winnings.isEmpty()) {
                    item { AppEmptyCard("연금복권 당첨 이력이 없습니다.") }
                } else {
                    itemsIndexed(uiState.winnings, key = { _, winning -> winning.id }) { index, winning ->
                        if (index == uiState.winnings.lastIndex && uiState.canLoadMoreWinnings) {
                            LaunchedEffect(winning.id, uiState.winnings.size) {
                                viewModel.loadMoreWinnings()
                            }
                        }
                        LotteryWinningCard(winning = winning, onDelete = viewModel::deleteWinning)
                    }
                }
            }

            PensionLotteryTab.ACCOUNTING_STATS -> {
                item {
                    PensionLotteryAccountingStatsSection(
                        totalPurchase = uiState.totalPurchaseAmount,
                        totalWinning = uiState.totalWinningAmount,
                        selectedRange = uiState.selectedAccountingStatsRange,
                        stats = uiState.accountingStats,
                        onSelectRange = viewModel::selectAccountingStatsRange,
                    )
                }
            }
        }
    }
}

@Composable
private fun PensionLotteryTabSelector(
    selectedTab: PensionLotteryTab,
    onSelect: (PensionLotteryTab) -> Unit,
    onOpenDestination: (AppDestination) -> Unit,
) {
    val destinations = remember {
        mapOf(
            PensionLotteryTab.LAB to AppDestination.PENSION_LOTTO_LAB,
            PensionLotteryTab.PURCHASE to AppDestination.PENSION_LOTTO_PURCHASE,
            PensionLotteryTab.WINNING to AppDestination.PENSION_LOTTO_WINNING,
            PensionLotteryTab.ACCOUNTING_STATS to AppDestination.PENSION_LOTTO_STATS,
            PensionLotteryTab.INPUT to AppDestination.PENSION_LOTTO_DRAW,
            PensionLotteryTab.MATCH to AppDestination.PENSION_LOTTO_MATCH,
            PensionLotteryTab.STATS to AppDestination.PENSION_LOTTO_PATTERN,
        )
    }
    LotterySectionNavigation(
        lottery = AppDestination.PENSION_LOTTO,
        selected = destinations.getValue(if (selectedTab == PensionLotteryTab.SCORE) PensionLotteryTab.STATS else selectedTab),
        onSelect = { destination ->
            val tab = destinations.entries.firstOrNull { it.value == destination }?.key
            if (tab != null) onSelect(tab) else onOpenDestination(destination)
        },
    )
}

@Composable
private fun PensionLaboratorySummary(report: PensionLabComparison) {
    val columns = listOf(report.purchases) + report.version.visible.map { report.totals.getValue(it) }
    val title = if (report.version == PensionLabVersion.CURRENT) "누적" else "이전 실험 ${report.version.number}차"
    AppSectionCard {
        Text("$title ${report.count}회", style = MaterialTheme.typography.titleMedium)
        PensionLabTable("구분", report.version, showMethods = true) {
            PensionLabCountRow("세트 수", columns) { it.setCount.toString() }
            PensionLabCountRow("당첨/전체", columns) { "${it.winningRounds}/${it.roundCount}" }
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
            PensionLotteryPrizeRank.entries.filter { it != PensionLotteryPrizeRank.SECOND }.forEach { rank ->
                PensionLabCountRow(rank.label, columns) { (it.byRank[rank] ?: 0).toString() }
            }
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
            PensionLabCountRow("5자리 일치", columns) { it.exactFive.toString() }
            PensionLabCountRow("4자리 일치", columns) { it.exactFour.toString() }
        }
        if (report.bonusPending > 0) AppSupportText("보너스 미확인 ${report.bonusPending}회")
    }
}

@Composable
private fun PensionLabTable(first: String, version: PensionLabVersion, showMethods: Boolean, content: @Composable () -> Unit) {
    val minimum = (320 * LocalDensity.current.fontScale).dp
    BoxWithConstraints(Modifier.fillMaxWidth()) {
        val tableWidth = maxOf(maxWidth, minimum)
        Row(Modifier.horizontalScroll(rememberScrollState())) {
            Column(Modifier.width(tableWidth), verticalArrangement = Arrangement.spacedBy(AppSpacing.xs)) {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Text(first, modifier = Modifier.weight(1f), style = MaterialTheme.typography.labelLarge)
                    Text("실제 구매", modifier = Modifier.weight(1f), textAlign = TextAlign.Center,
                        style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
                    version.visible.forEach { method ->
                        Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                            Text(method.label, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
                            if (showMethods) {
                                Text(method.description, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                    }
                }
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                content()
            }
        }
    }
}

@Composable
private fun PensionLabCountRow(label: String, columns: List<PensionLabTotals>, value: (PensionLabTotals) -> String) {
    Row(Modifier.fillMaxWidth()) {
        Text(label, modifier = Modifier.weight(1f), style = MaterialTheme.typography.bodyMedium)
        columns.forEach { totals ->
            val text = if (totals.roundCount == 0) "—" else value(totals)
            val empty = text == "—" || text == "0" || text.startsWith("0/")
            Text(text, modifier = Modifier.weight(1f), textAlign = TextAlign.Center,
                style = MaterialTheme.typography.bodyMedium,
                color = if (empty) MaterialTheme.colorScheme.onSurfaceVariant else MaterialTheme.colorScheme.primary,
                fontWeight = if (empty) FontWeight.Normal else FontWeight.SemiBold)
        }
    }
}

@Composable
private fun PensionLaboratoryRound(row: PensionLabRound, showMethods: Boolean) {
    val draw = row.draw
    var expanded by rememberSaveable(row.round, draw != null) { mutableStateOf(draw == null && showMethods) }
    val arrow = if (expanded) "▴" else "▾"
    val toggle = Modifier.fillMaxWidth()
        .clickable(
            role = Role.Button,
            onClickLabel = if (expanded) "번호 접기" else "세트별 번호 보기",
            onClick = { expanded = !expanded },
        )
        .semantics { stateDescription = if (expanded) "펼침" else "접힘" }
        .sizeIn(minHeight = 48.dp)
    if (draw == null) {
        Row(toggle, horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
            val label = if (row.version != PensionLabVersion.CURRENT) "이전 실험 · 결과 대기" else "결과 대기"
            Text("${row.round}회 · $label", style = MaterialTheme.typography.titleMedium)
            Text("번호 $arrow", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
        }
    } else {
        val purchase = if (row.purchases.isEmpty()) "미기록" else pensionLabRanks(row.purchases)
        AppTableRow(
            values = listOf("${row.round} $arrow", purchase) + row.version.visible.map { pensionLabRanks(row.sets.getValue(it)) },
            modifier = toggle,
        )
    }
    if (!expanded) return
    AppSectionCard {
        if (draw != null) {
            AppSupportText("${draw.groupNo}조 ${draw.winningNumber} · 보너스 ${draw.bonusNumber ?: "미확인"}")
        }
        val match = SpanStyle(color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
        val columns = listOf(row.purchases) + row.version.visible.map { row.sets.getValue(it) }
        PensionLabTable("세트", row.version, showMethods) {
            repeat(columns.maxOf { it.size }) { index ->
                Row(Modifier.fillMaxWidth().padding(vertical = AppSpacing.xs)) {
                    Text("${index + 1}세트", modifier = Modifier.weight(1f), style = MaterialTheme.typography.bodyMedium)
                    columns.forEach { sets ->
                        val set = sets.getOrNull(index)
                        Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                            if (set == null) {
                                Text("—", color = MaterialTheme.colorScheme.onSurfaceVariant)
                            } else {
                                Text(buildAnnotatedString {
                                    set.number.forEachIndexed { p, digit ->
                                        if (draw != null && draw.winningNumber[p] == digit) {
                                            withStyle(match) { append(digit) }
                                        } else append(digit)
                                    }
                                }, fontFamily = FontFamily.Monospace, style = MaterialTheme.typography.bodyLarge)
                                if (draw != null) PensionLabSetResult(set)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun PensionLabSetResult(set: PensionLabSet) {
    val rank = set.rank?.label
    val count = "${set.positions}/6"
    Text(
        text = if (rank == null) count else "$rank · $count",
        modifier = Modifier.clearAndSetSemantics {
            contentDescription = "${rank ?: "미당첨"}, ${set.positions}자리 일치"
        },
        style = MaterialTheme.typography.bodySmall,
        color = if (rank == null) MaterialTheme.colorScheme.onSurfaceVariant else MaterialTheme.colorScheme.primary,
    )
}

private fun pensionLabRanks(sets: List<PensionLabSet>): String {
    val counts = sets.mapNotNull { it.rank }.groupingBy { it }.eachCount()
    return PensionLotteryPrizeRank.entries.mapNotNull { rank ->
        counts[rank]?.let { "${rank.label}×$it" }
    }.joinToString("\n").ifEmpty { "미당첨" }
}

@Composable
private fun PensionLotteryPurchaseSection(
    onSave: (String, String, () -> Unit) -> Unit,
) {
    var purchaseDate by rememberSaveable { mutableStateOf(LocalDate.now().toString()) }
    var purchaseNumber by remember { mutableStateOf("") }
    var showDatePicker by rememberSaveable { mutableStateOf(false) }

    if (showDatePicker) {
        AppDatePicker(
            initialDate = runCatching { LocalDate.parse(purchaseDate) }.getOrNull(),
            onDismiss = { showDatePicker = false },
            onSelect = { date ->
                purchaseDate = date.toString()
                showDatePicker = false
            },
        )
    }

    AppSectionCard {
        AppSectionHeader(
            title = "연금복권 구입 번호 입력",
            subtitle = "6자리 번호를 1~5조 전체로 구입하며 금액은 5,000원으로 자동 계산됩니다.",
        )
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            OutlinedTextField(
                value = purchaseDate,
                onValueChange = { purchaseDate = it },
                modifier = Modifier.weight(1f),
                label = { Text("구입일") },
                singleLine = true,
            )
            AppSecondaryButton(text = "달력", onClick = { showDatePicker = true })
        }
        OutlinedTextField(
            value = purchaseNumber,
            onValueChange = { purchaseNumber = it.digitsOnly().take(6) },
            modifier = Modifier.fillMaxWidth(),
            label = { Text("구입 번호 (6자리)") },
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
            singleLine = true,
        )
        Text(
            text = "구입 금액 ${formatWon(5_000L)} · 1~5조 전체",
            color = PensionStatHighText,
            fontWeight = FontWeight.SemiBold,
        )
        AppSaveButton(
            text = "구입 번호 저장",
            onClick = {
                onSave(purchaseDate, purchaseNumber) {
                    purchaseNumber = ""
                }
            },
            modifier = Modifier.fillMaxWidth(),
            enabled = purchaseNumber.length == 6,
        )
    }
}

@Composable
private fun PensionLotteryPurchaseRoundCard(
    results: List<PensionLotteryPurchaseResult>,
    onDelete: (Long) -> Unit,
) {
    val first = results.firstOrNull() ?: return
    val draw = first.draw
    val hasWinningPurchase = results.any { result -> result.prizeHits.isNotEmpty() }
    val resultLabel = when {
        draw == null -> "추첨 전"
        hasWinningPurchase -> "당첨 있음"
        draw.bonusNumber == null -> "보너스 확인 필요"
        else -> "미당첨"
    }
    val resultColor = if (hasWinningPurchase) {
        PensionStatHighText
    } else {
        MaterialTheme.colorScheme.onSurfaceVariant
    }

    AppSectionCard {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("${first.purchase.roundNo}회차", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
            Text(
                text = resultLabel,
                modifier = Modifier.weight(1f),
                color = resultColor,
                fontWeight = FontWeight.SemiBold,
                textAlign = TextAlign.End,
            )
        }
        Text(
            text = "${results.size}건 · ${formatWon(results.sumOf { result -> result.purchase.amount.toLong() })}",
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            style = MaterialTheme.typography.bodySmall,
        )
        draw?.let { winningDraw ->
            Column(
                modifier = Modifier.fillMaxWidth().padding(vertical = AppSpacing.xs),
                verticalArrangement = Arrangement.spacedBy(AppSpacing.compact),
            ) {
                Text("1등 당첨 번호 · ${winningDraw.groupNo}조", fontWeight = FontWeight.SemiBold)
                PensionLotteryNumberRow(winningDraw.winningNumber)
            }
        }
        results.forEach { result ->
            val purchase = result.purchase
            val purchaseNumber = purchase.pensionNumber
            if (purchaseNumber == null) {
                LotteryPurchaseCard(
                    purchase = purchase,
                    onDelete = onDelete,
                    showDelete = draw == null,
                )
            } else {
                val mainMatchedPositions = when {
                    result.draw == null || result.mainMatchingSuffixLength == 0 -> emptySet()
                    else -> (purchaseNumber.length - result.mainMatchingSuffixLength until purchaseNumber.length).toSet()
                }
                val highlightedPositions = if (result.isBonusMatch) purchaseNumber.indices.toSet() else mainMatchedPositions
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        text = purchase.purchaseDate.toString(),
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.bodySmall,
                    )
                    if (draw == null) {
                        AppSecondaryButton(text = "삭제", onClick = { onDelete(purchase.id) })
                    }
                }
                PensionLotteryNumberRow(purchaseNumber, highlightedPositions = highlightedPositions)
                if (result.prizeHits.isNotEmpty()) {
                    Text(
                        text = result.prizeHits.joinToString(" · ") { hit -> "${hit.rank.label} ${hit.ticketCount}매" },
                        modifier = Modifier.fillMaxWidth(),
                        color = PensionStatHighText,
                        fontWeight = FontWeight.SemiBold,
                        textAlign = TextAlign.End,
                    )
                }
            }
        }
    }
}

@Composable
private fun PensionLotteryAccountingStatsSection(
    totalPurchase: Long,
    totalWinning: Long,
    selectedRange: LotteryAccountingStatsRange,
    stats: List<LottoPeriodStatRow>,
    onSelectRange: (LotteryAccountingStatsRange) -> Unit,
) {
    val net = totalWinning - totalPurchase
    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        AppSectionCard {
            AppSectionHeader(title = "연금복권 구입/당첨 요약")
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                StatMiniCard(title = "구입", value = formatWon(totalPurchase), modifier = Modifier.weight(1f))
                StatMiniCard(title = "당첨", value = formatWon(totalWinning), modifier = Modifier.weight(1f))
                StatMiniCard(title = "손익", value = formatWon(net), modifier = Modifier.weight(1f))
            }
            AppSupportText("자동 등록 당첨금은 공식 세전 일시 지급액 기준입니다.")
        }
        AppSectionCard {
            AppSectionHeader(title = "연금복권 ${selectedRange.label} 흐름")
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                LotteryAccountingStatsRange.entries.forEach { range ->
                    AppSelectableChip(
                        label = range.label,
                        selected = selectedRange == range,
                        onClick = { onSelectRange(range) },
                    )
                }
            }
            if (stats.isEmpty()) {
                Text(
                    text = "연금복권 통계 데이터가 없습니다.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            } else {
                val maxValue = stats.maxOf { row ->
                    maxOf(row.purchaseAmount, row.winningAmount, 1L)
                }.toFloat()
                stats.sortedByDescending(LottoPeriodStatRow::period).forEach { row ->
                    Text(
                        text = formatPensionStatsPeriod(row.period, selectedRange),
                        fontWeight = FontWeight.SemiBold,
                    )
                    AmountBar(
                        label = "구입 합계 ${formatWon(row.purchaseAmount)}",
                        ratio = row.purchaseAmount / maxValue,
                        color = PensionStatLowText,
                    )
                    AmountBar(
                        label = "당첨 합계 ${formatWon(row.winningAmount)}",
                        ratio = row.winningAmount / maxValue,
                        color = PensionStatHighText,
                    )
                }
            }
        }
    }
}

private fun formatPensionStatsPeriod(period: String, range: LotteryAccountingStatsRange): String {
    if (range != LotteryAccountingStatsRange.WEEKLY) return formatStatsPeriod(period, range)

    val drawDate = runCatching { LocalDate.parse(period) }.getOrNull() ?: return period
    val previousDrawDate = drawDate.minusWeeks(1)
    return "${previousDrawDate.monthValue}/${previousDrawDate.dayOfMonth} ~ " +
        "${drawDate.monthValue}/${drawDate.dayOfMonth}"
}

@Composable
private fun PensionLotteryInputCard(
    roundInput: String,
    groupInput: String,
    numberInputs: List<String>,
    statusMessage: String?,
    onRoundChange: (String) -> Unit,
    onGroupChange: (String) -> Unit,
    onNumberChange: (Int, String) -> Unit,
    onSave: () -> Unit,
) {
    val numberFocusRequesters = remember { List(6) { FocusRequester() } }
    AppSectionCard {
        AppSectionHeader(title = "1등 당첨번호 입력", subtitle = "조는 공식 기록용이며 분석은 6자리 번호만 사용합니다.")
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
            OutlinedTextField(
                value = roundInput,
                onValueChange = onRoundChange,
                label = { Text("회차") },
                modifier = Modifier.weight(1f),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                singleLine = true,
            )
            OutlinedTextField(
                value = groupInput,
                onValueChange = onGroupChange,
                label = { Text("조(기록용)") },
                modifier = Modifier.weight(1f),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                singleLine = true,
            )
        }
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.fillMaxWidth()) {
            numberInputs.forEachIndexed { index, value ->
                OutlinedTextField(
                    value = value,
                    onValueChange = { input ->
                        onNumberChange(index, input)
                        if (input.any(Char::isDigit) && index < numberFocusRequesters.lastIndex) {
                            numberFocusRequesters[index + 1].requestFocus()
                        }
                    },
                    label = { Text("${index + 1}") },
                    modifier = Modifier
                        .weight(1f)
                        .focusRequester(numberFocusRequesters[index]),
                    keyboardOptions = KeyboardOptions(
                        keyboardType = KeyboardType.Number,
                        imeAction = if (index < numberFocusRequesters.lastIndex) ImeAction.Next else ImeAction.Done,
                    ),
                    keyboardActions = KeyboardActions(
                        onNext = {
                            if (index < numberFocusRequesters.lastIndex) {
                                numberFocusRequesters[index + 1].requestFocus()
                            }
                        },
                    ),
                    singleLine = true,
                    textStyle = MaterialTheme.typography.titleMedium.copy(textAlign = TextAlign.Center),
                )
            }
        }
        AppSaveButton(text = "1등 번호 저장", onClick = onSave, modifier = Modifier.fillMaxWidth())
        statusMessage?.let { AppStatusText(it) }
    }
}

@Composable
private fun PensionLotteryMatchInputCard(
    selectedRange: PensionLotteryRange,
    numberInput: String,
    onRangeSelect: (PensionLotteryRange) -> Unit,
    onNumberChange: (String) -> Unit,
) {
    AppSectionCard {
        AppSectionHeader(title = "기존 당첨번호 일치 확인", subtitle = "조와 관계없이 6자리 번호만 비교합니다.")
        PensionLotteryRangeSelector(selectedRange, onRangeSelect)
        OutlinedTextField(
            value = numberInput,
            onValueChange = onNumberChange,
            label = { Text("6자리 번호") },
            modifier = Modifier.fillMaxWidth(),
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
            singleLine = true,
        )
    }
}

@Composable
private fun PensionLotteryRangeCard(
    selectedRange: PensionLotteryRange,
    onRangeSelect: (PensionLotteryRange) -> Unit,
) {
    AppSectionCard {
        AppSectionHeader(title = "조회 기간", subtitle = "최근 회차부터 선택한 주 수만큼 계산합니다.")
        PensionLotteryRangeSelector(selectedRange, onRangeSelect)
    }
}

@Composable
private fun PensionLotteryRangeSelector(
    selectedRange: PensionLotteryRange,
    onRangeSelect: (PensionLotteryRange) -> Unit,
) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
            PensionLotteryRange.entries.take(3).forEach { range ->
                AppSelectableChip(label = range.label, selected = selectedRange == range, onClick = { onRangeSelect(range) })
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
            PensionLotteryRange.entries.drop(3).forEach { range ->
                AppSelectableChip(label = range.label, selected = selectedRange == range, onClick = { onRangeSelect(range) })
            }
        }
    }
}

@Composable
private fun MatchSummaryCard(
    totalDrawCount: Int,
    exactMatchRounds: List<Int>,
) {
    val exactMatchExists = exactMatchRounds.isNotEmpty()
    val containerColor = if (exactMatchExists) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceVariant
    AppSectionCard {
        AppSectionHeader(title = "전체 회차 1등 번호 확인", subtitle = "기간 선택과 관계없이 저장된 전체 회차를 조회합니다.")
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .background(containerColor, RoundedCornerShape(16.dp))
                .padding(14.dp),
        ) {
            Text(
                text = if (exactMatchExists) {
                    "전체 ${totalDrawCount}개 회차에서 동일한 번호가 있습니다: ${exactMatchRounds.joinToString { round -> "${round}회" }}"
                } else {
                    "전체 ${totalDrawCount}개 회차에서 동일한 1등 번호가 없습니다."
                },
                fontWeight = FontWeight.Bold,
                color = MaterialTheme.colorScheme.onSurface,
            )
        }
    }
}

@Composable
private fun PensionLotteryMatchScoreCard(
    winningNumber: String,
    selectedRange: PensionLotteryRange,
    digitScores: List<Int>,
) {
    AppSectionCard {
        AppSectionHeader(
            title = "입력 번호 ${selectedRange.label} 점수",
            subtitle = "선택 기간의 최신 회차부터 과거로 갈수록 1점씩 낮춰 자리별로 계산합니다.",
        )
        PensionLotteryNumberRow(winningNumber, scores = digitScores)
        Text(
            text = "합계 ${digitScores.sum()}점",
            modifier = Modifier.fillMaxWidth(),
            textAlign = TextAlign.End,
            fontWeight = FontWeight.Bold,
            color = MaterialTheme.colorScheme.primary,
        )
    }
}

@Composable
private fun PensionLotteryDrawCard(
    draw: PensionLotteryDrawEntity,
) {
    AppSectionCard {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("${draw.roundNo}회", fontWeight = FontWeight.Bold)
            Text("${draw.groupNo}조", color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
        }
        PensionLotteryNumberRow(draw.winningNumber)
    }
}

@Composable
private fun PensionLotteryScoreBandStatsCard(
    stats: List<PensionLotteryScoreBandStat>,
    totalDrawCount: Int,
) {
    AppSectionCard {
        AppSectionHeader(
            title = "16주 합계 점수 분포",
            subtitle = if (totalDrawCount > 0) {
                "각 회차의 직전 16회가 모두 있는 총 ${totalDrawCount}회 기준입니다."
            } else {
                "통계를 계산하려면 저장된 당첨번호가 16회 이상 필요합니다."
            },
        )
        if (totalDrawCount > 0) {
            stats.forEach { stat ->
                val percentageTenths = (stat.drawCount * 1000.0 / totalDrawCount).roundToInt()
                Surface(
                    shape = RoundedCornerShape(14.dp),
                    color = MaterialTheme.colorScheme.surfaceVariant,
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 14.dp, vertical = 10.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text(stat.label, fontWeight = FontWeight.SemiBold)
                        Text(
                            text = "${stat.drawCount}회 (${percentageTenths / 10}.${percentageTenths % 10}%)",
                            color = MaterialTheme.colorScheme.primary,
                            fontWeight = FontWeight.Bold,
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun PensionLotteryZeroScoreCountStatsCard(
    stats: List<PensionLotteryZeroScoreCountStat>,
    totalDrawCount: Int,
) {
    AppSectionCard {
        AppSectionHeader(
            title = "16주 0점 자리 수 분포",
            subtitle = if (totalDrawCount > 0) {
                "각 회차의 직전 16회 점수에서 0점인 자리 개수 기준입니다."
            } else {
                "통계를 계산하려면 저장된 당첨번호가 17회 이상 필요합니다."
            },
        )
        if (totalDrawCount > 0) {
            stats.forEach { stat ->
                val percentageTenths = (stat.drawCount * 1000.0 / totalDrawCount).roundToInt()
                Surface(
                    shape = RoundedCornerShape(14.dp),
                    color = MaterialTheme.colorScheme.surfaceVariant,
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 14.dp, vertical = 10.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text("0점 ${stat.zeroScoreCount}개", fontWeight = FontWeight.SemiBold)
                        Text(
                            text = "${stat.drawCount}회 (${percentageTenths / 10}.${percentageTenths % 10}%)",
                            color = MaterialTheme.colorScheme.primary,
                            fontWeight = FontWeight.Bold,
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun PensionLotteryMatchCard(result: PensionLotteryMatchResult) {
    AppSectionCard {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("${result.draw.roundNo}회", fontWeight = FontWeight.Bold)
            Text(
                text = "${result.matchCount}자리 일치",
                color = if (result.matchCount > 0) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        PensionLotteryNumberRow(result.draw.winningNumber, result.matchedPositions)
    }
}

@Composable
internal fun PensionLotteryNumberRow(
    winningNumber: String,
    highlightedPositions: Set<Int> = emptySet(),
    scores: List<Int> = emptyList(),
    compact: Boolean = false,
    modifier: Modifier = Modifier,
) {
    val ballSize = (if (compact) 30.dp else 40.dp) * LocalDensity.current.fontScale.coerceAtLeast(1f)
    Row(
        modifier = modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
        horizontalArrangement = if (compact) Arrangement.spacedBy(4.dp) else Arrangement.SpaceEvenly,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        winningNumber.forEachIndexed { index, digit ->
            val highlighted = index in highlightedPositions
            val positionColor = PensionPositionColors.getOrNull(index) ?: MaterialTheme.colorScheme.outlineVariant
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(4.dp),
            ) {
                Surface(
                    modifier = Modifier.size(ballSize).clearAndSetSemantics {
                        contentDescription = "${index + 1}번째 자리 $digit${if (highlighted) ", 강조" else ""}"
                    },
                    shape = CircleShape,
                    color = if (highlighted) positionColor.copy(alpha = 0.18f).compositeOver(MaterialTheme.colorScheme.surface)
                        else MaterialTheme.colorScheme.surface,
                    border = BorderStroke(
                        if (highlighted) 4.dp else 2.dp,
                        positionColor,
                    ),
                ) {
                    Box(contentAlignment = Alignment.Center) {
                        Text(digit.toString(), fontWeight = FontWeight.Bold,
                            style = if (compact) MaterialTheme.typography.labelLarge else MaterialTheme.typography.titleMedium,
                            color = MaterialTheme.colorScheme.onSurface)
                    }
                }
                scores.getOrNull(index)?.let { score ->
                    Text(
                        text = "${score}점",
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.primary,
                        fontWeight = FontWeight.SemiBold,
                    )
                }
            }
        }
    }
}

@Composable
private fun PensionLotteryPositionStatsCard(stat: PensionLotteryPositionStat) {
    val maxCount = stat.digits.maxOfOrNull(PensionLotteryDigitCount::count)
    val minCount = stat.digits.minOfOrNull(PensionLotteryDigitCount::count)
    val hasCountDifference = maxCount != null && minCount != null && maxCount != minCount
    AppSectionCard {
        AppSectionHeader(
            title = "${pensionPositionLabel(stat.position)} 자리 통계",
            subtitle = "괄호 안 숫자는 전체 회차 총횟수이며, 최다·최소 출현은 색상으로 구분합니다.",
        )
        stat.digits.chunked(5).forEach { rowDigits ->
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.fillMaxWidth()) {
                rowDigits.forEach { digit ->
                    PensionStatisticCell(
                        label = digit.digit.toString(),
                        value = "${digit.count}회(${digit.totalCount})",
                        highlight = when {
                            !hasCountDifference -> PensionStatisticHighlight.NONE
                            digit.count == maxCount -> PensionStatisticHighlight.HIGH
                            digit.count == minCount -> PensionStatisticHighlight.LOW
                            else -> PensionStatisticHighlight.NONE
                        },
                        modifier = Modifier.weight(1f),
                    )
                }
            }
        }
    }
}

@Composable
private fun PensionLotteryDuplicateStatsCard(stats: List<PensionLotteryDuplicateStat>) {
    val statsByLabel = remember(stats) { stats.associateBy { it.label } }
    val fontScale = LocalDensity.current.fontScale
    AppSectionCard {
        AppSectionHeader(
            title = "동일 숫자 통계",
            subtitle = "선택 기간 횟수 · 아래는 전체 횟수",
        )
        BoxWithConstraints(Modifier.fillMaxWidth()) {
            val tableWidth = maxOf(maxWidth, 320.dp * fontScale.coerceAtLeast(1f))
            Column(Modifier.horizontalScroll(rememberScrollState())) {
                Column(Modifier.width(tableWidth)) {
                    Row(Modifier.fillMaxWidth().height(IntrinsicSize.Min).background(MaterialTheme.colorScheme.surfaceVariant)) {
                        PensionDuplicateTableHeading("3자리 이상", Modifier.weight(1f).fillMaxHeight())
                        Column(Modifier.weight(2f)) {
                            PensionDuplicateTableHeading("2자리", Modifier.fillMaxWidth())
                            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                            Row(Modifier.fillMaxWidth()) {
                                PensionDuplicateTableHeading("2쌍 이상", Modifier.weight(1f))
                                PensionDuplicateTableHeading("1쌍", Modifier.weight(1f))
                            }
                        }
                        PensionDuplicateTableHeading("중복 없음", Modifier.weight(1f).fillMaxHeight())
                    }
                    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                    Row(Modifier.fillMaxWidth()) {
                        PENSION_DUPLICATE_LABELS.forEach { label ->
                            val stat = statsByLabel[label]
                            Column(Modifier.weight(1f).padding(horizontal = 4.dp, vertical = 12.dp),
                                horizontalAlignment = Alignment.CenterHorizontally,
                                verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                Text(stat?.count?.let { "${it}회" } ?: "—", fontWeight = FontWeight.SemiBold,
                                    style = MaterialTheme.typography.bodyMedium)
                                Text(stat?.totalCount?.let { "전체 ${it}회" } ?: "전체 —",
                                    style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                    }
                    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                }
            }
        }
    }
}

@Composable
private fun PensionDuplicateTableHeading(text: String, modifier: Modifier = Modifier) {
    Box(modifier.padding(horizontal = 4.dp, vertical = 10.dp), contentAlignment = Alignment.Center) {
        Text(text, style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold,
            textAlign = TextAlign.Center, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
private fun PensionLotteryPositionScoreCard(score: PensionLotteryPositionScore) {
    AppSectionCard {
        AppSectionHeader(title = "${pensionPositionLabel(score.position)} 자리 점수", subtitle = "점수가 높은 번호순")
        score.digits.chunked(5).forEachIndexed { rowIndex, rowDigits ->
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.fillMaxWidth()) {
                rowDigits.forEachIndexed { index, digit ->
                    PensionStatisticCell(
                        label = digit.digit.toString(),
                        value = "${digit.score}점",
                        highlight = if (rowIndex == 0 && index == 0) {
                            PensionStatisticHighlight.HIGH
                        } else {
                            PensionStatisticHighlight.NONE
                        },
                        modifier = Modifier.weight(1f),
                    )
                }
            }
        }
    }
}

@Composable
private fun PensionStatisticCell(
    label: String,
    value: String,
    modifier: Modifier = Modifier,
    highlight: PensionStatisticHighlight = PensionStatisticHighlight.NONE,
) {
    val containerColor = when (highlight) {
        PensionStatisticHighlight.HIGH -> PensionStatHighBackground
        PensionStatisticHighlight.LOW -> PensionStatLowBackground
        PensionStatisticHighlight.NONE -> MaterialTheme.colorScheme.surfaceVariant
    }
    val contentColor = when (highlight) {
        PensionStatisticHighlight.HIGH -> PensionStatHighText
        PensionStatisticHighlight.LOW -> PensionStatLowText
        PensionStatisticHighlight.NONE -> MaterialTheme.colorScheme.onSurfaceVariant
    }
    Column(
        modifier = modifier
            .background(
                color = containerColor,
                shape = RoundedCornerShape(14.dp),
            )
            .padding(horizontal = 4.dp, vertical = 10.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        Text(label, fontWeight = FontWeight.Bold, color = contentColor)
        Text(
            text = value,
            style = MaterialTheme.typography.labelSmall,
            color = contentColor,
            maxLines = 1,
            softWrap = false,
        )
    }
}

private enum class PensionStatisticHighlight {
    NONE,
    HIGH,
    LOW,
}

private fun pensionPositionLabel(position: Int): String = when (position) {
    0 -> "십만"
    1 -> "만"
    2 -> "천"
    3 -> "백"
    4 -> "십"
    else -> "일"
}
