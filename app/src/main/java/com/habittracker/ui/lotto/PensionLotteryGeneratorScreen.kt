package com.habittracker.ui.lotto

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.R
import com.habittracker.data.repository.PENSION_SET_PRICE
import com.habittracker.ui.components.AppEmptyCard
import com.habittracker.ui.components.AppConfirmDialog
import com.habittracker.ui.components.AppPrimaryButton
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSectionCard
import com.habittracker.ui.components.AppSectionHeader
import com.habittracker.ui.components.AppSecondaryButton
import com.habittracker.ui.components.AppIconButton
import com.habittracker.ui.components.AppSpacing
import com.habittracker.ui.components.AppStatusText
import com.habittracker.ui.components.AppLoadingCard
import com.habittracker.ui.components.AppSupportText
import com.habittracker.ui.navigation.AppDestination
import com.habittracker.ui.components.LocalAppNavigationGuard
import java.time.format.DateTimeFormatter

private val PensionGenerationTimeFormatter = DateTimeFormatter.ofPattern("yyyy.MM.dd HH:mm:ss")

@Composable
fun PensionLotteryGeneratorScreen(
    viewModel: PensionLotteryGeneratorViewModel,
    onOpenDestination: (AppDestination) -> Unit,
    initialSection: String = "NUMBERS",
) {
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()
    val navigationGuard = LocalAppNavigationGuard.current
    SideEffect { navigationGuard.hasUnsavedChanges = uiState.hasUnsavedGeneration }
    DisposableEffect(navigationGuard) { onDispose { navigationGuard.hasUnsavedChanges = false } }
    com.habittracker.ui.components.AppActionNotice(uiState.statusMessage, viewModel::clearStatusMessage)
    var deleteTarget by remember { mutableStateOf<PensionLotteryGenerationHistory?>(null) }
    var backupDeleteTarget by remember { mutableStateOf<PensionLotteryBackupNumber?>(null) }
    var showExperiments by rememberSaveable { mutableStateOf(false) }
    var showPerformance by rememberSaveable { mutableStateOf(false) }
    var section by rememberSaveable { mutableStateOf(initialSection) }
    androidx.compose.runtime.LaunchedEffect(section) {
        if (section == "IMPROVEMENT") viewModel.refreshAutoImprovement()
    }
    val autoImprovement = if (section == "IMPROVEMENT") viewModel.autoImprovementState.collectAsStateWithLifecycle().value else null
    val performance = if (section == "IMPROVEMENT" && showPerformance) viewModel.performanceUiState.collectAsStateWithLifecycle().value else null

    deleteTarget?.let { history ->
        AppConfirmDialog(
            title = "저장 번호 숨기기",
            message = "${history.targetRoundNo?.let { "${it}회차 · " }.orEmpty()}${history.numbers.joinToString { it.winningNumber }}를 목록에서 숨깁니다. 평가 기록은 유지됩니다.",
            confirmText = "숨기기",
            onConfirm = {
                viewModel.deleteGeneration(history.generationId)
                deleteTarget = null
            },
            onDismiss = { deleteTarget = null },
        )
    }

    backupDeleteTarget?.let { backup ->
        AppConfirmDialog(
            title = "예비 번호 삭제",
            message = "${backup.number.winningNumber} 예비 번호를 삭제합니다.",
            confirmText = "삭제",
            onConfirm = {
                viewModel.deleteBackup(backup.generationId)
                backupDeleteTarget = null
            },
            onDismiss = { backupDeleteTarget = null },
        )
    }

    AppScreen {
        item {
            LotteryScreenHeader(
                lottery = AppDestination.PENSION_LOTTO,
                latestRoundNo = uiState.latestRoundNo,
            )
        }
        item {
            LotterySectionNavigation(
                lottery = AppDestination.PENSION_LOTTO,
                selected = when (section) {
                    "HISTORY" -> AppDestination.PENSION_LOTTO_SAVED
                    "IMPROVEMENT" -> AppDestination.PENSION_LOTTO_IMPROVEMENT
                    else -> AppDestination.PENSION_LOTTO_GENERATOR
                },
                onSelect = { destination ->
                    when (destination) {
                        AppDestination.PENSION_LOTTO_GENERATOR -> section = "NUMBERS"
                        AppDestination.PENSION_LOTTO_SAVED -> section = "HISTORY"
                        AppDestination.PENSION_LOTTO_IMPROVEMENT -> section = "IMPROVEMENT"
                        else -> onOpenDestination(destination)
                    }
                },
            )
        }
        if (section == "IMPROVEMENT" && autoImprovement != null) item {
            LotteryAutoImprovementSection(
                product = com.habittracker.data.lotto.LotteryProduct.PENSION_720,
                state = autoImprovement,
                onRefresh = { viewModel.refreshAutoImprovement() },
                onEnabledChange = { viewModel.setAutoImprovementEnabled(it) },
                onRollback = { viewModel.rollbackAutoImprovement() },
                onStartHistorical = { viewModel.startHistoricalImprovement() },
            )
        }
        if (section == "IMPROVEMENT") item {
            AppSecondaryButton(text = if (showExperiments) "평가 이력 접기" else "평가 이력 보기", onClick = {
                showExperiments = !showExperiments
                if (showExperiments) {
                    viewModel.refreshAutoImprovement()
                    viewModel.refreshExperiments()
                }
            })
        }
        if (section == "IMPROVEMENT" && showExperiments) item { PensionAutomaticHistory(viewModel) }
        if (section == "NUMBERS") {
        val target = uiState.latestRoundNo?.plus(1)
        // 저장된 번호를 재생성한 경우 같은 순번의 새 번호를 먼저 사용한다.
        val current = (uiState.generatedNumbers + uiState.currentRoundHistory?.generations.orEmpty().flatMap { it.numbers })
            .filter { it.generationSnapshot?.targetRoundNo == target && it.firstFourSlot != null }
            .distinctBy { it.firstFourSlot }
            .sortedBy { it.firstFourSlot }
        if (uiState.hasGenerationConditionChanged) {
            item {
                AppSectionCard {
                    AppSectionHeader(
                        title = "생성 입력 확인 필요",
                        subtitle = "현재 입력·조건이 생성 당시와 다르거나 과거 생성 입력을 확인할 수 없습니다.",
                    )
                    AppStatusText("조건이 바뀐 번호만 개별 재생성해 주세요. 다른 번호는 유지됩니다.")
                }
            }
        }
        item {
            AppSectionCard {
                Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    AppSectionHeader(title = "번호 생성")
                    val enabled = uiState.canGenerate && !uiState.isGenerating && !uiState.isSaving
                    val next = when {
                        current.isEmpty() -> "4세트 생성"
                        current.size < 4 -> "남은 ${4 - current.size}세트 받기"
                        else -> "4세트 준비 완료"
                    }
                    AppPrimaryButton(next, viewModel::generateFourSets, modifier = Modifier.fillMaxWidth(),
                        enabled = enabled && current.size < 4)
                    AppSupportText(if (current.any { it.generationSnapshot?.usesCase3019875 == true })
                        "이번 회차는 기존에 준비한 번호를 유지합니다. 다음 회차부터 새 방식을 적용합니다."
                    else "품절된 세트만 개별 재생성하면 끝 네 자리는 유지하고 앞 두 자리만 바꿉니다.")
                    if (uiState.isGenerating) AppLoadingCard("번호를 생성하고 있습니다.")
                    else if (uiState.isSaving) AppLoadingCard("저장 내용을 반영하고 있습니다.")
                }
            }
        }
        if (uiState.generatedNumbers.isEmpty() && uiState.currentRoundHistory == null) {
            item {
                AppEmptyCard(
                    if (uiState.canGenerate) {
                        "먼저 4세트를 생성해 주세요."
                    } else {
                        "번호 생성을 위해 저장된 당첨번호가 17회 이상 필요합니다."
                    },
                )
            }
        } else if (uiState.generatedNumbers.isNotEmpty()) {
            item {
                AppSectionHeader(
                    title = "저장 전 번호 ${uiState.generatedNumbers.size}개",
                    subtitle = when {
                        uiState.hasGenerationConditionChanged -> "입력 확인 필요 · 재생성 필요"
                        uiState.generatedNumbers.any { it.replacesSavedNumberId != null } -> "저장하면 선택한 번호가 교체됩니다."
                        current.size == 4 -> "구입을 확정하면 저장 전 번호도 함께 저장됩니다."
                        else -> "원하는 세트를 개별 저장할 수 있습니다."
                    },
                )
            }
            items(uiState.generatedNumbers, key = { result -> result.winningNumber }) { result ->
                PensionLotteryGeneratedNumberCard(
                    result = result,
                    isRegenerating = uiState.regeneratingNumber == result.winningNumber,
                    canRegenerate = result.generationSnapshot?.targetRoundNo?.let { it in uiState.regeneratableRounds } == true,
                    actionEnabled = uiState.canGenerate && !uiState.isGenerating && !uiState.isSaving,
                    needsRegeneration = result.winningNumber in uiState.outdatedNumbers,
                    onRegenerate = { viewModel.regenerate(result.winningNumber) },
                    onSave = { viewModel.saveGeneratedNumber(result.winningNumber) },
                )
            }
        }
        uiState.currentRoundHistory?.let { round ->
            item {
                PensionLotteryRoundHistorySection(
                    round = round, uiState = uiState,
                    onRegenerate = viewModel::regenerateSavedNumber,
                    onDelete = { deleteTarget = it },
                    onGenerateBackup = viewModel::generateBackup,
                    onDeleteBackup = { backupDeleteTarget = it },
                )
                AppSecondaryButton("전체 저장 이력 보기", { section = "HISTORY" }, modifier = Modifier.fillMaxWidth())
            }
        }
        if (target != null && current.size == 4) {
            item(key = "pension-purchase-$target") {
                val purchased by remember(viewModel, target) { viewModel.observePurchasedNumbers(target) }
                    .collectAsStateWithLifecycle(initialValue = null)
                val remaining = current.filterNot { it.winningNumber in purchased.orEmpty() }
                AppSectionCard {
                    when {
                        purchased == null -> AppLoadingCard("구입 이력을 확인하고 있습니다.")
                        remaining.isEmpty() -> AppStatusText("${target}회 4세트 구입 이력 저장 완료")
                        else -> {
                            val amount = formatWon(remaining.size.toLong() * PENSION_SET_PRICE)
                            AppSectionHeader(
                                title = "${target}회 구입 확정 · 1~5조",
                                subtitle = remaining.joinToString(" · ") { it.winningNumber },
                            )
                            AppSupportText("실제로 구입한 번호와 일치할 때 눌러 주세요. 이미 등록한 번호는 제외됩니다.")
                            AppPrimaryButton(
                                text = "${remaining.size}세트 구입 확정 · $amount",
                                onClick = { viewModel.confirmPurchases(remaining) },
                                enabled = uiState.canGenerate && !uiState.isGenerating && !uiState.isSaving &&
                                    remaining.none { it.winningNumber in uiState.outdatedNumbers },
                                modifier = Modifier.fillMaxWidth(),
                            )
                        }
                    }
                }
            }
        }
        item { PensionLotteryGeneratorRuleCard(uiState) }
        }
        if (section == "IMPROVEMENT") item {
            AppSecondaryButton(
                text = if (showPerformance) "수집 자료·추천 성과 접기" else "수집 자료·추천 성과 보기",
                onClick = { showPerformance = !showPerformance },
                modifier = Modifier.fillMaxWidth(),
            )
        }
        if (section == "IMPROVEMENT" && showPerformance) {
            if (performance == null) {
                item { AppLoadingCard("저장된 평가 자료를 집계하고 있습니다.") }
            } else {
                item { PensionLotteryPerformanceOverview(performance) }
                items(performance.settings, key = { "${it.generationVersion}:${it.configHash}" }) { setting ->
                    PensionLotterySettingPerformanceSection(setting)
                }
            }
        }
        if (section == "HISTORY") {
        if (uiState.generationHistory.isNotEmpty()) {
            item {
                AppSectionHeader(
                    title = "저장한 번호",
                )
            }
            items(uiState.roundHistory, key = { it.targetRoundNo?.toString() ?: "unknown" }) { round ->
                PensionLotteryRoundHistorySection(
                    round = round, uiState = uiState,
                    allowManagement = true,
                    onDelete = { deleteTarget = it },
                    onGenerateBackup = viewModel::generateBackup,
                    onDeleteBackup = { backupDeleteTarget = it },
                )
            }
        } else {
            item { AppEmptyCard("저장한 생성 번호가 없습니다.") }
        }
        }
    }
}

@Composable
private fun PensionLotteryGeneratorRuleCard(uiState: PensionLotteryGeneratorUiState) {
    var showDetails by rememberSaveable { mutableStateOf(false) }
    AppSectionCard {
        AppSecondaryButton(text = if (showDetails) "생성 조건 접기" else "생성 조건", onClick = { showDetails = !showDetails })
        if (showDetails) {
            AppSupportText("끝자리는 작은 수부터 차례로 배치하고, 이웃한 두 번호는 최소 세 자리가 다르게 만듭니다.")
            GeneratorRuleRow(
                label = "과거 최빈 점수 구간 (참고)",
                value = uiState.targetScoreBand?.let { band ->
                    "$band · ${uiState.targetScoreBandDrawCount}회"
                } ?: "계산 대기",
            )
            AppSupportText("판매 여부는 구매처에서 확인해 주세요. 새 방식으로 만든 번호는 재생성할 때 선택한 세트의 앞 두 자리만 다시 정합니다. 저장 전에는 기존 번호가 유지됩니다.")
        }
    }
}

@Composable
private fun PensionLotterySavedConditionsCard(uiState: PensionLotteryGeneratorUiState, result: PensionLotteryGeneratedNumber) {
    val snapshot = result.generationSnapshot
    val conditions = uiState.savedGenerationConditions
    AppSectionCard {
        AppSectionHeader(
            title = snapshot?.let { "${it.targetRoundNo}회차 생성 당시 조건" } ?: "생성 당시 조건",
            subtitle = if (snapshot?.isIndividual == true) "개별 저장한 번호의 회차·조건입니다." else "저장한 번호는 유지하며, 예비 번호도 같은 회차·조건을 사용합니다.",
        )
        if (conditions != null && snapshot?.usesFourDigits == true) {
            val policy = requireNotNull(snapshot.pairMethod)
            val method = when {
                snapshot.isFourDigitsReplacement -> "개별 재생성"
                policy == PensionPairMethod.LEGACY -> "180723005번 · 끝 네 자리"
                else -> "첫 4세트"
            }
            Text("분석 기준 ${conditions.analysisThroughRound}회 · $method")
        } else if (conditions != null && snapshot?.usesCase3019875 == true) {
            val method = if (snapshot.isCase3019875Replacement) PENSION_CASE3019875_REPLACEMENT else PENSION_CASE3019875_SOURCE
            Text("분석 기준 ${conditions.analysisThroughRound}회 · $method")
        } else if (conditions != null && snapshot?.usesFirstFourSelection == true) {
            Text("분석 기준 ${conditions.analysisThroughRound}회 · 첫 4세트 끝자리 한 쌍 방식")
        } else if (conditions != null && snapshot?.usesCase55837 == true) {
            Text("분석 기준 ${conditions.analysisThroughRound}회 · 실험 55837번 방식")
        } else if (conditions != null && snapshot?.usesCase557 == true) {
            Text("분석 기준 ${conditions.analysisThroughRound}회 · 실험 557번 방식")
        } else if (conditions != null && snapshot?.usesCase36 == true) {
            Text("분석 기준 ${conditions.analysisThroughRound}회 · 실험 36번 방식")
            Text("과거 최빈 점수 구간 ${conditions.scoreBand} · 기준 동일 숫자 유형 ${conditions.duplicateLabel} · 통계 방식의 최빈 0점 자리 ${conditions.zeroScoreCount}개")
        } else if (conditions != null) {
            Text("분석 기준 ${conditions.analysisThroughRound}회 · 점수 ${conditions.scoreBand} · 동일 숫자 ${conditions.duplicateLabel} · 0점 자리 ${conditions.zeroScoreCount}개")
        } else {
            AppSupportText("생성 당시 입력·설정을 재현할 수 없습니다. 번호별 저장된 점수는 유지하며 예비 번호 생성은 제한합니다.")
        }
        if (snapshot?.isIndividual != true) uiState.backupUnavailableReason?.let { AppSupportText("예비 번호: $it") }
    }
}

@Composable
private fun GeneratorRuleRow(
    label: String,
    value: String,
) {
    Surface(
        shape = RoundedCornerShape(14.dp),
        color = MaterialTheme.colorScheme.surfaceVariant,
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 14.dp, vertical = 11.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(label, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Text(value, fontWeight = FontWeight.Bold, textAlign = TextAlign.End)
        }
    }
}

@Composable
private fun PensionLotteryGeneratedNumberCard(
    result: PensionLotteryGeneratedNumber,
    isRegenerating: Boolean,
    canRegenerate: Boolean,
    actionEnabled: Boolean,
    needsRegeneration: Boolean,
    onRegenerate: () -> Unit,
    onSave: () -> Unit,
) {
    val label = result.firstFourSlot?.let { "${it}번 세트" } ?: "추천 번호"
    AppSectionCard {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(AppSpacing.xs),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            AppSectionHeader(
                title = label,
                modifier = Modifier.weight(1f),
            )
            if (canRegenerate) PensionNumberActionIcon(
                icon = R.drawable.ic_stock_refresh,
                contentDescription = "$label 다시 생성",
                isLoading = isRegenerating, enabled = actionEnabled, onClick = onRegenerate,
            )
            PensionNumberActionIcon(
                icon = android.R.drawable.ic_menu_save,
                contentDescription = "$label 저장",
                enabled = actionEnabled && !needsRegeneration,
                onClick = onSave,
            )
        }
        PensionLotteryNumberRow(
            winningNumber = result.winningNumber,
            highlightedPositions = result.coldPositions,
        )
        if (result.generationSnapshot?.let { it.usesCase36 || it.usesCase557 || it.usesCase55837 || it.usesCase3019875 || it.usesFourDigits } == true) PensionLotteryObservedNumberStats(result)
        if (result.replacesSavedNumberId != null) AppSupportText("저장하면 원래 번호를 교체합니다.")
        if (needsRegeneration) AppSupportText(if (canRegenerate) "분석 입력·조건이 바뀌었습니다. 이 번호를 재생성한 뒤 저장해 주세요."
            else "이 번호는 재생성할 수 없습니다. 새 번호를 생성해 주세요.")
    }
}

@Composable
private fun PensionLotteryNumberExplanation(result: PensionLotteryGeneratedNumber) {
    if (result.generationSnapshot?.let { it.usesCase36 || it.usesCase557 || it.usesCase55837 || it.usesCase3019875 || it.usesFourDigits } == true) {
        PensionLotteryObservedNumberStats(result)
    } else {
        Text("${result.totalScore}점 · ${result.scoreBand} 구간 · 동일 숫자 ${result.duplicateLabel}", style = MaterialTheme.typography.bodyMedium)
    }
    AppSupportText("자리별 점수 ${result.digitScores.joinToString(" · ")}")
    if (result.coldPositions.isNotEmpty()) AppSupportText("미출현·저점 기준으로 뽑은 자리 · ${result.coldPositions.sorted().joinToString { generatorPositionLabel(it) }}")
    if (result.coldPriorityScores.isNotEmpty()) AppSupportText("해당 자리의 우선순위 점수 · ${result.coldPriorityScores.entries.sortedBy { it.key }.joinToString { "${generatorPositionLabel(it.key)} ${it.value}점" }}")
    result.generationSnapshot?.let { AppSupportText("대상 ${it.targetRoundNo}회차 · 분석 기준 ${it.analysisThroughRound}회차") }
}

@Composable
private fun PensionLotteryObservedNumberStats(result: PensionLotteryGeneratedNumber) {
    val cold = result.digitScores.indices.filter { result.digitScores[it] == 0 }
    Text("${result.totalScore}점 · ${result.scoreBand} 구간 · 동일 숫자 ${result.duplicateLabel}", style = MaterialTheme.typography.bodyMedium)
    AppSupportText("최근 16회 미출현 자리 · " + cold.joinToString { generatorPositionLabel(it) }.ifEmpty { "없음" })
}

@Composable
private fun PensionLotteryBackupNumberCard(
    backup: PensionLotteryBackupNumber,
    onDelete: () -> Unit,
) {
    Surface(
        shape = RoundedCornerShape(14.dp),
        color = MaterialTheme.colorScheme.surfaceVariant,
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text("예비 번호", fontWeight = FontWeight.Bold)
            PensionLotteryNumberRow(backup.number.winningNumber, compact = true)
            AppSecondaryButton(
                text = "예비 번호 삭제",
                onClick = onDelete,
                modifier = Modifier.fillMaxWidth(),
            )
        }
    }
}

@Composable
private fun PensionNumberActionIcon(
    @androidx.annotation.DrawableRes icon: Int,
    contentDescription: String,
    isLoading: Boolean = false,
    enabled: Boolean,
    onClick: () -> Unit,
) {
    Surface(
        shape = CircleShape,
        color = MaterialTheme.colorScheme.surfaceVariant,
        contentColor = MaterialTheme.colorScheme.primary,
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
    ) {
        if (isLoading) {
            Box(modifier = Modifier.size(48.dp), contentAlignment = Alignment.Center) {
                CircularProgressIndicator(
                    modifier = Modifier.size(19.dp),
                    strokeWidth = 2.dp,
                )
            }
        } else {
            AppIconButton(icon = icon, label = contentDescription, onClick = onClick, enabled = enabled)
        }
    }
}

@Composable
private fun PensionLotteryRoundHistorySection(
    round: PensionLotteryRoundHistory,
    uiState: PensionLotteryGeneratorUiState,
    allowManagement: Boolean = false,
    onRegenerate: ((String, String) -> Unit)? = null,
    onDelete: (PensionLotteryGenerationHistory) -> Unit,
    onGenerateBackup: (PensionLotteryGenerationType) -> Unit,
    onDeleteBackup: (PensionLotteryBackupNumber) -> Unit,
) {
    val numbers = remember(round) {
        round.generations.flatMap { history -> history.numbers.map { history to it } }
            .sortedBy { it.second.firstFourSlot ?: Int.MAX_VALUE }
    }
    AppSectionCard {
        AppSectionHeader(
            title = round.targetRoundNo?.let { "${it}회차 저장 번호" } ?: "회차 미확인 저장 번호",
            subtitle = "저장 완료 ${round.generations.sumOf { it.numbers.size }}개",
        )
        numbers.forEach { (history, result) -> key(history.generationId, result.winningNumber) {
            var expanded by rememberSaveable { mutableStateOf(false) }
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(4.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                result.firstFourSlot?.let { Text("$it", style = MaterialTheme.typography.labelMedium) }
                PensionLotteryNumberRow(result.winningNumber, compact = true, modifier = Modifier.weight(1f))
                if (onRegenerate != null && round.targetRoundNo?.let { it in uiState.regeneratableRounds } == true) AppSecondaryButton("재생성", { onRegenerate(history.generationId, result.winningNumber) },
                    enabled = uiState.canGenerate && !uiState.isGenerating && !uiState.isSaving, compact = true)
                AppSecondaryButton(if (expanded) "접기" else "해설", { expanded = !expanded }, compact = true)
            }
            if (expanded) PensionLotteryNumberExplanation(result)
        } }
        if (allowManagement) {
            var managing by rememberSaveable(round.targetRoundNo) { mutableStateOf(false) }
            AppSecondaryButton(if (managing) "관리 접기" else "번호 관리", { managing = !managing })
            if (managing) round.generations.forEach { history ->
                Text(history.numbers.joinToString(" · ") { it.winningNumber }, fontWeight = FontWeight.SemiBold)
                AppSupportText("${history.generatedAt.format(PensionGenerationTimeFormatter)} 생성")
                AppSecondaryButton(
                    text = if (history.numbers.size == 1) "이 번호 숨기기" else "함께 저장한 ${history.numbers.size}개 숨기기",
                    onClick = { onDelete(history) }, enabled = !uiState.isGenerating && !uiState.isSaving,
                )
                val latest = history.generationId == uiState.generationHistory.firstOrNull()?.generationId
                if (latest) PensionLotterySavedConditionsCard(uiState, history.numbers.first())
                history.numbers.forEach { result ->
                    val backup = uiState.backupNumbers.firstOrNull {
                        it.parentGenerationId == history.generationId && it.number.type == result.type
                    }
                    if (backup != null) PensionLotteryBackupNumberCard(backup, onDelete = { onDeleteBackup(backup) })
                    else if (latest && round.targetRoundNo?.let { it in uiState.regeneratableRounds } == true && result.generationSnapshot?.isIndividual != true) AppSecondaryButton(
                        text = if (uiState.generatingBackupType == result.type) "예비 번호 생성 중" else "${result.winningNumber} 예비 번호",
                        onClick = { onGenerateBackup(result.type) },
                        enabled = !uiState.hasUnsavedGeneration && uiState.backupUnavailableReason == null && !uiState.isGenerating && !uiState.isSaving,
                    )
                }
            }
        }
    }
}

private fun generatorPositionLabel(position: Int): String = when (position) {
    0 -> "십만 자리"
    1 -> "만 자리"
    2 -> "천 자리"
    3 -> "백 자리"
    4 -> "십 자리"
    else -> "일 자리"
}
