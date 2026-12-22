package com.habittracker.ui.lotto

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.sizeIn
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import com.habittracker.ui.components.AppOutlinedTextField as OutlinedTextField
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
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.R
import com.google.mlkit.vision.barcode.common.Barcode
import com.google.mlkit.vision.codescanner.GmsBarcodeScannerOptions
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning
import com.habittracker.data.local.entity.LottoDrawEntity
import com.habittracker.data.local.entity.LottoPurchaseEntity
import com.habittracker.data.local.entity.LottoTicketEntity
import com.habittracker.data.local.entity.LottoWinningEntity
import com.habittracker.data.local.model.LottoPeriodStatRow
import com.habittracker.data.lotto.LottoControlComparison
import com.habittracker.data.lotto.LottoGeneratedTicket
import com.habittracker.data.lotto.LottoLaboratoryPool
import com.habittracker.data.lotto.LottoNumberGenerator
import com.habittracker.data.lotto.LottoScoreCorrelation
import com.habittracker.data.lotto.LottoScorePerformance
import com.habittracker.ui.digitsOnly
import com.habittracker.ui.components.AppActionNotice
import com.habittracker.ui.components.AppConfirmDialog
import com.habittracker.ui.components.AppDatePicker
import com.habittracker.ui.components.AppEmptyCard
import com.habittracker.ui.components.AppLoadingCard
import com.habittracker.ui.components.AppPrimaryButton
import com.habittracker.ui.components.AppSaveButton
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSectionCard
import com.habittracker.ui.components.AppSectionHeader
import com.habittracker.ui.components.AppSecondaryButton
import com.habittracker.ui.components.AppSelectableChip
import com.habittracker.ui.components.AppSegmentedControl
import com.habittracker.ui.navigation.AppDestination
import com.habittracker.ui.components.AppStatusText
import com.habittracker.ui.components.AppSupportText
import java.text.NumberFormat
import java.time.LocalDate
import java.time.temporal.TemporalAdjusters
import java.util.Locale
import kotlin.math.ceil

private val LottoCardColor: Color
    @Composable get() = MaterialTheme.colorScheme.surface
private val LottoTextStrongColor: Color
    @Composable get() = MaterialTheme.colorScheme.onSurface
private val LottoTextMutedColor: Color
    @Composable get() = MaterialTheme.colorScheme.onSurfaceVariant
private val ChatGptAccent: Color
    @Composable get() = MaterialTheme.colorScheme.primary
@Composable
fun LottoScreen(
    viewModel: LottoViewModel,
    onBackToLotteryHome: () -> Unit,
    onOpenDestination: (AppDestination) -> Unit,
    initialTab: LottoTab? = null,
) {
    androidx.compose.runtime.LaunchedEffect(viewModel, initialTab) {
        initialTab?.let(viewModel::initializeMenuTab)
    }
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()
    val officialSyncStatus by viewModel.officialSyncStatus.collectAsStateWithLifecycle()
    val isOfficialSyncing by viewModel.isOfficialSyncing.collectAsStateWithLifecycle()
    val isSavingGenerated by viewModel.isSavingGenerated.collectAsStateWithLifecycle()
    val autoImprovement by viewModel.autoImprovementState.collectAsStateWithLifecycle()
    val context = androidx.compose.ui.platform.LocalContext.current
    val qrScanner = remember(context) {
        val options = GmsBarcodeScannerOptions.Builder()
            .setBarcodeFormats(Barcode.FORMAT_QR_CODE)
            .enableAutoZoom()
            .build()
        GmsBarcodeScanning.getClient(context, options)
    }
    var isQrScanning by remember { mutableStateOf(false) }
    var showManualDraw by rememberSaveable { mutableStateOf(false) }
    var showExperimentManagement by rememberSaveable { mutableStateOf(false) }
    val startQrScan: () -> Unit = {
        isQrScanning = true
        runCatching {
            qrScanner.startScan()
                .addOnSuccessListener { barcode ->
                    isQrScanning = false
                    barcode.rawValue?.let(viewModel::importPurchaseQr)
                        ?: viewModel.reportQrScanFailure("QR 내용을 읽지 못했습니다.")
                }
                .addOnCanceledListener { isQrScanning = false }
                .addOnFailureListener { error ->
                    isQrScanning = false
                    viewModel.reportQrScanFailure(error.message ?: "QR 스캐너를 열지 못했습니다.")
                }
        }.onFailure { error ->
            isQrScanning = false
            viewModel.reportQrScanFailure(error.message ?: "QR 스캐너를 열지 못했습니다.")
        }
    }
    AppActionNotice(uiState.statusMessage, viewModel::clearStatusMessage)

    AppScreen {
        item {
            LotteryScreenHeader(
                lottery = AppDestination.LOTTO_645,
                latestRoundNo = uiState.latestSavedRoundNo,
                nextRoundNo = uiState.nextRoundNo,
            )
        }
        item { LottoNavigation(uiState.selectedTab, viewModel, onOpenDestination) }
        when (uiState.selectedTab) {
            LottoTab.EXPERIMENT -> {
                item {
                    LotteryAutoImprovementSection(
                        product = com.habittracker.data.lotto.LotteryProduct.LOTTO_645,
                        state = autoImprovement,
                        onRefresh = { viewModel.refreshAutoImprovement() },
                        onEnabledChange = { viewModel.setAutoImprovementEnabled(it) },
                        onRollback = { viewModel.rollbackAutoImprovement() },
                        onStartHistorical = { viewModel.startHistoricalImprovement() },
                    )
                }
                item {
                    AppSecondaryButton(
                        text = if (showExperimentManagement) "평가 이력 접기" else "평가 이력 보기",
                        onClick = {
                            showExperimentManagement = !showExperimentManagement
                            if (showExperimentManagement) {
                                viewModel.refreshAutoImprovement()
                                viewModel.refreshExperiments()
                            }
                        },
                    )
                }
                if (showExperimentManagement) item { LottoAutomaticHistory(viewModel) }
            }
            LottoTab.GENERATOR -> {
                item {
                    GeneratorSection(
                        lastGeneratedSource = uiState.lastGeneratedSource,
                        isGenerating = uiState.isGenerating,
                        isSaving = isSavingGenerated,
                        onGenerateLaboratory = viewModel::generateLaboratory,
                        onGenerateSecondLaboratory = viewModel::generateSecondLaboratory,
                        onGenerateThirdLaboratory = viewModel::generateThirdLaboratory,
                    )
                }
                val results = listOf(
                    LottoLaboratoryPool.SOURCE_LABEL to uiState.laboratoryResults,
                    LottoLaboratoryPool.SECOND_SOURCE_LABEL to uiState.secondLaboratoryResults,
                    LottoLaboratoryPool.THIRD_SOURCE_LABEL to uiState.thirdLaboratoryResults,
                ).sortedByDescending { (source, _) -> source == uiState.lastGeneratedSource }
                for ((source, tickets) in results) {
                    if (tickets.isEmpty()) continue
                    item(key = "lotto-generation-$source") {
                        GeneratedTicketSection(
                            title = if (source == LottoLaboratoryPool.SOURCE_LABEL) "실험실 1 추천 번호" else "$source 추천 번호",
                            sourceLabel = source,
                            tickets = tickets,
                            isLatest = source == uiState.lastGeneratedSource,
                            canSave = !uiState.isGenerating && !isSavingGenerated,
                            onSaveBatch = viewModel::saveGeneratedBatch,
                        )
                    }
                }
                if (uiState.savedTickets.isEmpty()) {
                    item { AppEmptyCard("다음 회차에 저장된 생성 번호가 없습니다.") }
                } else {
                    item { SavedTicketGroupCard(roundNo = uiState.nextRoundNo, tickets = uiState.savedTickets) }
                }
            }
            LottoTab.DRAW -> {
                item {
                    LotterySyncStatusCard(
                        product = com.habittracker.data.lotto.LotteryProduct.LOTTO_645,
                        status = officialSyncStatus,
                        isSyncing = isOfficialSyncing,
                        onSyncNow = viewModel::syncOfficialDrawsNow,
                    )
                }
                item {
                    AppSecondaryButton(
                        text = if (showManualDraw) "당첨번호 직접 입력 접기" else "당첨번호 직접 입력",
                        onClick = { showManualDraw = !showManualDraw },
                    )
                }
                if (showManualDraw) item {
                    SaveSection(
                        roundInput = uiState.roundInput,
                        numberInputs = uiState.numberInputs,
                        bonusNumberInput = uiState.bonusNumberInput,
                        onRoundChange = viewModel::updateRoundInput,
                        onNumberChange = viewModel::updateNumberInput,
                        onBonusNumberChange = viewModel::updateBonusNumberInput,
                        onSave = viewModel::saveDraw,
                    )
                }
                item {
                    SearchSection(
                        queryRoundInput = uiState.queryRoundInput,
                        isLoading = uiState.isHistoryLoading,
                        onQueryChange = viewModel::updateQueryRoundInput,
                        onSearch = viewModel::submitDrawQuery,
                    )
                }
                item { Text(text = if (uiState.queryRoundInput.isBlank()) "최신 추첨결과" else "${uiState.queryRoundInput}회차 추첨결과", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold) }
                if (uiState.isHistoryLoading) {
                    item { AppLoadingCard("추첨결과를 조회하고 있습니다.") }
                } else if (uiState.savedDraws.isEmpty()) {
                    item { AppEmptyCard("저장된 추첨결과가 없습니다.") }
                } else {
                    items(uiState.savedDraws, key = { it.roundNo }) { draw -> LottoDrawCard(draw = draw) }
                }
            }
            LottoTab.PURCHASE -> {
                item {
                    LotteryPurchaseSection(
                        lotteryName = "로또",
                        defaultRoundNo = uiState.nextRoundNo,
                        requiresRoundNo = true,
                        onSave = viewModel::savePurchase,
                    )
                }
                if (uiState.purchases.isEmpty()) {
                    item { AppEmptyCard("로또 구입 이력이 없습니다.") }
                } else {
                    itemsIndexed(uiState.purchases, key = { _, purchase -> purchase.id }) { index, purchase ->
                        if (index == uiState.purchases.lastIndex && uiState.canLoadMorePurchases) {
                            LaunchedEffect(purchase.id, uiState.purchases.size) {
                                viewModel.loadMorePurchases()
                            }
                        }
                        LotteryPurchaseCard(purchase = purchase, onDelete = viewModel::deletePurchase)
                    }
                }
            }
            LottoTab.PHYSICAL_QR -> {
                item {
                    PhysicalQrRegistrationCard(
                        isQrScanning = isQrScanning,
                        onScanQr = startQrScan,
                    )
                }
                val ticketsByRound = uiState.physicalQrTickets
                    .groupBy { ticket -> ticket.roundNo ?: 0 }
                    .entries
                    .sortedByDescending { entry -> entry.key }
                if (ticketsByRound.isEmpty()) {
                    item { AppEmptyCard("등록된 실물 로또 복권이 없습니다.") }
                } else {
                    items(ticketsByRound, key = { entry -> entry.key }) { (roundNo, tickets) ->
                        PhysicalQrRoundCard(
                            roundNo = roundNo,
                            tickets = tickets,
                            draw = uiState.allDraws.firstOrNull { draw -> draw.roundNo == roundNo },
                        )
                    }
                }
            }
            LottoTab.WINNING -> {
                item {
                    LotteryWinningSection(
                        lotteryName = "로또",
                        defaultRoundNo = uiState.latestSavedRoundNo,
                        onSave = viewModel::saveWinning,
                    )
                }
                if (uiState.winnings.isEmpty()) {
                    item { AppEmptyCard("로또 당첨 이력이 없습니다.") }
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
            LottoTab.SAVED -> {
                item {
                    SavedNumbersSection(
                        currentRoundNo = uiState.nextRoundNo,
                        currentRoundTickets = uiState.savedTickets,
                        historyTickets = uiState.allSavedTickets,
                        draws = uiState.allDraws,
                        savedRoundQueryInput = uiState.savedRoundQueryInput,
                        onSavedRoundQueryChange = viewModel::updateSavedRoundQueryInput,
                        onMarkSetPurchased = viewModel::markSavedSetPurchased,
                        onDeleteSet = viewModel::deleteSavedSet,
                    )
                }
            }
            LottoTab.STATS -> {
                item {
                    LottoStatsSection(
                        totalPurchase = uiState.totalPurchaseAmount,
                        totalWinning = uiState.totalWinningAmount,
                        selectedRange = uiState.selectedStatsRange,
                        stats = uiState.stats,
                        winningTypeStats = uiState.winningTypeStats,
                        scorePerformances = uiState.scorePerformances,
                        controlComparisons = uiState.controlComparisons,
                        onSelectRange = viewModel::selectStatsRange,
                    )
                }
            }
        }
    }
}

@Composable
private fun LottoNavigation(selected: LottoTab, viewModel: LottoViewModel, onOpenDestination: (AppDestination) -> Unit) {
    fun select(tab: LottoTab) = when (tab) {
        LottoTab.GENERATOR -> viewModel.selectGeneratorTab()
        LottoTab.SAVED -> viewModel.selectSavedTab()
        LottoTab.PHYSICAL_QR -> viewModel.selectPhysicalQrTab()
        LottoTab.PURCHASE -> viewModel.selectPurchaseTab()
        LottoTab.WINNING -> viewModel.selectWinningTab()
        LottoTab.DRAW -> viewModel.selectDrawTab()
        LottoTab.STATS -> viewModel.selectStatsTab()
        LottoTab.EXPERIMENT -> viewModel.selectExperimentTab()
    }
    val destinations = remember {
        mapOf(
            LottoTab.GENERATOR to AppDestination.LOTTO_GENERATOR,
            LottoTab.SAVED to AppDestination.LOTTO_SAVED,
            LottoTab.PHYSICAL_QR to AppDestination.LOTTO_QR,
            LottoTab.PURCHASE to AppDestination.LOTTO_PURCHASE,
            LottoTab.WINNING to AppDestination.LOTTO_WINNING,
            LottoTab.DRAW to AppDestination.LOTTO_DRAW,
            LottoTab.STATS to AppDestination.LOTTO_STATS,
            LottoTab.EXPERIMENT to AppDestination.LOTTO_IMPROVEMENT,
        )
    }
    LotterySectionNavigation(
        lottery = AppDestination.LOTTO_645,
        selected = destinations.getValue(selected),
        onSelect = { destination ->
            val tab = destinations.entries.firstOrNull { it.value == destination }?.key
            if (tab != null) select(tab) else onOpenDestination(destination)
        },
    )
}

@Composable
private fun GeneratorSection(
    lastGeneratedSource: String?,
    isGenerating: Boolean,
    isSaving: Boolean,
    onGenerateLaboratory: () -> Unit,
    onGenerateSecondLaboratory: () -> Unit,
    onGenerateThirdLaboratory: () -> Unit,
) {
    val sources = listOf(LottoLaboratoryPool.SOURCE_LABEL, LottoLaboratoryPool.SECOND_SOURCE_LABEL,
        LottoLaboratoryPool.THIRD_SOURCE_LABEL)
    var selectedSource by rememberSaveable { mutableStateOf(lastGeneratedSource ?: sources.first()) }
    val chosenSource = selectedSource.takeIf { it in sources } ?: sources.first()
    val enabled = !isGenerating && !isSaving
    AppSectionCard {
        AppSectionHeader("생성 방식")
        AppSegmentedControl(
            options = sources,
            selected = chosenSource,
            label = { if (it == LottoLaboratoryPool.SOURCE_LABEL) "실험실 1" else it },
            onSelect = { selectedSource = it },
            enabled = enabled,
        )
        AppPrimaryButton(
            text = "5게임 생성",
            onClick = when (chosenSource) {
                LottoLaboratoryPool.SECOND_SOURCE_LABEL -> onGenerateSecondLaboratory
                LottoLaboratoryPool.THIRD_SOURCE_LABEL -> onGenerateThirdLaboratory
                else -> onGenerateLaboratory
            },
            modifier = Modifier.fillMaxWidth(),
            enabled = enabled,
        )
        when {
            isGenerating -> AppLoadingCard("추천 번호를 계산하고 있습니다.")
            isSaving -> AppLoadingCard("추천 번호를 저장하고 있습니다.")
            else -> AppSupportText("같은 방식으로 다시 생성하면 다음 5게임을 볼 수 있습니다.")
        }
    }
}


@Composable
private fun GeneratedTicketSection(
    title: String,
    sourceLabel: String,
    tickets: List<LottoGeneratedTicket>,
    isLatest: Boolean,
    canSave: Boolean,
    onSaveBatch: (String, List<LottoGeneratedTicket>) -> Unit,
) {
    if (tickets.isEmpty()) return
    var showExplanation by rememberSaveable(sourceLabel) { mutableStateOf(false) }
    val accentColor = if (LottoLaboratoryPool.Variant.forSource(sourceLabel) != null) MaterialTheme.colorScheme.primary else ChatGptAccent
    Card(
        shape = MaterialTheme.shapes.medium,
        colors = CardDefaults.cardColors(containerColor = LottoCardColor),
        border = androidx.compose.foundation.BorderStroke(
            width = if (isLatest) 2.dp else 1.dp,
            color = if (isLatest) accentColor else accentColor.copy(alpha = 0.18f),
        ),
    ) {
        Column(modifier = Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Text(text = title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold, color = LottoTextStrongColor)
                if (isLatest) {
                    Text(
                        text = "방금 생성됨",
                        color = accentColor,
                        style = MaterialTheme.typography.labelMedium,
                        fontWeight = FontWeight.Bold,
                    )
                }
            }
            if (tickets.isEmpty()) {
                Text(text = "아직 생성된 번호가 없습니다.", color = LottoTextMutedColor)
            } else {
                AppSaveButton(text = "${tickets.size}게임 저장", onClick = { onSaveBatch(sourceLabel, tickets) }, enabled = canSave, modifier = Modifier.fillMaxWidth())
                AppSecondaryButton(text = if (showExplanation) "번호 해설 접기" else "번호 해설 보기", onClick = { showExplanation = !showExplanation })
                tickets.forEachIndexed { index, ticket ->
                    Card(colors = CardDefaults.cardColors(containerColor = accentColor.copy(alpha = 0.08f))) {
                        Column(modifier = Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Text(text = "${index + 1}번 조합", fontWeight = FontWeight.SemiBold, color = LottoTextStrongColor)
                            LottoNumbersCard(numbers = ticket.numbers)
                            if (showExplanation) ticket.comment?.let { Text(text = it, color = LottoTextMutedColor) }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun SaveSection(
    roundInput: String,
    numberInputs: List<String>,
    bonusNumberInput: String,
    onRoundChange: (String) -> Unit,
    onNumberChange: (Int, String) -> Unit,
    onBonusNumberChange: (String) -> Unit,
    onSave: () -> Unit,
) {
    AppSectionCard {
        Column(modifier = Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(text = "당첨 번호 저장", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
            OutlinedTextField(value = roundInput, onValueChange = onRoundChange, modifier = Modifier.fillMaxWidth(), label = { Text("회차 번호") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true)
            numberInputs.chunked(3).forEachIndexed { rowIndex, row ->
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp), modifier = Modifier.fillMaxWidth()) {
                    row.forEachIndexed { columnIndex, value ->
                        val inputIndex = rowIndex * 3 + columnIndex
                        OutlinedTextField(value = value, onValueChange = { onNumberChange(inputIndex, it) }, modifier = Modifier.weight(1f), label = { Text("${inputIndex + 1}번") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true)
                    }
                }
            }
            OutlinedTextField(
                value = bonusNumberInput,
                onValueChange = onBonusNumberChange,
                modifier = Modifier.fillMaxWidth(),
                label = { Text("보너스 번호") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                singleLine = true,
            )
            AppSaveButton(text = "당첨 번호 저장", onClick = onSave, modifier = Modifier.fillMaxWidth())
        }
    }
}

@Composable
private fun SearchSection(
    queryRoundInput: String,
    isLoading: Boolean,
    onQueryChange: (String) -> Unit,
    onSearch: () -> Unit,
) {
    AppSectionCard {
        Column(modifier = Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text(text = "당첨 번호 조회", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
            OutlinedTextField(value = queryRoundInput, onValueChange = onQueryChange, modifier = Modifier.fillMaxWidth(), label = { Text("회차 번호 입력, 비우면 최신 목록") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true)
            AppPrimaryButton(text = if (isLoading) "조회 중…" else "조회", onClick = onSearch, modifier = Modifier.fillMaxWidth(), enabled = !isLoading)
        }
    }
}

@Composable
private fun LottoDrawCard(draw: LottoDrawEntity) {
    val sourceLabel = when (draw.dataSource) {
        "SEED" -> "기본 데이터"
        "MANUAL" -> "직접 입력"
        else -> "기존 데이터"
    }
    AppSectionCard {
        Column(modifier = Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(text = "${draw.roundNo}회차", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
            LottoNumberRow(numbers = draw.numbers(), bonusNumber = draw.bonusNumber)
            Text(text = "$sourceLabel · 저장 시각 ${draw.savedAt}", color = LottoTextMutedColor, style = MaterialTheme.typography.bodySmall)
        }
    }
}

@Composable
private fun SavedTicketGroupCard(
    roundNo: Int?,
    tickets: List<LottoTicketEntity>,
) {
    val groupedBySource = tickets.groupBy(::normalizeSourceLabel)
    val savedDate = tickets.maxByOrNull(LottoTicketEntity::createdAt)?.createdAt?.toLocalDate()

    AppSectionCard {
        Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(
                        text = if (roundNo != null) "${roundNo}회차" else "회차 미지정",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                    )
                    savedDate?.let {
                        Text(
                            text = "${it.year}년 ${it.monthValue}월 ${it.dayOfMonth}일 저장",
                            color = LottoTextMutedColor,
                            style = MaterialTheme.typography.bodySmall,
                        )
                    }
                }
            }
            groupedBySource.forEach { (source, sourceTickets) ->
                Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(text = source, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                    sourceTickets
                        .groupBy(LottoTicketEntity::note)
                        .entries
                        .sortedBy { entry -> extractSetNo(entry.key) ?: 1 }
                        .forEach { entry ->
                            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Text(
                                    text = "${extractSetNo(entry.key) ?: 1}세트",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = LottoTextMutedColor,
                                    fontWeight = FontWeight.SemiBold,
                                )
                                entry.value.sortedBy(LottoTicketEntity::id).forEach { ticket ->
                                    SavedTicketCard(ticket = ticket)
                                }
                            }
                        }
                }
            }
        }
    }
}

@Composable
private fun SavedNumbersSection(
    currentRoundNo: Int?,
    currentRoundTickets: List<LottoTicketEntity>,
    historyTickets: List<LottoTicketEntity>,
    draws: List<LottoDrawEntity>,
    savedRoundQueryInput: String,
    onSavedRoundQueryChange: (String) -> Unit,
    onMarkSetPurchased: (String, String) -> Unit,
    onDeleteSet: (String, String) -> Unit,
) {
    val drawMap = remember(draws) { draws.associateBy(LottoDrawEntity::roundNo) }
    val previousRoundGroups = remember(historyTickets, currentRoundNo) {
        historyTickets
            .groupBy(::extractRoundNo)
            .filterKeys { it != null && it != currentRoundNo }
            .toList()
            .sortedByDescending { it.first }
    }
    val searchRoundNo = savedRoundQueryInput.toIntOrNull()
    val searchedTickets = when {
        searchRoundNo == null -> emptyList()
        searchRoundNo == currentRoundNo -> currentRoundTickets
        else -> previousRoundGroups.firstOrNull { it.first == searchRoundNo }?.second.orEmpty()
    }
    val pagerState = rememberPagerState(pageCount = { previousRoundGroups.size })

    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        AppSectionCard {
            AppSectionHeader(title = if (currentRoundNo != null) "${currentRoundNo}회차 저장 번호" else "이번 회차 저장 번호")
            Text(text = "저장한 추천은 ‘구매’를 눌러야 구매 내역에 반영됩니다.", color = LottoTextMutedColor)
            if (currentRoundTickets.isEmpty()) {
                AppEmptyCard("이번 회차에 저장된 생성 번호가 없습니다.")
            } else {
                RoundSavedTicketDeck(
                    roundNo = currentRoundNo,
                    tickets = currentRoundTickets,
                    draw = currentRoundNo?.let(drawMap::get),
                    onMarkSetPurchased = onMarkSetPurchased,
                    onDeleteSet = onDeleteSet,
                )
            }
        }

        AppSectionCard {
            AppSectionHeader(title = "이전 회차 보기")
            OutlinedTextField(
                value = savedRoundQueryInput,
                onValueChange = onSavedRoundQueryChange,
                modifier = Modifier.fillMaxWidth(),
                label = { Text("회차 검색") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                singleLine = true,
            )
            if (savedRoundQueryInput.isNotBlank()) {
                Text(text = "정확한 회차 번호로 검색합니다.", color = LottoTextMutedColor, style = MaterialTheme.typography.bodySmall)
                if (searchedTickets.isEmpty()) {
                    AppEmptyCard("해당 회차 저장 번호가 없습니다.")
                } else {
                    RoundSavedTicketDeck(
                        roundNo = searchRoundNo,
                        tickets = searchedTickets,
                        draw = searchRoundNo?.let(drawMap::get),
                        onMarkSetPurchased = onMarkSetPurchased,
                        onDeleteSet = onDeleteSet,
                    )
                }
            } else if (previousRoundGroups.isEmpty()) {
                AppEmptyCard("이전 회차 저장 번호가 없습니다.")
            } else {
                Text(text = "좌우로 넘겨 이전 회차를 확인하세요.", color = LottoTextMutedColor, style = MaterialTheme.typography.bodySmall)
                HorizontalPager(state = pagerState, modifier = Modifier.fillMaxWidth()) { page ->
                    val (roundNo, tickets) = previousRoundGroups[page]
                    RoundSavedTicketDeck(
                        roundNo = roundNo,
                        tickets = tickets,
                        draw = roundNo?.let(drawMap::get),
                        onMarkSetPurchased = onMarkSetPurchased,
                        onDeleteSet = onDeleteSet,
                    )
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.Center,
                ) {
                    Text(
                        text = "${pagerState.currentPage + 1} / ${previousRoundGroups.size}",
                        color = LottoTextMutedColor,
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
            }
        }
    }
}

private fun normalizeSourceLabel(ticket: LottoTicketEntity): String {
    val source = ticket.sourceLabel.lowercase()
    return when {
        source.contains("분산형") || source.contains("gemini") || source.contains("제미나이") -> "분산형"
        source.contains("균형형") || source.contains("chatgpt") || source.contains("gpt") -> "균형형"
        else -> ticket.sourceLabel
    }
}

@Composable
private fun SavedTicketCard(ticket: LottoTicketEntity) {
    LottoNumberRow(numbers = ticket.numbers())
}

@Composable
private fun RoundSavedTicketDeck(
    roundNo: Int?,
    tickets: List<LottoTicketEntity>,
    draw: LottoDrawEntity?,
    onMarkSetPurchased: (String, String) -> Unit,
    onDeleteSet: (String, String) -> Unit,
) {
    val groupedBySource = tickets.groupBy(::normalizeSourceLabel)
    val winningTicketCount = draw?.let { winningDraw ->
        tickets.count { ticket ->
            ticket.sourceLabel != "무작위 대조군" && calculateWinningRank(ticket, winningDraw) != null
        }
    }
    val roundStatusText = when {
        draw == null -> "추첨 전"
        winningTicketCount != null && winningTicketCount > 0 -> "${winningTicketCount}게임 당첨"
        else -> "미당첨"
    }

    AppSectionCard {
        Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Text(
                    text = if (roundNo != null) "${roundNo}회차" else "회차 미지정",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                )
                Text(
                    text = roundStatusText,
                    color = if (winningTicketCount != null && winningTicketCount > 0) ChatGptAccent else LottoTextMutedColor,
                    style = MaterialTheme.typography.bodySmall,
                )
            }
            draw?.let {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(text = "당첨 번호", color = LottoTextMutedColor, style = MaterialTheme.typography.bodySmall)
                    LottoNumbersCard(numbers = it.numbers(), bonusNumber = it.bonusNumber)
                }
            }
            groupedBySource.forEach { (source, sourceTickets) ->
                Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(text = source, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                    sourceTickets
                        .groupBy(LottoTicketEntity::note)
                        .entries
                        .sortedBy { entry -> extractSetNo(entry.key) ?: 1 }
                        .forEach { entry ->
                            val setNote = entry.key.orEmpty()
                            val setTickets = entry.value.sortedBy(LottoTicketEntity::id)
                            val isPurchased = setTickets.all(LottoTicketEntity::isPurchased)
                            val isEvaluationTarget = setTickets.all(LottoTicketEntity::isEvaluationTarget)
                            val isControl = setTickets.all { it.sourceLabel == "무작위 대조군" }
                            Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    Text(
                                        text = if (isControl) "자동 대조군" else "${extractSetNo(entry.key) ?: 1}세트",
                                        modifier = Modifier.weight(1f),
                                        fontWeight = FontWeight.SemiBold,
                                        color = LottoTextStrongColor,
                                    )
                                    if (isControl) {
                                        Box(
                                            modifier = Modifier
                                                .clip(RoundedCornerShape(50))
                                                .background(MaterialTheme.colorScheme.primary.copy(alpha = 0.10f))
                                                .padding(horizontal = 10.dp, vertical = 6.dp),
                                        ) {
                                            Text(
                                                text = "평가 대상 ✓",
                                                color = MaterialTheme.colorScheme.primary,
                                                style = MaterialTheme.typography.labelMedium,
                                                fontWeight = FontWeight.SemiBold,
                                            )
                                        }
                                    } else {
                                        AppSecondaryButton(
                                            text = if (isPurchased) "구매완료" else "구매",
                                            onClick = {
                                                if (setNote.isNotBlank() && !isPurchased) {
                                                    onMarkSetPurchased(source, setNote)
                                                }
                                            },
                                            enabled = setNote.isNotBlank() && !isPurchased,
                                            showBorder = true,
                                        )
                                    }
                                    AppSecondaryButton(
                                        text = "숨기기",
                                        onClick = { if (setNote.isNotBlank()) onDeleteSet(source, setNote) },
                                        modifier = Modifier.sizeIn(minWidth = 80.dp),
                                        enabled = setNote.isNotBlank() && !isPurchased && !isControl,
                                        showBorder = true,
                                    )
                                }
                                if (!isControl && setTickets.all { it.inputDataHash != null }) {
                                    Text(
                                        text = if (isEvaluationTarget) "사전 추천 평가 대상 · 화면에서 삭제해도 평가 기록은 보존됩니다." else "사후 등록 · 사전 추천 평가 제외",
                                        color = LottoTextMutedColor,
                                        style = MaterialTheme.typography.bodySmall,
                                    )
                                }
                                setTickets.forEach { ticket ->
                                    val winningRank = draw?.let { winningDraw -> calculateWinningRank(ticket, winningDraw) }
                                    val winningRowShape = RoundedCornerShape(18.dp)
                                    Column(
                                        modifier = if (winningRank == null) {
                                            Modifier.fillMaxWidth()
                                        } else {
                                            Modifier
                                                .fillMaxWidth()
                                                .background(ChatGptAccent.copy(alpha = 0.08f), winningRowShape)
                                                .border(1.dp, ChatGptAccent, winningRowShape)
                                                .padding(8.dp)
                                        },
                                        verticalArrangement = Arrangement.spacedBy(4.dp),
                                    ) {
                                        LottoNumberRow(numbers = ticket.numbers())
                                        winningRank?.let { rank ->
                                            Text(
                                                text = "${rank}등",
                                                modifier = Modifier.fillMaxWidth(),
                                                textAlign = TextAlign.End,
                                                color = ChatGptAccent,
                                                style = MaterialTheme.typography.bodySmall,
                                                fontWeight = FontWeight.Bold,
                                            )
                                        }
                                    }
                                }
                            }
                        }
                }
            }
        }
    }
}


@Composable
internal fun LotteryPurchaseSection(
    lotteryName: String,
    defaultRoundNo: Int?,
    requiresRoundNo: Boolean,
    onSave: (String, String, String, String, () -> Unit) -> Unit,
) {
    var purchaseDate by rememberSaveable { mutableStateOf(LocalDate.now().toString()) }
    var roundNo by remember(defaultRoundNo) { mutableStateOf(defaultRoundNo?.toString().orEmpty()) }
    var amount by remember { mutableStateOf("") }
    var memo by remember { mutableStateOf("") }
    var showDatePicker by rememberSaveable { mutableStateOf(false) }
    fun addAmount(value: Long) {
        amount = ((amount.toLongOrNull() ?: 0L) + value).toString()
    }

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
        AppSectionHeader(title = "$lotteryName 구입 이력 입력")
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(value = purchaseDate, onValueChange = { purchaseDate = it }, modifier = Modifier.weight(1f), label = { Text("구입일") }, singleLine = true)
            AppSecondaryButton(text = "달력", onClick = { showDatePicker = true })
        }
        if (requiresRoundNo) {
            OutlinedTextField(
                value = roundNo,
                onValueChange = { roundNo = it.digitsOnly() },
                modifier = Modifier.fillMaxWidth(),
                label = { Text("구입 회차") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                singleLine = true,
            )
        }
        Column(verticalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
            Text(text = "구입 금액 ${formatWon(amount.toLongOrNull() ?: 0L)}", color = LottoTextStrongColor, fontWeight = FontWeight.SemiBold)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                AppSecondaryButton(text = "5천원", onClick = { addAmount(5_000L) }, modifier = Modifier.weight(1f))
                AppSecondaryButton(text = "1만원", onClick = { addAmount(10_000L) }, modifier = Modifier.weight(1f))
                AppSecondaryButton(text = "지우기", onClick = { amount = "" }, modifier = Modifier.weight(1f), enabled = amount.isNotBlank())
            }
        }
        OutlinedTextField(value = memo, onValueChange = { memo = it }, modifier = Modifier.fillMaxWidth(), label = { Text("메모") }, singleLine = true)
        AppSaveButton(
            text = "구입 이력 저장",
            onClick = {
                onSave(
                    purchaseDate,
                    roundNo,
                    amount,
                    memo,
                ) {
                    amount = ""
                    memo = ""
                }
            },
            modifier = Modifier.fillMaxWidth(),
        )
    }
}

@Composable
private fun PhysicalQrRegistrationCard(
    isQrScanning: Boolean,
    onScanQr: () -> Unit,
) {
    AppSectionCard {
        AppSectionHeader(
            title = "실물 로또 복권 QR 등록",
            subtitle = "QR의 회차와 최대 5게임을 읽어 구매완료 번호로 저장합니다.",
        )
        AppPrimaryButton(
            text = if (isQrScanning) "QR 스캔 중" else "실물 복권 QR 스캔",
            onClick = onScanQr,
            modifier = Modifier.fillMaxWidth(),
            enabled = !isQrScanning,
        )
        AppSupportText("발표된 공식 당첨번호가 있으면 회차별 결과를 바로 확인할 수 있습니다.")
        AppSupportText("번호 삭제는 화면 숨김입니다. 같은 QR을 다시 스캔하면 숨긴 번호를 복원하며 구매 금액과 통계를 추가하지 않습니다.")
    }
}

@Composable
private fun PhysicalQrRoundCard(
    roundNo: Int,
    tickets: List<LottoTicketEntity>,
    draw: LottoDrawEntity?,
) {
    val winningCount = draw?.let { winningDraw ->
        tickets.count { ticket -> calculateWinningRank(ticket, winningDraw) != null }
    }
    val status = when {
        draw == null -> "추첨 전"
        winningCount != null && winningCount > 0 -> "${winningCount}게임 당첨"
        else -> "미당첨"
    }
    val registrationCount = tickets.map { ticket -> ticket.setNo ?: 1 }.distinct().size
    AppSectionCard {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("${roundNo}회차", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
            Text(status, color = if (winningCount != null && winningCount > 0) ChatGptAccent else LottoTextMutedColor)
        }
        Text(
            text = "QR ${registrationCount}장 · ${tickets.size}게임",
            color = LottoTextMutedColor,
            style = MaterialTheme.typography.bodySmall,
        )
        draw?.let { winningDraw ->
            Text("당첨 번호", color = LottoTextMutedColor, style = MaterialTheme.typography.bodySmall)
            LottoNumbersCard(numbers = winningDraw.numbers(), bonusNumber = winningDraw.bonusNumber)
        }
        tickets.groupBy { ticket -> ticket.setNo ?: 1 }
            .toSortedMap()
            .forEach { (setNo, setTickets) ->
                Text(
                    text = "${setNo}세트 · ${setTickets.size}게임",
                    color = LottoTextMutedColor,
                    style = MaterialTheme.typography.labelMedium,
                    fontWeight = FontWeight.SemiBold,
                )
                setTickets.sortedBy(LottoTicketEntity::id).forEach { ticket ->
                    val rank = draw?.let { winningDraw -> calculateWinningRank(ticket, winningDraw) }
                    val winningRowShape = RoundedCornerShape(18.dp)
                    Column(
                        modifier = if (rank == null) {
                            Modifier.fillMaxWidth()
                        } else {
                            Modifier
                                .fillMaxWidth()
                                .background(ChatGptAccent.copy(alpha = 0.08f), winningRowShape)
                                .border(1.dp, ChatGptAccent, winningRowShape)
                                .padding(8.dp)
                        },
                        verticalArrangement = Arrangement.spacedBy(4.dp),
                    ) {
                        LottoNumberRow(numbers = ticket.numbers())
                        rank?.let { winningRank ->
                            Text(
                                text = "${winningRank}등",
                                modifier = Modifier.fillMaxWidth(),
                                textAlign = TextAlign.End,
                                color = ChatGptAccent,
                                style = MaterialTheme.typography.bodySmall,
                                fontWeight = FontWeight.Bold,
                            )
                        }
                    }
                }
            }
    }
}

@Composable
internal fun LotteryPurchaseCard(
    purchase: LottoPurchaseEntity,
    onDelete: (Long) -> Unit,
    showDelete: Boolean = true,
) {
    AppSectionCard {
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(
                    text = listOfNotNull(
                        purchase.purchaseDate.toString(),
                        lotteryTypeLabel(purchase.lottoType),
                        purchase.roundNo?.let { "${it}회차" },
                    ).joinToString(" · "),
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                )
                Text(text = formatWon(purchase.amount.toLong()), color = LottoTextStrongColor, fontWeight = FontWeight.SemiBold)
                purchase.memo?.let { Text(text = it, color = LottoTextMutedColor) }
            }
            if (showDelete) {
                AppSecondaryButton(text = "삭제", onClick = { onDelete(purchase.id) })
            }
        }
    }
}

@Composable
internal fun LotteryWinningSection(
    lotteryName: String,
    defaultRoundNo: Int?,
    onSave: (String, String, String, () -> Unit) -> Unit,
) {
    val defaultRoundText = defaultRoundNo?.toString().orEmpty()
    var roundNo by remember(defaultRoundText) { mutableStateOf(defaultRoundText) }
    var amount by remember { mutableStateOf("") }
    var memo by remember { mutableStateOf("") }

    AppSectionCard {
        AppSectionHeader(title = "$lotteryName 당첨 이력 입력")
        if (lotteryName == "연금복권") {
            AppSupportText("3~7등은 자동 등록됩니다. 1·2등·보너스는 실제 수령액만 입력하세요.")
        }
        OutlinedTextField(value = roundNo, onValueChange = { roundNo = it.digitsOnly() }, modifier = Modifier.fillMaxWidth(), label = { Text("회차") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true)
        OutlinedTextField(value = amount, onValueChange = { amount = it.digitsOnly() }, modifier = Modifier.fillMaxWidth(), label = { Text("당첨 금액 (원)") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true)
        if (amount.isNotBlank()) {
            Text(text = formatWon(amount.toLongOrNull() ?: 0L), color = LottoTextMutedColor, style = MaterialTheme.typography.bodySmall)
        }
        OutlinedTextField(value = memo, onValueChange = { memo = it }, modifier = Modifier.fillMaxWidth(), label = { Text("메모 (예: 5등)") }, singleLine = true)
        AppSaveButton(
            text = "당첨 이력 저장",
            onClick = {
                onSave(roundNo, amount, memo) {
                    roundNo = defaultRoundText
                    amount = ""
                    memo = ""
                }
            },
            modifier = Modifier.fillMaxWidth(),
        )
    }
}

@Composable
internal fun LotteryWinningCard(winning: LottoWinningEntity, onDelete: (Long) -> Unit) {
    val automatic = winning.sourceLabel == LottoWinningEntity.AUTO_RESULT_SOURCE
    var confirmDelete by rememberSaveable(winning.id) { mutableStateOf(false) }
    AppSectionCard {
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(
                    text = "${lotteryTypeLabel(winning.lottoType)} · ${winning.roundNo}회차",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                )
                Text(text = formatWon(winning.amount), color = LottoTextStrongColor, fontWeight = FontWeight.SemiBold)
                winning.memo?.let { Text(text = it, color = LottoTextMutedColor) }
                if (automatic) AppSupportText("자동 등록 · 공식 세전 당첨금")
            }
            AppSecondaryButton(text = "삭제", onClick = {
                if (automatic) confirmDelete = true else onDelete(winning.id)
            })
        }
    }
    if (confirmDelete) {
        AppConfirmDialog(
            title = "당첨 이력 삭제",
            message = "${winning.roundNo}회차 ${formatWon(winning.amount)} 당첨 이력을 삭제할까요?\n" +
                "구매번호가 남아 있으면 추첨 결과를 다시 확인할 때 자동 등록될 수 있습니다.",
            confirmText = "삭제",
            destructive = true,
            onConfirm = { confirmDelete = false; onDelete(winning.id) },
            onDismiss = { confirmDelete = false },
        )
    }
}


private val lottoStatsSourceLabels = mapOf(
    "QR 코드" to "QR",
    "무작위 대조군" to "무작위",
    LottoLaboratoryPool.SOURCE_LABEL to "실험실 1",
    LottoLaboratoryPool.SECOND_SOURCE_LABEL to "실험실 2",
    LottoLaboratoryPool.THIRD_SOURCE_LABEL to "실험실 3",
)

@Composable
private fun LottoStatsSection(
    totalPurchase: Long,
    totalWinning: Long,
    selectedRange: LotteryAccountingStatsRange,
    stats: List<LottoPeriodStatRow>,
    winningTypeStats: List<LottoWinningTypeStat>,
    scorePerformances: List<LottoScorePerformance>,
    controlComparisons: List<LottoControlComparison>,
    onSelectRange: (LotteryAccountingStatsRange) -> Unit,
) {
    val net = totalWinning - totalPurchase
    var showRecommendationDetails by rememberSaveable { mutableStateOf(false) }
    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        AppSectionCard {
            AppSectionHeader(title = "로또 구입/당첨 요약")
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                StatMiniCard(title = "구입", value = formatWon(totalPurchase), modifier = Modifier.weight(1f))
                StatMiniCard(title = "당첨", value = formatWon(totalWinning), modifier = Modifier.weight(1f))
                StatMiniCard(title = "손익", value = formatWon(net), modifier = Modifier.weight(1f))
            }
            AppSupportText("자동 등록 당첨금은 공식 세전 금액 기준입니다.")
        }
        AppSectionCard {
            AppSectionHeader(title = "생성 방식별 당첨 통계")
            WinningTypeTable(winningTypeStats = winningTypeStats)
        }
        AppSecondaryButton(
            text = if (showRecommendationDetails) "추천 성과 상세 접기" else "추천 성과 상세 · 점수·무작위 비교",
            onClick = { showRecommendationDetails = !showRecommendationDetails },
        )
        if (showRecommendationDetails) {
        AppSectionCard {
            AppSectionHeader(title = "패턴 적합 점수 성과")
            ScorePerformanceSummary(scorePerformances.filter { it.sourceLabel in lottoStatsSourceLabels })
        }
        AppSectionCard {
            AppSectionHeader(title = "무작위 대조군 비교")
            ControlComparisonSummary(controlComparisons.filter { it.sourceLabel in lottoStatsSourceLabels })
        }
        }
        AppSectionCard {
            AppSectionHeader(title = "로또 ${selectedRange.label} 흐름")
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
                Text(text = "통계 데이터가 없습니다.", color = LottoTextMutedColor)
            } else {
                val maxValue = stats.maxOf { maxOf(it.purchaseAmount, it.winningAmount, 1L) }.toFloat()
                stats.sortedByDescending(LottoPeriodStatRow::period).forEach { row ->
                    Text(text = formatStatsPeriod(row.period, selectedRange), fontWeight = FontWeight.SemiBold)
                    AmountBar(label = "구입 합계 ${formatWon(row.purchaseAmount)}", ratio = row.purchaseAmount / maxValue, color = Color(0xFFB8C7D9))
                    AmountBar(label = "당첨 합계 ${formatWon(row.winningAmount)}", ratio = row.winningAmount / maxValue, color = ChatGptAccent)
                }
            }
        }
    }
}

@Composable
private fun ControlComparisonSummary(comparisons: List<LottoControlComparison>) {
    if (comparisons.isEmpty()) {
        Text(text = "동일 회차에서 비교할 추첨 결과가 없습니다.", color = LottoTextMutedColor)
        return
    }

    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        comparisons.forEach { comparison ->
            val difference = "%+.2f".format(comparison.averageMatchDifference)
            Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                Text(
                    text = lottoStatsSourceLabels.getValue(comparison.sourceLabel),
                    color = LottoTextStrongColor,
                    fontWeight = FontWeight.SemiBold,
                )
                Text(
                    text = "모드 ${comparison.generationMode ?: "미기록"} · 설정 ${comparison.generationConfigHash ?: "미기록"}",
                    color = LottoTextMutedColor,
                    style = MaterialTheme.typography.bodySmall,
                )
                Text(
                    text = "비교 ${comparison.pairedRoundCount}회차 · 추천 ${"%.2f".format(comparison.strategyAverageMatchCount)}개 · " +
                        "무작위 ${"%.2f".format(comparison.controlAverageMatchCount)}개 · 차이 $difference",
                    color = LottoTextMutedColor,
                    style = MaterialTheme.typography.bodySmall,
                )
                Text(
                    text = "우위 ${comparison.betterRoundCount} · 동일 ${comparison.tiedRoundCount} · 열위 ${comparison.worseRoundCount}",
                    color = LottoTextMutedColor,
                    style = MaterialTheme.typography.bodySmall,
                )
                val confidenceLow = comparison.differenceConfidenceLow
                val confidenceHigh = comparison.differenceConfidenceHigh
                if (confidenceLow != null && confidenceHigh != null) {
                    Text(
                        text = "평균 일치 차이 95% 정규근사 범위 ${"%+.2f".format(confidenceLow)} ~ ${"%+.2f".format(confidenceHigh)}",
                        color = LottoTextMutedColor,
                        style = MaterialTheme.typography.labelSmall,
                    )
                }
                Text(
                    text = "운영 기록의 관찰 비교입니다. 정규근사 범위는 표본이 적거나 차이의 변동이 없을 때 불확실성을 충분히 나타내지 못할 수 있습니다. 회차 수만으로 우위나 설정 변경을 판단하지 않습니다.",
                    color = LottoTextMutedColor,
                    style = MaterialTheme.typography.labelSmall,
                )
            }
        }
    }
}

@Composable
private fun ScorePerformanceSummary(performances: List<LottoScorePerformance>) {
    if (performances.isEmpty()) {
        Text(text = "점수가 저장된 사전 추천 번호의 추첨 결과가 없습니다.", color = LottoTextMutedColor)
        return
    }

    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Text(
            text = "구매 여부와 관계없이 추첨 전에 저장한 추천의 적합 점수와 일치 개수를 비교합니다. 게임 수는 독립 추첨 표본 수가 아니며, 점수·일치 상관은 해당 점수가 기록된 같은 게임끼리 회차별 평균을 비교합니다. 실제 구매 손익은 구매 내역에서 확인합니다.",
            color = LottoTextMutedColor,
            style = MaterialTheme.typography.bodySmall,
        )
        performances.forEach { performance ->
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(
                    text = lottoStatsSourceLabels.getValue(performance.sourceLabel),
                    color = LottoTextStrongColor,
                    fontWeight = FontWeight.SemiBold,
                )
                Text(
                    text = "모드 ${performance.generationMode ?: "미기록"} · 설정 ${performance.generationConfigHash ?: "미기록"}",
                    color = LottoTextMutedColor,
                    style = MaterialTheme.typography.bodySmall,
                )
                Text(
                    text = "평가 ${performance.sampleCount}건 · 평균 일치 ${"%.2f".format(performance.averageMatchCount)}개",
                    color = LottoTextMutedColor,
                    style = MaterialTheme.typography.bodySmall,
                )
                Text(text = "점수 구간별", color = LottoTextMutedColor, style = MaterialTheme.typography.labelMedium)
                performance.scoreBands.forEach { band ->
                    val threePlusRate = band.threePlusMatchCount * 100.0 / band.sampleCount
                    Text(
                        text = "${band.label}점 · ${band.sampleCount}건 · 평균 ${"%.2f".format(band.averageMatchCount)}개 · " +
                            "3개이상 ${"%.1f".format(threePlusRate)}% · 최고 ${band.maximumMatchCount}개",
                        color = LottoTextStrongColor,
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
                Text(text = "점수·일치 상관", color = LottoTextMutedColor, style = MaterialTheme.typography.labelMedium)
                performance.correlations.forEach { correlation ->
                    Text(
                        text = "${correlation.component.label} · ${correlationResultText(correlation)}",
                        color = LottoTextMutedColor,
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
            }
        }
    }
}

private fun correlationResultText(correlation: LottoScoreCorrelation): String {
    val coefficient = correlation.coefficient ?: return "표본/변동 부족 ${correlation.sampleCount}회차"
    val strength = when {
        kotlin.math.abs(coefficient) < 0.10 -> "거의 없음"
        kotlin.math.abs(coefficient) < 0.30 -> "약함"
        kotlin.math.abs(coefficient) < 0.50 -> "중간"
        else -> "강함"
    }
    val direction = when {
        coefficient > 0.0 -> "양(+)"
        coefficient < 0.0 -> "음(-)"
        else -> "0"
    }
    return "$direction $strength · r=${"%.2f".format(coefficient)} · ${correlation.sampleCount}회차"
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun WinningTypeTable(winningTypeStats: List<LottoWinningTypeStat>) {
    val statsBySource = remember(winningTypeStats) {
        winningTypeStats.groupBy { it.sourceLabel }
    }

    val ranks = listOf("5등", "4등", "3등", "2등", "1등")
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        lottoStatsSourceLabels.forEach { (source, label) ->
            val stats = statsBySource[source].orEmpty()
            val total = stats.sumOf { it.evaluatedTicketCount }
            Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(text = label, fontWeight = FontWeight.SemiBold, color = LottoTextStrongColor)
                if (total == 0) {
                    AppSupportText("평가 기록 없음")
                } else {
                    val winningCount = stats.sumOf { it.counts.values.sum() }
                    AppSupportText("평가 ${total}게임 · 당첨 ${winningCount}건 (${winningRate(winningCount, total)})")
                    FlowRow(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                        verticalArrangement = Arrangement.spacedBy(4.dp),
                    ) {
                        ranks.forEach { rank ->
                            val count = stats.sumOf { it.counts[rank] ?: 0 }
                            Text(
                                text = "$rank ${count}건 (${winningRate(count, total)})",
                                style = MaterialTheme.typography.bodySmall,
                                color = LottoTextStrongColor,
                            )
                        }
                    }
                }
            }
        }
    }
}

private fun winningRate(count: Int, total: Int): String = "%.2f%%".format(count * 100.0 / total)

@Composable
internal fun StatMiniCard(title: String, value: String, modifier: Modifier = Modifier) {
    Column(modifier = modifier, verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(text = title, color = LottoTextMutedColor, style = MaterialTheme.typography.bodySmall)
        Text(text = value, color = LottoTextStrongColor, fontWeight = FontWeight.Bold)
    }
}

@Composable
internal fun AmountBar(label: String, ratio: Float, color: Color) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(text = label, color = LottoTextMutedColor, style = MaterialTheme.typography.bodySmall)
        Box(modifier = Modifier.fillMaxWidth().height(10.dp).clip(RoundedCornerShape(8.dp)).background(MaterialTheme.colorScheme.outlineVariant)) {
            Box(modifier = Modifier.fillMaxWidth(ratio.coerceIn(0f, 1f)).height(10.dp).clip(RoundedCornerShape(8.dp)).background(color))
        }
    }
}

@Composable
private fun LottoNumbersCard(numbers: List<Int>, bonusNumber: Int? = null) {
    AppSectionCard {
        LottoNumberRow(numbers = numbers, bonusNumber = bonusNumber)
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun LottoNumberRow(numbers: List<Int>, bonusNumber: Int? = null) {
    BoxWithConstraints(Modifier.fillMaxWidth()) {
        val density = LocalDensity.current
        val fontScale = density.fontScale.coerceAtLeast(1f)
        val gap = 4.dp
        val bonusCount = if (bonusNumber != null) 1 else 0
        val ballCount = (numbers.size + bonusCount).coerceAtLeast(1)
        val signWidth = if (bonusNumber != null) (14 * fontScale).dp else 0.dp
        val gaps = (ballCount + bonusCount - 1).coerceAtLeast(0)
        val singleRowSize = with(density) {
            // FlowRow는 줄바꿈을 계산할 때 간격을 픽셀 단위로 올림한다.
            val gapPixels = ceil(gap.toPx()).toInt() * gaps
            ((constraints.maxWidth - signWidth.roundToPx() - gapPixels) / ballCount).toDp()
        }
        val ballSize = singleRowSize.coerceIn(
            minOf((26 * fontScale).dp, maxWidth),
            (44 * fontScale).dp,
        )
        FlowRow(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(gap),
            verticalArrangement = Arrangement.spacedBy(gap),
            maxItemsInEachRow = if (bonusNumber == null && ballSize > singleRowSize) (ballCount + 1) / 2 else ballCount,
        ) {
            numbers.forEach { LottoBall(it, ballSize) }
            if (bonusNumber != null) {
                Row(horizontalArrangement = Arrangement.spacedBy(gap), verticalAlignment = Alignment.CenterVertically) {
                    Text("+", Modifier.width(signWidth), style = MaterialTheme.typography.labelMedium,
                        color = LottoTextMutedColor, textAlign = TextAlign.Center)
                    LottoBall(bonusNumber, ballSize)
                }
            }
        }
    }
}

@Composable
private fun LottoBall(number: Int, size: Dp) {
    Box(
        modifier = Modifier.size(size).clip(CircleShape).background(lottoBallColor(number)),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = "%02d".format(number),
            fontWeight = FontWeight.Bold,
            color = Color.White,
            style = MaterialTheme.typography.titleMedium,
        )
    }
}

private fun calculateWinningRank(ticket: LottoTicketEntity, draw: LottoDrawEntity): Int? {
    val winningNumbers = draw.numbers()
    val matchCount = ticket.numbers().count(winningNumbers::contains)
    val bonusMatched = draw.bonusNumber?.let(ticket.numbers()::contains) == true
    return when {
        matchCount == 6 -> 1
        matchCount == 5 && bonusMatched -> 2
        matchCount == 5 -> 3
        matchCount == 4 -> 4
        matchCount == 3 -> 5
        else -> null
    }
}

private fun formatWinningStatus(rank: Int?, matchCount: Int?): String {
    return when {
        matchCount == null -> "대기"
        rank != null -> "${rank}등 당첨"
        else -> "미당첨"
    }
}

private fun formatWinningStatusWithMatchCount(
    rank: Int?,
    matchCount: Int?,
    estimatedPrizeAmount: Long? = null,
): String {
    val status = matchCount?.let { "${formatWinningStatus(rank, it)} ${it}개" }
        ?: formatWinningStatus(null, null)
    return estimatedPrizeAmount?.let { "$status · 예상 ${formatWon(it)}" } ?: status
}

internal fun formatWon(amount: Long): String {
    val sign = if (amount < 0) "-" else ""
    val formatted = NumberFormat.getNumberInstance(Locale.KOREA).format(kotlin.math.abs(amount))
    return "$sign${formatted}원"
}

private fun lotteryTypeLabel(lottoType: String): String = when (lottoType) {
    "연금" -> "연금복권"
    else -> lottoType
}

internal fun formatStatsPeriod(period: String, range: LotteryAccountingStatsRange): String {
    return when (range) {
        LotteryAccountingStatsRange.WEEKLY -> formatWeeklyPeriod(period)
        LotteryAccountingStatsRange.MONTHLY -> period
        LotteryAccountingStatsRange.YEARLY -> "${period}년"
    }
}

private fun formatWeeklyPeriod(period: String): String {
    val saturday = runCatching { LocalDate.parse(period) }.getOrNull() ?: return period
    val sunday = saturday.with(TemporalAdjusters.previousOrSame(java.time.DayOfWeek.SUNDAY))
    return "${sunday.monthValue}/${sunday.dayOfMonth} ~ ${saturday.monthValue}/${saturday.dayOfMonth}"
}

private fun extractRoundNo(ticket: LottoTicketEntity): Int? {
    return ticket.roundNo ?: ticket.note
        ?.takeIf { it.startsWith("ROUND:") }
        ?.removePrefix("ROUND:")
        ?.substringBefore("|SET:")
        ?.toIntOrNull()
}

private fun extractSetNo(note: String?): Int? {
    return note
        ?.substringAfter("|SET:", missingDelimiterValue = "")
        ?.toIntOrNull()
}

private fun lottoBallColor(number: Int) = when (number) {
    in 1..10 -> Color(0xFFE08F00)
    in 11..20 -> Color(0xFF0063CC)
    in 21..30 -> Color(0xFFD8314F)
    in 31..40 -> Color(0xFF6E7382)
    else -> Color(0xFF2C9E44)
}
