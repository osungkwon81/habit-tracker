package com.habittracker.ui.lotto

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Text
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.data.lotto.CANDIDATE_DRAW_PENDING
import com.habittracker.data.lotto.CANDIDATE_RECORD_READ_ERROR
import com.habittracker.data.lotto.CandidateRoundResult
import com.habittracker.data.lotto.CandidateRoundTotals
import com.habittracker.data.lotto.CandidateTicketResult
import com.habittracker.data.lotto.candidateGradeLabel
import com.habittracker.data.lotto.lottoCandidateHistoryLabels
import com.habittracker.data.lotto.LOTTO_SECOND_LABORATORY_HISTORY_KEY
import com.habittracker.data.lotto.LOTTO_THIRD_LABORATORY_HISTORY_KEY
import com.habittracker.data.lotto.LotteryProduct
import com.habittracker.data.lotto.LastSlotStudy
import com.habittracker.data.lotto.LottoGapBatchArm
import com.habittracker.data.lotto.LottoBatchCoverage
import com.habittracker.data.lotto.LottoGenerationMode
import com.habittracker.data.lotto.LottoFrequencyPoolStudy
import com.habittracker.data.lotto.LottoHedgePool
import com.habittracker.data.lotto.LottoRoundPortfolio
import com.habittracker.ui.components.AppBottomSheet
import com.habittracker.ui.components.AppChevron
import com.habittracker.ui.components.AppEmptyCard
import com.habittracker.ui.components.AppErrorState
import com.habittracker.ui.components.AppListItem
import com.habittracker.ui.components.AppLoadingCard
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSecondaryButton
import com.habittracker.ui.components.AppSectionCard
import com.habittracker.ui.components.AppSectionHeader
import com.habittracker.ui.components.AppSpacing
import com.habittracker.ui.components.AppSupportText
import com.habittracker.ui.components.AppTableRow
import com.habittracker.ui.components.AppTabs
import com.habittracker.ui.navigation.AppDestination

private val gradeOrder = listOf("1_AND_2", "1", "1_OR_2", "2", "2_OR_3", "3", "4", "5", "6", "7")

private fun CandidateRoundTotals.gradeSummary(ranked: Boolean): String {
    val grades = this.grades ?: return "세트 수 확인 불가"
    return gradeOrder.mapNotNull { grade ->
        val count = grades[grade]?.let { if (ranked) it.ranked else it.generated } ?: 0
        if (count > 0) "${candidateGradeLabel(grade)}($count)" else null
    }.joinToString("\n").ifEmpty { "미당첨" }
}

private fun CandidateTicketResult.ticketText(pension: Boolean, includeCount: Boolean = true): String {
    val unit = if (pension) "세트" else "게임"
    return buildList {
        if (includeCount) add("$count$unit")
        if (awaitingDraw) add("추첨 대기") else {
            for ((grade, n) in winningGrades) add("${candidateGradeLabel(grade)} $n$unit")
            if (winningGrades.isEmpty()) add(if (awaitingBonus) "일반 미당첨" else "미당첨")
            if (awaitingBonus) add("보너스 미확인")
        }
    }.joinToString("\n")
}

@Composable
internal fun LotteryCandidateHistoryScreen(destination: AppDestination, viewModel: LotteryCandidateHistoryViewModel,
    onOpenDestination: (AppDestination) -> Unit) {
    val pension = destination == AppDestination.PENSION_CANDIDATE_HISTORY
    val product = if (pension) LotteryProduct.PENSION_720 else LotteryProduct.LOTTO_645
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    var selectedRound by rememberSaveable(product) { mutableStateOf<Int?>(null) }
    var showExperiment by rememberSaveable(product) { mutableStateOf(false) }
    LaunchedEffect(product, viewModel) { viewModel.load(product) }

    state.rows.firstOrNull { it.round == selectedRound }?.let { row ->
        LottoRoundDetailsSheet(row = row, onDismiss = { selectedRound = null })
    }
    if (showExperiment && state.lastSlotCounts.isNotEmpty()) {
        LastSlotExperimentSheet(state.lastSlotCounts, onDismiss = { showExperiment = false })
    }

    AppScreen {
        item { LotterySectionNavigation(requireNotNull(destination.parent), destination, onOpenDestination) }
        if (state.rows.isNotEmpty()) {
            if (!pension) item {
                AppSupportText("실험실 1·2·3 전체 후보는 각각 12,000게임입니다. 이전 유형은 기록이 있는 회차에 표시합니다.")
            }
            items(state.rows, key = { it.round }) { row ->
                CandidateRoundSection(
                    row = row,
                    pension = pension,
                    onOpenDetails = { selectedRound = row.round },
                )
            }
        } else if (state.loaded && !state.loading && state.error == null) item {
            AppEmptyCard(if (pension) "저장한 번호나 구입 이력이 없습니다." else "아직 저장된 후보 기록이 없습니다.")
        }
        state.error?.let { error -> item { AppErrorState(error) } }
        if (state.loading || !state.loaded && state.error == null) item {
            AppLoadingCard(if (pension) "당첨 결과를 불러오는 중입니다." else "후보 기록을 불러오는 중입니다.")
        }
        else {
            if (!pension && state.lastSlotCounts.isNotEmpty()) item {
                AppSecondaryButton(text = "마지막 추천 실험 누적 결과",
                    onClick = { showExperiment = true }, modifier = Modifier.fillMaxWidth())
            }
            if (state.hasOlder) item {
                AppSecondaryButton(text = "이전 회차 더 보기", onClick = { viewModel.load(product, older = true) }, modifier = Modifier.fillMaxWidth())
            }
            item { AppSecondaryButton(text = "새로고침", onClick = { viewModel.load(product) }, modifier = Modifier.fillMaxWidth()) }
        }
    }
}

private enum class LottoRoundDetailTab(val label: String) {
    FREQUENCY("원본 생성"),
    RANGE("선택 범위"),
    LAST_SLOT("마지막 추천"),
    GAP("가점 비교"),
    PENDING("추첨 상태"),
}

private val CandidateRoundResult.drawPending: Boolean
    get() = CANDIDATE_DRAW_PENDING in notes || lottoRecommendations.values.any { it.awaitingDraw }

private fun CandidateRoundResult.detailTabs(): List<LottoRoundDetailTab> = buildList {
    if (lottoFrequencyPools.isNotEmpty()) add(LottoRoundDetailTab.FREQUENCY)
    if (lottoRangeStudies.isNotEmpty()) add(LottoRoundDetailTab.RANGE)
    if (slotStudies.isNotEmpty()) add(LottoRoundDetailTab.LAST_SLOT)
    if (middleGapReport != null || lottoBatches.any { it.before.grades != null || it.after.grades != null } ||
        (drawPending && lottoBatches.isNotEmpty())) {
        add(LottoRoundDetailTab.GAP)
    }
    if (isEmpty() && drawPending) add(LottoRoundDetailTab.PENDING)
}

@Composable
private fun CandidateRoundSection(
    row: CandidateRoundResult,
    pension: Boolean,
    onOpenDetails: () -> Unit,
) {
    val hasDetails = !pension && row.detailTabs().isNotEmpty()
    AppSectionCard {
        AppListItem(
            title = "${row.round}회",
            onClick = onOpenDetails.takeIf { hasDetails },
            trailingContent = if (hasDetails) {
                {
                    Row(verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(AppSpacing.xxs)) {
                        Text("상세 결과", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
                        AppChevron()
                    }
                }
            } else null,
        )
        BoxWithConstraints(Modifier.fillMaxWidth()) {
            val minimumWidth = (if (pension) 240.dp else 320.dp) * LocalDensity.current.fontScale.coerceAtLeast(1f)
            val tableWidth = maxOf(maxWidth, minimumWidth)
            Column(Modifier.horizontalScroll(rememberScrollState()).width(tableWidth)) {
                if (pension) {
                    AppTableRow(listOf("기록 · 세트 수", "당첨 결과"), header = true)
                    val saved = row.recommendation
                    val purchased = row.pensionPurchases
                    if (saved != null && saved == purchased) {
                        PensionResultRow("저장·구입", saved)
                    } else {
                        purchased?.let { PensionResultRow("실제 구매", it) }
                        saved?.let { PensionResultRow("저장 번호", it) }
                    }
                } else {
                    AppTableRow(listOf("방식", "전체 후보", "상위 260", "저장 추천"), header = true)
                    LottoStrategyRows(row)
                }
            }
        }
        val note = row.notes.joinToString(" · ")
        if (note.isNotEmpty()) {
            if (CANDIDATE_RECORD_READ_ERROR in row.notes) AppErrorState(note) else AppSupportText(note)
        }
    }
}

@Composable
private fun PensionResultRow(label: String, result: CandidateTicketResult) {
    AppTableRow(listOf("$label · ${result.count}세트", result.ticketText(true, false)))
}

@Composable
private fun LottoRoundDetailsSheet(row: CandidateRoundResult, onDismiss: () -> Unit) {
    val tabs = row.detailTabs()
    if (tabs.isEmpty()) return
    var choice by rememberSaveable(row.round) { mutableStateOf(tabs.first().name) }
    val tab = tabs.firstOrNull { it.name == choice } ?: tabs.first()
    val title = if (tabs.size == 1) "${row.round}회 ${tab.label}" else "${row.round}회 상세 결과"
    AppBottomSheet(title = title, onDismiss = onDismiss) {
        if (tabs.size > 1) {
            AppTabs(tabs.map { it.name to it.label }, tab.name) { choice = it }
        }
        key(tab) {
            Column(
                Modifier.weight(1f, fill = false).verticalScroll(rememberScrollState()).padding(bottom = AppSpacing.sm),
                verticalArrangement = Arrangement.spacedBy(AppSpacing.xs),
            ) {
                if (row.drawPending && row.lottoBatches.isEmpty() && row.middleGapReport == null) {
                    AppSupportText("공식 당첨번호가 들어오면 추천 결과를 확인할 수 있습니다.")
                }
                when (tab) {
                    LottoRoundDetailTab.FREQUENCY -> LottoStudyResults(row, frequency = true)
                    LottoRoundDetailTab.RANGE -> LottoStudyResults(row, frequency = false)
                    LottoRoundDetailTab.LAST_SLOT -> LottoLastSlotDetails(row)
                    LottoRoundDetailTab.GAP -> LottoGapDetails(row)
                    LottoRoundDetailTab.PENDING -> Unit
                }
            }
        }
    }
}

@Composable
private fun LottoLastSlotDetails(row: CandidateRoundResult) {
    for ((kind, study) in row.slotStudies) {
        val sources = if (kind == LastSlotStudy.NEXT_SHORTLIST) study.source else "${study.source} / ${study.otherSource}"
        AppSectionCard {
            AppSectionHeader(title = kind.title, subtitle = "$sources · 마지막 추천 1게임 · 4등 이상")
            study.shortlistHits?.let { (current, next) ->
                AppTableRow(listOf("압축 묶음의 당첨 후보", "기존 ${current}개", "다음 ${next}개"))
            }
            Column {
                val matches = study.matches
                val headers = if (matches == null) listOf("선택", "추첨 전 고정 번호") else listOf("선택 · 고정 번호", "추첨 결과")
                AppTableRow(headers, header = true)
                study.choices.forEachIndexed { index, number ->
                    val fixedNumber = number.replace(",", " ")
                    val count = matches?.get(index)
                    if (count == null) {
                        AppTableRow(listOf(kind.labels[index], fixedNumber))
                    } else {
                        val result = "본번호 ${count}개 · " + if (count >= 4) "목표 적중" else "미달"
                        AppTableRow(listOf("${kind.labels[index]}\n$fixedNumber", result))
                    }
                }
            }
        }
    }
}

@Composable
private fun LottoGapDetails(row: CandidateRoundResult) {
    if (row.drawPending) {
        if (row.lottoBatches.isNotEmpty()) {
            val strategies = row.lottoBatches.map { lottoCandidateHistoryLabels[it.strategy] ?: it.strategy }.distinct()
            AppSupportText("추첨 전 비교 묶음 등록 완료 · ${strategies.joinToString(" · ")}")
        }
    } else {
        for (batch in row.lottoBatches) {
            if (batch.before.grades == null && batch.after.grades == null) continue
            val strategy = lottoCandidateHistoryLabels[batch.strategy] ?: batch.strategy
            val source = batch.generatedAt?.let { "직접 생성 ${it.take(19).replace('T', ' ')}" } ?: "추첨 전 자동 비교"
            AppSectionCard {
                AppSectionHeader(title = strategy, subtitle = source)
                Column {
                    AppTableRow(listOf(if (batch.plannedFirstFive) "계획의 첫 5게임" else "최종 5게임", "추첨 결과"), header = true)
                    GapBatchRow("기존", batch.before)
                    GapBatchRow("가점", batch.after)
                }
            }
        }
    }
    row.middleGapReport?.let { AppSupportText(it) }
}

@Composable
private fun LastSlotExperimentSheet(countsByKind: Map<LastSlotStudy, Map<Int, Int>>, onDismiss: () -> Unit) {
    AppBottomSheet(title = "마지막 추천 실험 누적 결과", onDismiss = onDismiss) {
        Column(
            Modifier.weight(1f, fill = false).verticalScroll(rememberScrollState()).padding(bottom = AppSpacing.sm),
            verticalArrangement = Arrangement.spacedBy(AppSpacing.xs),
        ) {
            for ((kind, counts) in countsByKind.toSortedMap()) {
                AppSectionCard {
                    AppSectionHeader(title = kind.title, subtitle = "전체 평가 ${counts.values.sum()}회 · 마지막 1게임 4등 이상")
                    Column {
                        AppTableRow(listOf("선택별 결과", "적중 회차"), header = true)
                        for (mask in listOf(1, 2, 4, 3, 5, 6, 7, 0)) {
                            val count = counts[mask] ?: 0
                            if (count == 0 && mask in listOf(3, 5, 6, 7)) continue
                            val winners = kind.labels.filterIndexed { i, _ -> (mask and (1 shl i)) != 0 }
                            val label = when (winners.size) {
                                0 -> "모두 미적중"
                                1 -> "${winners.single()}만 적중"
                                else -> "${winners.joinToString("·")} 동시 적중"
                            }
                            AppTableRow(listOf(label, "${count}회"))
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun LottoStudyResults(row: CandidateRoundResult, frequency: Boolean) {
    fun prizes(counts: Map<String, Int>): String = gradeOrder.mapNotNull { grade ->
        counts[grade]?.takeIf { it > 0 }?.let { "${candidateGradeLabel(grade)} ${it}개" }
    }.joinToString("\n").ifEmpty { "미당첨" }
    for ((strategy, label) in lottoCandidateHistoryLabels) {
        if (frequency) row.lottoFrequencyPools[strategy]?.let { study ->
            val uniformComparison = LottoFrequencyPoolStudy.comparesWithUniform(study.policy)
            val actual = row.lottoPools[strategy]?.grades?.mapValues { it.value.generated }
            val actualLabel = when (study.policy) {
                LottoHedgePool.POLICY -> "핵심 번호 원본 40% 유지 · 추천"
                LottoFrequencyPoolStudy.DIVERSIFIED_TRIAL -> "빈도 반영 · 추천"
                else -> "균등 추출 · 추천"
            }
            val comparison = if (study.count < LottoGenerationMode.PRECISE.candidatePoolSize) "생성 미완료"
                else study.grades?.let(::prizes) ?: "추첨 대기"
            AppSectionCard {
                AppSectionHeader(title = label)
                Column {
                    AppTableRow(listOf("원본", "후보 수", "등위별 개수"), header = true)
                    AppTableRow(listOf(actualLabel, "12,000", actual?.let(::prizes) ?: "추첨 대기"))
                    AppTableRow(listOf(if (uniformComparison) "균등 추출 · 비교" else "빈도 반영 · 비교", "%,d".format(study.count), comparison))
                }
                if (uniformComparison) {
                    fun firstSet(grades: List<String?>?) = grades?.let { prizes(it.filterNotNull().groupingBy { grade -> grade }.eachCount()) } ?: "추첨 대기"
                    Column {
                        AppTableRow(listOf("첫 5게임", "실제 추천", "균등 비교"), header = true)
                        AppTableRow(listOf("당첨 결과", firstSet(study.frequencyFirstGrades), firstSet(study.uniformFirstGrades)))
                    }
                }
            }
        }
        if (!frequency) row.lottoRangeStudies[strategy]?.let { study ->
            AppSectionCard {
                AppSectionHeader(title = label, subtitle = "같은 원본·점수 순서에서 선택 범위만 바꾼 결과입니다.")
                Column {
                    AppTableRow(listOf("선택 범위", "첫 5게임", "첫 20게임"), header = true)
                    for ((name, arm) in listOf("상위 260개" to study.top260, "전체 12,000개" to study.fullPool)) {
                        fun result(count: Int): String = when {
                            arm.isEmpty() -> "후보 부족"
                            study.matches == null -> "추첨 대기"
                            else -> prizes(arm.take(count).mapNotNull(study.grades::get).groupingBy { it }.eachCount())
                        }
                        AppTableRow(listOf(name, result(LottoRoundPortfolio.GAMES_PER_SET), result(LottoBatchCoverage.PORTFOLIO_SIZE)))
                    }
                }
                if (study.top260.isEmpty()) AppSupportText("상위 260개 중 기존 추천과 겹치지 않는 후보가 ${study.eligibleTop}개여서 비교에서 제외합니다.")
                else AppSupportText("두 방식에서 함께 고른 게임 · 첫 20게임 중 ${study.top260.intersect(study.fullPool.toSet()).size}게임")
            }
        }
    }
}

@Composable
private fun LottoStrategyRows(row: CandidateRoundResult) {
    for ((strategy, label) in lottoCandidateHistoryLabels) {
        if ((strategy == "BALANCED" || strategy == "DIVERSIFIED" ||
                strategy == LOTTO_SECOND_LABORATORY_HISTORY_KEY || strategy == LOTTO_THIRD_LABORATORY_HISTORY_KEY) &&
            strategy !in row.lottoPools && strategy !in row.lottoRecommendations &&
            row.lottoBatches.none { it.strategy == strategy } && CANDIDATE_RECORD_READ_ERROR !in row.notes) continue
        val pool = row.lottoPools[strategy]
        val missing = when {
            strategy in row.lottoPools -> "추첨 대기"
            CANDIDATE_RECORD_READ_ERROR in row.notes || row.totals != null -> "확인 불가"
            else -> "기록 없음"
        }
        val source = if (pool?.direct == false) "\n연구용" else ""
        AppTableRow(listOf("$label$source", pool?.gradeSummary(false) ?: missing,
            pool?.gradeSummary(true) ?: missing, row.lottoRecommendations[strategy]?.ticketText(false) ?: "기록 없음"))
    }
    row.totals?.let { legacy ->
        AppTableRow(listOf("방식 미확인", legacy.gradeSummary(false), legacy.gradeSummary(true), "—"))
    }
}

@Composable
private fun GapBatchRow(label: String, arm: LottoGapBatchArm) {
    val result = arm.grades?.filterNotNull()?.let { grades ->
        grades.groupingBy { it }.eachCount().toSortedMap().entries.joinToString("\n") { (grade, count) ->
            "${candidateGradeLabel(grade)} ${count}장"
        }.ifEmpty { "미당첨" }
    } ?: "결과 기록 없음"
    AppTableRow(listOf(label, result))
}

