package com.habittracker.ui.lotto

import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.sizeIn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Text
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.habittracker.data.lotto.CANDIDATE_DRAW_PENDING
import com.habittracker.data.lotto.CANDIDATE_RECORD_READ_ERROR
import com.habittracker.data.lotto.CandidateRoundResult
import com.habittracker.data.lotto.CandidateRoundTotals
import com.habittracker.data.lotto.CandidateTicketResult
import com.habittracker.data.lotto.candidateGradeLabel
import com.habittracker.data.lotto.lottoCandidateHistoryLabels
import com.habittracker.data.lotto.LotteryProduct
import com.habittracker.data.lotto.LastSlotStudy
import com.habittracker.data.lotto.LottoGapBatchArm
import com.habittracker.data.lotto.LottoBatchCoverage
import com.habittracker.data.lotto.LottoGenerationMode
import com.habittracker.data.lotto.LottoFrequencyPoolStudy
import com.habittracker.data.lotto.LottoHedgePool
import com.habittracker.data.lotto.LottoRoundPortfolio
import com.habittracker.ui.components.AppEmptyCard
import com.habittracker.ui.components.AppHeroCard
import com.habittracker.ui.components.AppLoadingCard
import com.habittracker.ui.components.AppScreen
import com.habittracker.ui.components.AppSecondaryButton
import com.habittracker.ui.components.AppSectionHeader
import com.habittracker.ui.components.AppSelectableChip
import com.habittracker.ui.components.AppSupportText
import com.habittracker.ui.components.AppTableRow
import com.habittracker.ui.navigation.AppDestination

private val gradeOrder = listOf("1_AND_2", "1", "1_OR_2", "2", "2_OR_3", "3", "4", "5", "6", "7")

private fun gradeCell(label: String, count: Int, pension: Boolean) =
    if (pension) "$label(${count}세트)" else "$label($count)"

private fun CandidateRoundTotals.gradeSummary(ranked: Boolean, pension: Boolean = false, bonusKnown: Boolean = true): String {
    val grades = this.grades ?: return "세트 수 확인 불가"
    fun count(grade: String) = grades[grade]?.let { if (ranked) it.ranked else it.generated } ?: 0
    return buildList {
        for (grade in gradeOrder) {
            val n = count(grade)
            if (n > 0) add(gradeCell(candidateGradeLabel(grade), n, pension))
        }
        if (pension) {
            val bonus = count("BONUS")
            if (!bonusKnown) {
                if (isEmpty()) add("일반 미당첨")
                add("보너스 미확인")
            } else if (bonus > 0) add(gradeCell("보너스", bonus, pension))
        }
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
    var expanded by rememberSaveable(product) { mutableStateOf<Int?>(null) }
    var showExperiment by rememberSaveable(product) { mutableStateOf(false) }
    LaunchedEffect(product, viewModel) { viewModel.load(product) }
    val headers = if (pension) listOf("집계 범위", "대상", "당첨 결과")
        else listOf("방식", "전체 후보", "상위 260", "저장 추천")
    AppScreen {
        item { AppHeroCard(title = "${product.label} 후보 당첨표") }
        item { LotterySectionNavigation(requireNotNull(destination.parent), destination, onOpenDestination) }
        if (state.rows.isNotEmpty()) {
            item { AppSectionHeader(title = "회차별 후보와 추천 결과",
                subtitle = if (pension) "저장 추천과 번호를 등록한 구매는 회차 전체 기록입니다. 후보는 추첨 전 마지막 한 묶음입니다."
                else "균형형과 실험실의 전체 후보는 각각 12,000게임입니다. 분산형은 기록이 있는 회차에 표시합니다.") }
            item { AppTableRow(headers, header = true) }
            items(state.rows, key = { it.round }) { row ->
                val totals = row.totals
                val pending = CANDIDATE_DRAW_PENDING in row.notes || row.recommendation?.awaitingDraw == true || row.pensionPurchases?.awaitingDraw == true ||
                    row.lottoRecommendations.values.any { it.awaitingDraw }
                val hasBatchResults = row.lottoBatches.any { it.before.grades != null || it.after.grades != null }
                val hasDetails = pending || (pension && totals != null) || hasBatchResults || row.middleGapReport != null ||
                    row.slotStudies.isNotEmpty() || row.lottoRangeStudies.isNotEmpty() || row.lottoFrequencyPools.isNotEmpty()
                val open = expanded == row.round && hasDetails
                Column {
                    val modifier = if (!hasDetails) Modifier else Modifier
                        .clickable(role = Role.Button, onClickLabel = if (open) "상세 접기" else "회차 상세 보기") {
                            expanded = if (open) null else row.round
                        }.semantics { stateDescription = if (open) "펼침" else "접힘" }.sizeIn(minHeight = 48.dp)
                    Column(modifier.fillMaxWidth()) {
                        Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp),
                            horizontalArrangement = Arrangement.SpaceBetween) {
                            Text("${row.round}회", style = MaterialTheme.typography.titleSmall)
                            if (hasDetails) Text(if (open) "상세 접기" else "상세 보기", style = MaterialTheme.typography.labelMedium)
                        }
                        if (pension) PensionCandidateRows(row, pending) else LottoStrategyRows(row)
                        val notes = if (row.recommendation?.awaitingDraw == true) row.notes - CANDIDATE_DRAW_PENDING else row.notes
                        val note = notes.joinToString(" · ")
                        if (note.isNotEmpty()) AppSupportText(note, modifier = Modifier.padding(horizontal = 12.dp))
                    }
                    if (open) Column(Modifier.fillMaxWidth().padding(start = 12.dp, top = 4.dp)) details@{
                        if (!pension) {
                            val sections = buildList {
                                if (row.lottoFrequencyPools.isNotEmpty()) add("원본 생성")
                                if (row.lottoRangeStudies.isNotEmpty()) add("선택 범위")
                                if (row.slotStudies.isNotEmpty() || row.lottoBatches.isNotEmpty() || row.middleGapReport != null || isEmpty()) add("추천 기록")
                            }
                            var choice by rememberSaveable(row.round) { mutableStateOf(sections.first()) }
                            val section = choice.takeIf(sections::contains) ?: sections.first()
                            if (sections.size > 1) Row(Modifier.horizontalScroll(rememberScrollState()),
                                horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                for (name in sections) AppSelectableChip(name, section == name, { choice = name })
                            }
                            if (section != "추천 기록") {
                                LottoStudyResults(row, frequency = section == "원본 생성")
                                return@details
                            }
                        }
                        for ((kind, study) in row.slotStudies) {
                            val target = if (pension) "일반 5등 이상" else "4등 이상"
                            val sources = if (kind == LastSlotStudy.NEXT_SHORTLIST) study.source else "${study.source} / ${study.otherSource}"
                            AppSectionHeader(title = kind.title, subtitle = "$sources · 마지막 추천 1개 · $target")
                            study.shortlistHits?.let { (current, next) ->
                                AppTableRow(listOf("압축 묶음의 당첨 후보", "기존 ${current}개", "다음 ${next}개"))
                            }
                            val matches = study.matches
                            val headers = if (matches == null) listOf("선택", "추첨 전 고정 번호") else listOf("선택", "고정 번호", "추첨 결과")
                            AppTableRow(headers, header = true)
                            study.choices.forEachIndexed { i, number ->
                                val cells = listOf(kind.labels[i], number.replace(",", " "))
                                val count = matches?.get(i)
                                AppTableRow(if (count == null) cells else cells + ("${if (pension) "끝 ${count}자리" else "본번호 ${count}개"} · " +
                                    if (count >= (if (pension) 3 else 4)) "목표 적중" else "미달"))
                            }
                        }
                        if (pending) {
                            if (row.lottoBatches.isNotEmpty()) {
                                val strategies = row.lottoBatches.map { lottoCandidateHistoryLabels[it.strategy] ?: it.strategy }.distinct()
                                AppSupportText("추첨 전 비교 묶음 등록 완료 · ${strategies.joinToString(" · ")}")
                            } else if (row.middleGapReport == null) AppSupportText("공식 당첨번호가 들어오면 추천 결과를 확인할 수 있습니다.")
                        } else {
                            for (batch in row.lottoBatches) {
                                if (batch.before.grades == null && batch.after.grades == null) continue
                                val strategy = lottoCandidateHistoryLabels[batch.strategy] ?: batch.strategy
                                val source = batch.generatedAt?.let { "직접 생성 ${it.take(19).replace('T', ' ')}" } ?: "추첨 전 자동 비교"
                                AppSupportText("$strategy · $source")
                                AppTableRow(listOf(if (batch.plannedFirstFive) "계획의 첫 5게임" else "최종 5게임", "추첨 결과"), header = true)
                                GapBatchRow("기존", batch.before)
                                GapBatchRow("가점", batch.after)
                            }
                        }
                        if (pension && !pending && totals != null && row.pensionRankedWinners == null)
                            AppSupportText("압축 당첨번호와 저장 추천·구매를 대조할 기록이 없습니다.")
                        val saved = row.recommendation
                        val winners = row.pensionRankedWinners
                        if (pension && !pending && !winners.isNullOrEmpty()) {
                            AppTableRow(listOf("마지막 압축 당첨", "저장 추천에 포함", "구매에 포함"), header = true)
                            for (grade in gradeOrder + "BONUS") {
                                val numbers = winners[grade]?.toSet() ?: continue
                                val kept = numbers.count { it in saved?.pensionNumbers.orEmpty() }
                                val bought = numbers.count { it in row.pensionPurchases?.pensionNumbers.orEmpty() }
                                AppTableRow(listOf("${candidateGradeLabel(grade)} ${numbers.size}세트", "${kept}세트", "${bought}세트"))
                            }
                        }
                        if (row.middleGapReport != null) AppSupportText(row.middleGapReport)
                    }
                }
            }
        } else if (state.loaded && !state.loading && state.error == null) item { AppEmptyCard("아직 저장된 후보 기록이 없습니다.") }
        state.error?.let { error -> item { Text(error) } }
        if (state.loading || !state.loaded && state.error == null) item { AppLoadingCard("후보 기록을 불러오는 중입니다.") }
        else {
            if (state.lastSlotCounts.isNotEmpty()) item {
                AppSecondaryButton(text = "마지막 추천 실험 누적 결과 " + if (showExperiment) "접기" else "보기",
                    onClick = { showExperiment = !showExperiment }, modifier = Modifier.fillMaxWidth())
                if (showExperiment) for ((kind, counts) in state.lastSlotCounts.toSortedMap()) {
                    AppSectionHeader(title = kind.title, subtitle = "전체 평가 ${counts.values.sum()}회")
                    AppTableRow(listOf(if (pension) "마지막 1세트 일반 5등 이상" else "마지막 1게임 4등 이상", "적중 회차"), header = true)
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
            if (state.hasOlder) item {
                AppSecondaryButton(text = "이전 회차 더 보기", onClick = { viewModel.load(product, older = true) }, modifier = Modifier.fillMaxWidth())
            }
            item { AppSecondaryButton(text = "새로고침", onClick = { viewModel.load(product) }, modifier = Modifier.fillMaxWidth()) }
        }
    }
}

@Composable
private fun PensionCandidateRows(row: CandidateRoundResult, pending: Boolean) {
    val saved = row.recommendation
    val purchased = row.pensionPurchases
    val hidden = saved?.hiddenCount ?: 0
    val savedLabel = if (saved == null) "저장 추천" else "저장 추천 ${saved.count}세트" +
        if (hidden > 0) "\n숨김 ${hidden}세트 포함" else ""
    AppTableRow(listOf("회차 전체", savedLabel, saved?.ticketText(true, false) ?: "기록 없음"))
    AppTableRow(listOf("회차 전체", purchased?.let { "실제 구매 ${it.count}세트" } ?: "실제 구매",
        purchased?.ticketText(true, false) ?: "번호 등록 없음"))
    val totals = row.totals
    val scope = when (totals?.direct) {
        true -> "마지막 직접 생성"
        false -> "마지막 연구용"
        null -> "후보"
    }
    val missing = if (pending) "추첨 대기" else "확인 불가"
    AppTableRow(listOf(scope, "전체 후보" + if (totals != null) " 250세트" else "", totals?.gradeSummary(false, true, row.bonusKnown) ?: missing))
    AppTableRow(listOf(scope, "압축 후보" + if (totals != null) " 50세트" else "", totals?.gradeSummary(true, true, row.bonusKnown) ?: missing))
}

@Composable
private fun LottoStudyResults(row: CandidateRoundResult, frequency: Boolean) {
    fun prizes(counts: Map<String, Int>): String = gradeOrder.mapNotNull { grade ->
        counts[grade]?.takeIf { it > 0 }?.let { "${candidateGradeLabel(grade)} ${it}개" }
    }.joinToString("\n").ifEmpty { "미당첨" }
    for ((strategy, label) in lottoCandidateHistoryLabels) {
        if (frequency) row.lottoFrequencyPools[strategy]?.let { study ->
            AppSectionHeader(title = label)
            AppTableRow(listOf("원본", "후보 수", "등위별 개수"), header = true)
            val uniformComparison = LottoFrequencyPoolStudy.comparesWithUniform(study.policy)
            val actual = row.lottoPools[strategy]?.grades?.mapValues { it.value.generated }
            val actualLabel = when (study.policy) {
                LottoHedgePool.POLICY -> "핵심 번호 원본 40% 유지 · 추천"
                LottoFrequencyPoolStudy.DIVERSIFIED_TRIAL -> "빈도 반영 · 추천"
                else -> "균등 추출 · 추천"
            }
            AppTableRow(listOf(actualLabel, "12,000", actual?.let(::prizes) ?: "추첨 대기"))
            val comparison = if (study.count < LottoGenerationMode.PRECISE.candidatePoolSize) "생성 미완료"
                else study.grades?.let(::prizes) ?: "추첨 대기"
            AppTableRow(listOf(if (uniformComparison) "균등 추출 · 비교" else "빈도 반영 · 비교", "%,d".format(study.count), comparison))
            if (uniformComparison) {
                fun firstSet(grades: List<String?>?) = grades?.let { prizes(it.filterNotNull().groupingBy { grade -> grade }.eachCount()) } ?: "추첨 대기"
                AppTableRow(listOf("첫 5게임", "실제 추천", "균등 비교"), header = true)
                AppTableRow(listOf("당첨 결과", firstSet(study.frequencyFirstGrades), firstSet(study.uniformFirstGrades)))
            }
        }
        if (!frequency) row.lottoRangeStudies[strategy]?.let { study ->
            AppSectionHeader(title = label, subtitle = "같은 원본·점수 순서에서 선택 범위만 바꾼 결과입니다.")
            AppTableRow(listOf("선택 범위", "첫 5게임", "첫 20게임"), header = true)
            for ((name, arm) in listOf("상위 260개" to study.top260, "전체 12,000개" to study.fullPool)) {
                fun result(count: Int): String = when {
                    arm.isEmpty() -> "후보 부족"
                    study.matches == null -> "추첨 대기"
                    else -> prizes(arm.take(count).mapNotNull(study.grades::get).groupingBy { it }.eachCount())
                }
                AppTableRow(listOf(name, result(LottoRoundPortfolio.GAMES_PER_SET), result(LottoBatchCoverage.PORTFOLIO_SIZE)))
            }
            if (study.top260.isEmpty()) AppSupportText("상위 260개 중 기존 추천과 겹치지 않는 후보가 ${study.eligibleTop}개여서 비교에서 제외합니다.")
            else AppSupportText("두 방식에서 함께 고른 게임 · 첫 20게임 중 ${study.top260.intersect(study.fullPool.toSet()).size}게임")
        }
    }
}

@Composable
private fun LottoStrategyRows(row: CandidateRoundResult) {
    for ((strategy, label) in lottoCandidateHistoryLabels) {
        if (strategy == "DIVERSIFIED" && strategy !in row.lottoPools && strategy !in row.lottoRecommendations &&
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

