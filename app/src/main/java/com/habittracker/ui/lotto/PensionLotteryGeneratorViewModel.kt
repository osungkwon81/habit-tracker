package com.habittracker.ui.lotto

import android.util.Log
import androidx.lifecycle.ViewModel
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.viewModelScope
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import com.habittracker.data.local.entity.PensionLotteryGeneratedNumberEntity
import com.habittracker.data.repository.HabitRepository
import com.habittracker.data.lotto.lotteryEvaluationNow
import com.habittracker.data.lotto.lotteryEvaluationDeadline
import com.habittracker.data.lotto.LotteryProduct
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.ensureActive
import com.habittracker.data.lotto.PensionOperatingSetting
import com.habittracker.data.lotto.PensionShortlistComparison
import com.habittracker.data.lotto.LotteryCandidateArchive
import com.habittracker.data.lotto.LottoDesignRecordJson
import com.habittracker.data.lotto.PensionExperimentSummary
import com.habittracker.data.lotto.PensionFirstFourPlan
import com.habittracker.data.lotto.PensionFourDigits
import com.habittracker.data.lotto.PensionCase18487575
import java.math.BigInteger
import java.time.LocalDateTime
import java.time.Duration
import java.time.temporal.TemporalAdjusters
import java.security.MessageDigest
import java.util.UUID
import kotlin.math.roundToInt
import kotlin.random.Random

class PensionLotteryGeneratorViewModel(
    private val repository: HabitRepository,
    private val savedStateHandle: SavedStateHandle,
) : ViewModel() {
    val autoImprovementState = repository.autoImprovement.state(com.habittracker.data.lotto.LotteryProduct.PENSION_720)

    fun refreshAutoImprovement() = viewModelScope.launch {
        repository.autoImprovement.refresh(com.habittracker.data.lotto.LotteryProduct.PENSION_720)
    }

    fun setAutoImprovementEnabled(enabled: Boolean) = viewModelScope.launch {
        try { repository.autoImprovement.setEnabled(com.habittracker.data.lotto.LotteryProduct.PENSION_720, enabled) }
        catch (cancelled: CancellationException) { throw cancelled }
        catch (error: Exception) {
            Log.e("LotteryAutoImprovement", "product=PENSION_720 phase=setting failed", error)
            statusMessage.value = error.message ?: "자동 개선 설정 실패"
        }
    }

    fun startHistoricalImprovement() {
        try { repository.autoImprovement.startHistorical(com.habittracker.data.lotto.LotteryProduct.PENSION_720) }
        catch (error: Exception) {
            Log.e("LotteryAutoImprovement", "product=PENSION_720 phase=schedule failed", error)
            statusMessage.value = error.message ?: "과거 비교 예약 실패"
        }
    }
    fun rollbackAutoImprovement() = viewModelScope.launch { repository.autoImprovement.rollback(LotteryProduct.PENSION_720) }

    private val draws = repository.observeAllPensionLotteryDraws()
        .stateIn(viewModelScope, SharingStarted.Eagerly, emptyList())
    private val storedGeneratedNumbers = repository.observePensionLotteryGeneratedNumbers()
        .stateIn(viewModelScope, SharingStarted.Eagerly, emptyList())
    private val pendingGeneratedNumbers = savedStateHandle.getStateFlow(
        "pension.pendingNumbers", arrayListOf<PensionLotteryGeneratedNumber>(),
    )
    private val statusMessage = MutableStateFlow<String?>(null)
    private val isGenerating = MutableStateFlow(false)
    private val isSaving = MutableStateFlow(false)
    private val regeneratingNumber = MutableStateFlow<String?>(null)
    private val generatingBackupType = MutableStateFlow<PensionLotteryGenerationType?>(null)
    private val operatingSetting = MutableStateFlow<PensionOperatingSetting?>(null)
    private val experimentState = MutableStateFlow(PensionExperimentUiState())
    internal val experimentUiState: StateFlow<PensionExperimentUiState> = experimentState
    private var experimentJob: Job? = null

    init { refreshExperiments() }

    private suspend fun currentAnalysis(savedDraws: List<PensionLotteryDrawEntity>): PensionLotteryGeneratorAnalysis? {
        requireNotNull(operatingSetting.value) { "승인 설정을 확인하지 못했습니다. 기록·설정을 새로고침해 주세요." }
        val setting = repository.pensionExperiments.setting()
        operatingSetting.value = setting
        return directAnalysis(savedDraws)
    }

    private fun directAnalysis(saved: List<PensionLotteryDrawEntity>): PensionLotteryGeneratorAnalysis? {
        val analysis = buildGeneratorAnalysis(saved, softLastDigit = true) ?: return null
        return analysis.copy(generationSnapshot = analysis.generationSnapshot.forFourDigits(PensionPairMethod.CASE_6170005370782))
    }

    internal fun refreshExperiments() = experimentOperation { reloadExperiments() }
    internal fun registerExperiment(document: ByteArray) = experimentOperation {
        repository.pensionExperiments.register(document, repository.getPensionExperimentInput())
        reloadExperiments(); statusMessage.value = "연금 실험을 등록했습니다. 비교 계산은 실행하지 않았습니다."
    }
    internal fun captureExperiment(id: String, target: Int) = experimentOperation {
        repository.pensionExperiments.capture(id, target, repository.getPensionExperimentInput())
        reloadExperiments(); statusMessage.value = "$target 회차의 추첨 전 입력과 추천 제외 목록을 확정했습니다."
    }
    internal fun executeExperiment(id: String) = experimentOperation {
        repository.pensionExperiments.execute(id, repository.getPensionExperimentInput())
        reloadExperiments(); statusMessage.value = "연금 비교 계산과 전체 결과 기록을 완료했습니다."
    }
    internal fun approveExperiment(id: String, reason: String) = experimentOperation {
        repository.pensionExperiments.approve(id, repository.getPensionExperimentInput(), reason)
        reloadExperiments(); statusMessage.value = "승인 설정을 운영 생성에 적용했습니다. 기존 번호와 기록은 보존됩니다."
    }
    internal fun rollbackExperimentSetting(reason: String) = experimentOperation {
        repository.pensionExperiments.rollback(reason)
        reloadExperiments(); statusMessage.value = "이전 승인 설정으로 복구했습니다. 기존 기록은 보존됩니다."
    }
    internal fun cancelExperiment() { experimentJob?.cancel() }
    internal fun reportExperimentImportError(message: String) { statusMessage.value = message }
    private suspend fun reloadExperiments() {
        val setting = repository.pensionExperiments.setting()
        val summaries = repository.pensionExperiments.list()
        operatingSetting.value = setting
        experimentState.value = experimentState.value.copy(operating = setting, experiments = summaries, issue = null)
    }
    private fun experimentOperation(action: suspend () -> Unit) {
        if (experimentState.value.busy || isGenerating.value || isSaving.value) {
            statusMessage.value = "진행 중인 생성·저장·실험 작업이 끝난 뒤 다시 시도해 주세요."
            return
        }
        experimentState.value = experimentState.value.copy(busy = true)
        experimentJob = viewModelScope.launch {
            try { action() }
            catch (cancelled: CancellationException) { statusMessage.value = "작업을 취소했습니다. 기록을 새로고침해 상태를 확인하세요."; throw cancelled }
            catch (error: Exception) {
                operatingSetting.value = null
                experimentState.value = experimentState.value.copy(operating = null, issue = error.message)
                statusMessage.value = error.message ?: "연금 실험 처리에 실패했습니다."
            } finally { experimentState.value = experimentState.value.copy(busy = false) }
        }
    }
    private val regenerationClock = flow {
        val firstDeadline = lotteryEvaluationDeadline(LotteryProduct.PENSION_720, 1)
        while (true) {
            val now = lotteryEvaluationNow()
            emit(now)
            val boundary = now.toLocalDate().with(TemporalAdjusters.nextOrSame(firstDeadline.dayOfWeek)).atTime(firstDeadline.toLocalTime())
            val nextBoundary = if (boundary.isAfter(now)) boundary else boundary.plusWeeks(1)
            delay(Duration.between(now, nextBoundary).toMillis().coerceAtLeast(1))
        }
    }
    private val operationState = combine(
        statusMessage,
        isGenerating,
        isSaving,
        regeneratingNumber,
        generatingBackupType,
    ) { message, generating, saving, regenerating, generatingBackup ->
        PensionLotteryGeneratorOperationState(message, generating, saving, regenerating, generatingBackup)
    }.combine(regenerationClock) { operation, now -> operation.copy(now = now) }

    private val analysisState = combine(draws, operatingSetting) { saved, setting ->
        saved to setting?.let { directAnalysis(saved) }
    }.flowOn(Dispatchers.Default)
    private val historyState = combine(draws, storedGeneratedNumbers) { saved, entities ->
        val history = buildGenerationHistory(entities)
        PensionLotteryStoredGenerationState(history, buildBackupNumbers(entities),
            restoreGenerationAnalysis(history.firstOrNull()?.numbers.orEmpty(), saved),
            history.groupBy { it.targetRoundNo }.map { (round, generations) -> PensionLotteryRoundHistory(round, generations) })
    }.flowOn(Dispatchers.Default)

    val performanceUiState: StateFlow<PensionLotteryPerformanceSummary?> = combine<
        List<PensionLotteryDrawEntity>, List<PensionLotteryGeneratedNumberEntity>, PensionLotteryPerformanceSummary?
    >(draws, storedGeneratedNumbers) { saved, entities -> buildPensionLotteryPerformance(saved, entities) }
        .flowOn(Dispatchers.Default)
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)

    val uiState: StateFlow<PensionLotteryGeneratorUiState> = combine(
        analysisState,
        historyState,
        pendingGeneratedNumbers,
        operationState,
        experimentState,
    ) { (savedDraws, analysis), stored, pendingNumbers, operation, experiment ->
        val generationHistory = stored.history
        val backupNumbers = stored.backups
        val generatedNumbers = pendingNumbers.toList()
        val outdatedNumbers = if (analysis == null) emptySet() else generatedNumbers.filter { number ->
            number.generationSnapshot?.isUsableWith(analysis.generationSnapshot) != true
        }.map { it.winningNumber }.toSet()
        val hasLatestConditionsChanged = outdatedNumbers.isNotEmpty()
        val regeneratableRounds = (stored.rounds.mapNotNull { it.targetRoundNo } +
            pendingNumbers.mapNotNull { it.generationSnapshot?.targetRoundNo }).distinct().filter {
            canRegeneratePensionRound(it, savedDraws.firstOrNull()?.roundNo, operation.now)
        }.toSet()
        PensionLotteryGeneratorUiState(
            latestRoundNo = savedDraws.firstOrNull()?.roundNo,
            totalDrawCount = savedDraws.size,
            targetScoreBand = analysis?.targetScoreBand,
            targetScoreBandDrawCount = analysis?.targetScoreBandDrawCount ?: 0,
            targetDuplicateLabel = analysis?.targetDuplicateLabel,
            targetDuplicateDrawCount = analysis?.targetDuplicateDrawCount ?: 0,
            targetZeroScoreCount = analysis?.targetZeroScoreCount,
            targetZeroScoreDrawCount = analysis?.targetZeroScoreDrawCount ?: 0,
            appearedLastDigitCandidates = analysis?.topAppearedLastDigits.orEmpty(),
            coldMixLastDigitCandidates = analysis?.let(::preferredColdMixLastDigits).orEmpty(),
            generatedNumbers = generatedNumbers,
            generationHistory = generationHistory,
            roundHistory = stored.rounds,
            currentRoundHistory = analysis?.generationSnapshot?.targetRoundNo?.let { target ->
                stored.rounds.firstOrNull { it.targetRoundNo == target }
            } ?: stored.rounds.firstOrNull(),
            backupNumbers = backupNumbers,
            statusMessage = operation.statusMessage,
            isGenerating = operation.isGenerating,
            isSaving = operation.isSaving,
            regeneratingNumber = operation.regeneratingNumber,
            regeneratableRounds = regeneratableRounds,
            outdatedNumbers = outdatedNumbers,
            generatingBackupType = operation.generatingBackupType,
            hasUnsavedGeneration = pendingNumbers.isNotEmpty(),
            hasGenerationConditionChanged = pendingNumbers.isNotEmpty() && hasLatestConditionsChanged,
            hasLatestConditionsChanged = hasLatestConditionsChanged,
            savedGenerationConditions = stored.analysis?.let { savedAnalysis ->
                PensionLotterySavedGenerationConditions(savedAnalysis.generationSnapshot.analysisThroughRound,
                    savedAnalysis.targetScoreBand, savedAnalysis.targetDuplicateLabel, savedAnalysis.targetZeroScoreCount,
                    savedAnalysis.topAppearedLastDigits, preferredColdMixLastDigits(savedAnalysis))
            },
            backupUnavailableReason = when {
                experiment.busy -> "실험 작업 완료 후 생성 가능"
                operatingSetting.value == null -> "승인 설정 확인 필요"
                stored.analysis == null -> "생성 당시 입력·설정 확인 불가"
                else -> null
            },
            canGenerate = analysis != null && !experiment.busy,
        )
    }.stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5_000),
        initialValue = PensionLotteryGeneratorUiState(),
    )

    fun clearStatusMessage() {
        statusMessage.value = null
    }

    fun generateFourSets() {
        if (isGenerating.value || isSaving.value || experimentState.value.busy) return
        val savedDraws = draws.value
        val drafts = pendingGeneratedNumbers.value.toList()
        val saved = storedGeneratedNumbers.value.filterNot(PensionLotteryGeneratedNumberEntity::isControl)
        val excluded = (drafts.map { it.winningNumber } + saved.map { it.winningNumber }).toSet()
        isGenerating.value = true
        viewModelScope.launch {
            statusMessage.value = null
            try {
                val generated = withContext(Dispatchers.Default) {
                    val current = requireNotNull(currentAnalysis(savedDraws)) { "번호 생성을 위해 당첨번호가 17회 이상 필요합니다." }
                    val snapshot = current.generationSnapshot
                    val round = snapshot.targetRoundNo
                    val started = saved.any { it.targetRoundNo == round } || drafts.any { it.generationSnapshot?.targetRoundNo == round }
                    val coroutine = kotlinx.coroutines.currentCoroutineContext()
                    val generator by lazy { PensionCase18487575(savedDraws) }
                    // 이전 버전에서 후보만 확정한 채 중단된 회차의 복구에만 필요하다.
                    val weights by lazy { pensionCase55837Weights(savedDraws) }
                    val active = saved.filter { !it.isHidden && it.targetRoundNo == round }.mapNotNull { it.toGeneratedNumber() } +
                        drafts.filter { it.generationSnapshot?.targetRoundNo == round }
                    val occupied = active.mapNotNull { it.firstFourSlot }.toSet()
                    repository.generateFirstPensionSets(snapshot, excluded, started, occupied, createStage = { frozen, type, seed, first ->
                        val method = frozen.pairMethod
                        if (method != null) {
                            val start = (seed % 32L).toInt() + 1
                            require(start == 1 || start == 3)
                            val previous = if (start == 3) {
                                active.lastOrNull { it.firstFourSlot == 2 }?.winningNumber ?: requireNotNull(first)
                            } else null
                            val pair = when (method) {
                                PensionPairMethod.CASE_6170005370782 ->
                                    generator.pair(start, previous, excluded, useCase6170005370782 = true)
                                PensionPairMethod.CASE_18487575 -> generator.pair(start, previous, excluded)
                                PensionPairMethod.LEGACY -> {
                                    val suffixes = PensionFourDigits(savedDraws)
                                    val sampler = Pension3019875Sampler(savedDraws, seed, excluded) { coroutine.ensureActive() }
                                    val fixed = mutableMapOf<Int, String>()
                                    if (previous != null) fixed[2] = previous
                                    (start..(start + 1)).map { slot ->
                                        sampler.pick(slot, fixed, suffix = suffixes.suffix(slot)).also { fixed[slot] = it }
                                    }
                                }
                            }
                            coroutine.ensureActive()
                            val slots = pair.indices.toList()
                            return@generateFirstPensionSets mapOf("pool" to pair, "ranked" to slots, "selected" to slots,
                                "allGroups" to true, "rankingBasis" to method.pipeline)
                        }
                        // 이전 방식으로 준비된 회차에서만 기존 후보를 복구한다.
                        if (frozen.usesCase3019875) {
                            val path = pensionCase3019875(savedDraws, seed, excluded) { coroutine.ensureActive() }
                            val slots = path.indices.toList()
                            return@generateFirstPensionSets mapOf("pool" to path, "ranked" to slots, "selected" to slots,
                                "allGroups" to true, "rankingBasis" to PENSION_CASE3019875_PIPELINE)
                        }
                        val analysis = current.copy(generationSnapshot = frozen)
                        val other = first?.let { pensionObservedNumber(analysis, PensionLotteryGenerationType.APPEARED, it, seed - 1, lotteryEvaluationNow()) }
                        val stages = mutableListOf<Map<String, Any?>>()
                        requireNotNull(generateWeightedPensionPool(analysis, savedDraws, type, first, excluded + listOfNotNull(first),
                            listOfNotNull(other), seed, weights, PensionGenerationTrace { coroutine.ensureActive() }) { stages += it }) {
                            "${round}회 ${type.pattern.label} 후보를 확보하지 못했습니다."
                        }
                        stages.single()
                    }, plan = { first, second, firstSeed ->
                        planFirstPensionFour(savedDraws, weights, first, second, firstSeed)
                    }).filter { receipt ->
                        val slot = (receipt.seed % 32L).toInt() - 15
                        receipt.number !in excluded && (!(receipt.snapshot.usesCase3019875 || receipt.snapshot.usesFourDigits) ||
                            slot !in occupied)
                    }.map { receipt ->
                        pensionObservedNumber(current.copy(generationSnapshot = receipt.snapshot), receipt.type,
                            receipt.number, receipt.seed, receipt.issuedAt)
                    }
                }
                savedStateHandle["pension.pendingNumbers"] = ArrayList(pendingGeneratedNumbers.value + generated)
                statusMessage.value = if (generated.isEmpty()) "이번 회차의 4세트가 모두 준비됐습니다. 품절된 번호만 다시 생성해 주세요."
                    else "${generated.size}세트를 준비했습니다."
            } catch (error: Exception) {
                propagateCancellation(error)
                Log.e("PensionGenerator", "Four-set generation failed: throughRound=${savedDraws.firstOrNull()?.roundNo}", error)
                statusMessage.value = error.message ?: "4세트 생성에 실패했습니다."
            } finally {
                isGenerating.value = false
            }
        }
    }

    fun regenerate(winningNumber: String) {
        val number = pendingGeneratedNumbers.value.firstOrNull { it.winningNumber == winningNumber } ?: return
        if (!checkRegenerationRound(number.generationSnapshot?.targetRoundNo)) return
        regenerateNumber(number, number.replacesSavedNumberId)
    }

    fun regenerateSavedNumber(generationId: String, winningNumber: String) {
        if (isGenerating.value || isSaving.value || experimentState.value.busy) return
        val saved = storedGeneratedNumbers.value.firstOrNull {
            it.generationId == generationId && it.winningNumber == winningNumber && !it.isControl && !it.isHidden
        }
        val number = saved?.toGeneratedNumber()
        if (saved == null || number == null) {
            Log.w("PensionGenerator", "Saved regeneration rejected: generationId=$generationId reason=source_unavailable")
            statusMessage.value = "저장 번호의 상태가 변경되었거나 생성 정보를 확인할 수 없습니다. 저장 이력을 확인해 주세요."
            return
        }
        if (!checkRegenerationRound(saved.targetRoundNo)) return
        val pending = pendingGeneratedNumbers.value.firstOrNull { it.replacesSavedNumberId == saved.id }
        regenerateNumber(pending ?: number, saved.id)
    }

    private fun checkRegenerationRound(roundNo: Int?): Boolean {
        if (canRegeneratePensionRound(roundNo, draws.value.firstOrNull()?.roundNo, lotteryEvaluationNow())) return true
        Log.i("PensionGenerator", "Regeneration rejected: targetRound=$roundNo reason=round_closed_or_unknown")
        statusMessage.value = "추첨이 지난 회차이거나 대상 회차를 확인할 수 없어 재생성할 수 없습니다."
        return false
    }

    private fun regenerateNumber(target: PensionLotteryGeneratedNumber, replacingSavedId: Long?) {
        if (isGenerating.value || isSaving.value || experimentState.value.busy) return
        val savedDraws = draws.value
        val drafts = pendingGeneratedNumbers.value
        val stored = storedGeneratedNumbers.value.filterNot { it.isControl }
        val excluded = (stored.map { it.winningNumber } + drafts.map { it.winningNumber } + target.winningNumber).toSet()
        val slot = target.firstFourSlot
        isGenerating.value = true
        regeneratingNumber.value = target.winningNumber
        viewModelScope.launch {
            statusMessage.value = null
            try {
                val generated = withContext(Dispatchers.Default) {
                    val analysis = requireNotNull(currentAnalysis(savedDraws)) { "번호 생성을 위해 당첨번호가 17회 이상 필요합니다." }
                    val method = target.generationSnapshot?.pairMethod
                    val snapshot = if (method != null) {
                        analysis.generationSnapshot.forFourDigits(method, replacement = true)
                    } else analysis.generationSnapshot.forCase3019875(replacement = true)
                    val round = snapshot.targetRoundNo
                    require(target.generationSnapshot?.targetRoundNo == round) { GENERATION_INPUT_CHANGED_MESSAGE }
                    val others = stored.filter { !it.isHidden && it.id != replacingSavedId && it.targetRoundNo == round }
                        .mapNotNull { it.toGeneratedNumber() } + drafts.filter {
                            it.winningNumber != target.winningNumber && it.generationSnapshot?.targetRoundNo == round
                        }
                    val context = kotlinx.coroutines.currentCoroutineContext()
                    val receipt = repository.regeneratePensionNumber(snapshot, target, excluded) { seed, shown, original ->
                        val fixed = mutableMapOf<Int, String>()
                        if (slot != null) {
                            original.forEachIndexed { index, number -> fixed[index + 1] = number }
                            others.forEach { other -> other.firstFourSlot?.let { fixed[it] = other.winningNumber } }
                            fixed.remove(slot)
                        }
                        val suffix = if (snapshot.usesFourDigits) {
                            require(target.generationSnapshot?.inputDataHash == snapshot.inputDataHash) { GENERATION_INPUT_CHANGED_MESSAGE }
                            target.winningNumber.takeLast(4)
                        } else null
                        if (method == PensionPairMethod.CASE_18487575 || method == PensionPairMethod.CASE_6170005370782) {
                            PensionCase18487575(savedDraws).replacement(requireNotNull(slot), target.winningNumber, fixed, excluded + shown)
                        } else {
                            val sampler = Pension3019875Sampler(savedDraws, seed, excluded + shown) { context.ensureActive() }
                            sampler.pick(slot, fixed, others.map { it.winningNumber }, target.winningNumber.last(), suffix)
                        }
                    }
                    pensionObservedNumber(analysis.copy(generationSnapshot = snapshot), receipt.type,
                        receipt.number, receipt.seed, receipt.issuedAt).copy(replacesSavedNumberId = replacingSavedId)
                }
                val results = if (drafts.none { it.winningNumber == target.winningNumber }) drafts + generated
                    else drafts.map { if (it.winningNumber == target.winningNumber) generated else it }
                savedStateHandle["pension.pendingNumbers"] = ArrayList(results)
                statusMessage.value = if (replacingSavedId != null) "새 번호를 만들었습니다. 저장하면 원래 번호가 교체됩니다."
                    else "선택한 세트만 다시 생성했습니다."
            } catch (error: Exception) {
                propagateCancellation(error)
                Log.e("PensionGenerator", "Regeneration failed: slot=$slot throughRound=${savedDraws.firstOrNull()?.roundNo}", error)
                statusMessage.value = error.message ?: "연금번호 재생성에 실패했습니다."
            } finally {
                regeneratingNumber.value = null
                isGenerating.value = false
            }
        }
    }

    fun saveGeneratedNumber(winningNumber: String) {
        if (isSaving.value || isGenerating.value || experimentState.value.busy) return
        val number = pendingGeneratedNumbers.value.firstOrNull { it.winningNumber == winningNumber }
        if (number == null) {
            statusMessage.value = "저장할 연금 생성번호가 없습니다."
            return
        }
        isSaving.value = true
        viewModelScope.launch {
            statusMessage.value = null
            try {
                val batch = prepareRecommendations(listOf(number)).getValue(winningNumber)
                val isEvaluationTarget = repository.savePensionLotteryGeneratedNumbers(batch, number.replacesSavedNumberId)
                savedStateHandle["pension.pendingNumbers"] = ArrayList(pendingGeneratedNumbers.value.filterNot { it == number })
                statusMessage.value = if (isEvaluationTarget) {
                    if (number.replacesSavedNumberId != null) "선택한 번호를 교체했습니다."
                    else "번호 1세트를 저장했습니다. 저장 이력에서 확인할 수 있습니다."
                } else {
                    "번호 1개를 사후 등록했습니다. 사전 추천 성과에서는 제외됩니다."
                }
            } catch (error: Exception) {
                propagateCancellation(error)
                Log.e("PensionGenerator", "Individual save failed: pattern=${number.type.pattern} targetRound=${number.generationSnapshot?.targetRoundNo}", error)
                statusMessage.value = error.message ?: "연금 생성번호 저장에 실패했습니다."
            } finally {
                isSaving.value = false
            }
        }
    }

    internal fun observePurchasedNumbers(round: Int) = repository.observePurchasedPensionNumbers(round)

    internal fun confirmPurchases(numbers: List<PensionLotteryGeneratedNumber>) {
        if (numbers.isEmpty() || isSaving.value || isGenerating.value || experimentState.value.busy) return
        val round = numbers.first().generationSnapshot?.targetRoundNo ?: return
        val drafts = pendingGeneratedNumbers.value.filter { it in numbers }
        isSaving.value = true
        viewModelScope.launch {
            statusMessage.value = null
            try {
                val batches = if (drafts.isEmpty()) emptyMap() else prepareRecommendations(drafts)
                val count = repository.confirmPensionPurchases(numbers, batches)
                savedStateHandle["pension.pendingNumbers"] = ArrayList(pendingGeneratedNumbers.value.filterNot { it in drafts })
                statusMessage.value = if (count == 0) "${round}회 구입 이력에 이미 등록된 번호입니다."
                    else "${round}회 연금복권 ${count}세트를 구입 이력에 저장했습니다."
            } catch (error: Exception) {
                propagateCancellation(error)
                Log.e("PensionGenerator", "Purchase confirmation failed: round=$round", error)
                statusMessage.value = error.message ?: "연금복권 구입 이력 저장에 실패했습니다."
            } finally {
                isSaving.value = false
            }
        }
    }

    private suspend fun prepareRecommendations(
        numbers: List<PensionLotteryGeneratedNumber>,
    ): Map<String, List<PensionLotteryGeneratedNumberEntity>> = withContext(Dispatchers.Default) {
        val savedDraws = draws.value
        val current = requireNotNull(currentAnalysis(savedDraws)) { "번호 생성을 위해 당첨번호가 17회 이상 필요합니다." }
        val savedAt = lotteryEvaluationNow()
        val analyses = mutableMapOf(current.generationSnapshot to current)
        val excluded = numbers.mapTo(mutableSetOf()) { it.winningNumber }
        numbers.associate { number ->
            val snapshot = requireNotNull(number.generationSnapshot) { GENERATION_INPUT_CHANGED_MESSAGE }
            require(snapshot.isUsableWith(current.generationSnapshot)) { GENERATION_INPUT_CHANGED_MESSAGE }
            val analysis = analyses.getOrPut(snapshot) {
                requireNotNull(restoreGenerationSettings(snapshot, savedDraws)) { GENERATION_INPUT_CHANGED_MESSAGE }
            }
            require(analysis.generationSnapshot == snapshot) { GENERATION_INPUT_CHANGED_MESSAGE }
            require(matchesNumberConditions(number, analysis)) { GENERATION_CONDITION_CHANGED_MESSAGE }
            val generationId = "single:${UUID.randomUUID()}"
            val configHash = snapshot.configJson.sha256()
            val recommendation = number.toEntity(
                generationId = generationId, savedAt = savedAt, generationConfigHash = configHash, isEvaluationTarget = true,
            )
            val controls = buildPensionControlEntities(
                generationId = generationId, savedAt = savedAt, targetRoundNo = snapshot.targetRoundNo,
                analysisThroughRound = snapshot.analysisThroughRound, generationConfigHash = configHash,
                inputDataHash = snapshot.inputDataHash, analysis = analysis, excludedNumbers = excluded, count = 1,
            )
            number.winningNumber to (listOf(recommendation) + controls)
        }
    }

    fun deleteGeneration(generationId: String) {
        if (isGenerating.value || isSaving.value || experimentState.value.busy) return
        isSaving.value = true
        viewModelScope.launch {
            try {
                buildBackupNumbers(storedGeneratedNumbers.value)
                    .filter { backup -> backup.parentGenerationId == generationId }
                    .forEach { backup -> repository.deletePensionLotteryGeneration(backup.generationId) }
                repository.deletePensionLotteryGeneration(generationId)
                statusMessage.value = "저장 번호를 목록에서 숨겼습니다."
            } catch (error: Exception) {
                propagateCancellation(error)
                statusMessage.value = error.message ?: "연금번호 생성 히스토리 삭제에 실패했습니다."
            } finally {
                isSaving.value = false
            }
        }
    }

    fun generateBackup(type: PensionLotteryGenerationType) {
        if (isGenerating.value || isSaving.value || experimentState.value.busy) return
        if (pendingGeneratedNumbers.value.isNotEmpty()) return
        val currentHistory = buildGenerationHistory(storedGeneratedNumbers.value).firstOrNull() ?: return
        if (!checkRegenerationRound(currentHistory.targetRoundNo)) return
        if (currentHistory.generationId.startsWith("single:")) {
            statusMessage.value = "개별 저장 번호의 추가 추천은 유형별 생성 버튼을 이용해 주세요."
            return
        }
        if (buildBackupNumbers(storedGeneratedNumbers.value).any { backup ->
                backup.parentGenerationId == currentHistory.generationId && backup.number.type == type
            }
        ) {
            statusMessage.value = "이 번호의 예비 번호가 이미 저장되어 있습니다."
            return
        }
        val comparisonTicket = currentHistory.numbers
            .firstOrNull { number -> number.type.isPairWith(type) }
        val excludedWinningNumbers = storedGeneratedNumbers.value
            .filterNot(PensionLotteryGeneratedNumberEntity::isControl)
            .map(PensionLotteryGeneratedNumberEntity::winningNumber)
            .toSet()
        isGenerating.value = true
        viewModelScope.launch(Dispatchers.Default) {
            generatingBackupType.value = type
            statusMessage.value = null
            runCatching {
                requireNotNull(operatingSetting.value) { "승인 설정을 확인하지 못했습니다. 기록·설정을 새로고침해 주세요." }
                val analysis = requireNotNull(restoreGenerationAnalysis(currentHistory.numbers, draws.value)) {
                    "${currentHistory.generationId} 생성 당시 입력·설정을 복원할 수 없어 예비 번호를 생성하지 않았습니다. 저장된 번호는 유지됩니다."
                }
                val backup = requireNotNull(
                    generateCandidate(
                        analysis = analysis,
                        type = type,
                        comparisonNumber = comparisonTicket?.winningNumber,
                        comparisonGroupNo = comparisonTicket?.groupNo,
                        excludedWinningNumbers = excludedWinningNumbers,
                        otherNumbers = currentHistory.numbers.filterNot { it.type == type },
                    ),
                ) { "현재 조건을 만족하는 예비 번호를 찾지 못했습니다." }
                // 삭제된 예비 번호도 보존되므로 재생성 시 배치 ID를 재사용하지 않는다.
                val generationId = "$BACKUP_GENERATION_PREFIX${currentHistory.generationId}:${type}_${UUID.randomUUID()}"
                repository.savePensionLotteryGeneratedNumbers(
                    listOf(backup.toEntity(generationId, lotteryEvaluationNow())),
                )
            }.onSuccess {
                statusMessage.value = "예비 번호를 고정 번호와 같은 회차·조건으로 저장했습니다."
            }.onFailure { error ->
                propagateCancellation(error)
                Log.e("PensionGenerator", "Backup generation failed: parent=${currentHistory.generationId} type=$type", error)
                statusMessage.value = error.message ?: "예비 번호 생성에 실패했습니다."
            }
            generatingBackupType.value = null
            isGenerating.value = false
        }
    }

    fun deleteBackup(generationId: String) {
        if (isGenerating.value || isSaving.value || experimentState.value.busy) return
        isSaving.value = true
        viewModelScope.launch {
            try {
                repository.deletePensionLotteryGeneration(generationId)
                statusMessage.value = "예비 번호를 삭제했습니다."
            } catch (error: Exception) {
                propagateCancellation(error)
                Log.e("PensionGenerator", "Backup deletion failed: generation=$generationId", error)
                statusMessage.value = error.message ?: "예비 번호 삭제에 실패했습니다."
            } finally {
                isSaving.value = false
            }
        }
    }
    private fun propagateCancellation(error: Throwable) {
        if (error is CancellationException) {
            isGenerating.value = false; isSaving.value = false
            regeneratingNumber.value = null; generatingBackupType.value = null
            throw error
        }
    }
}

internal data class PensionExperimentUiState(
    val operating: PensionOperatingSetting? = null,
    val experiments: List<PensionExperimentSummary> = emptyList(),
    val busy: Boolean = false,
    val issue: String? = null,
)

enum class PensionLotteryGenerationType(
    val label: String,
    val description: String,
    val pattern: PensionLotteryNumberPattern,
    val pairIndex: Int,
) {
    APPEARED(
        label = "출현형 추천 1",
        description = "최근 16주에 출현한 자리별 숫자만 사용합니다.",
        pattern = PensionLotteryNumberPattern.APPEARED,
        pairIndex = 1,
    ),
    APPEARED_SECOND(
        label = "출현형 추천 2",
        description = "최근 16주에 출현한 자리별 숫자만 사용합니다.",
        pattern = PensionLotteryNumberPattern.APPEARED,
        pairIndex = 2,
    ),
    COLD_MIX(
        label = "미출현 혼합형 추천 1",
        description = "16주 통계의 최빈 0점 개수를 적용하고, 0점이 없으면 최저점 숫자를 1~2자리에 적용합니다.",
        pattern = PensionLotteryNumberPattern.COLD_MIX,
        pairIndex = 1,
    ),
    COLD_MIX_SECOND(
        label = "미출현 혼합형 추천 2",
        description = "16주 통계의 최빈 0점 개수를 적용하고, 0점이 없으면 최저점 숫자를 1~2자리에 적용합니다.",
        pattern = PensionLotteryNumberPattern.COLD_MIX,
        pairIndex = 2,
    ),
    ;

    fun isPairWith(other: PensionLotteryGenerationType): Boolean =
        pairIndex == other.pairIndex && pattern != other.pattern
}

enum class PensionLotteryNumberPattern(val label: String) {
    APPEARED("출현형"),
    COLD_MIX("미출현 혼합형"),
}

data class PensionLotteryGeneratedNumber(
    val type: PensionLotteryGenerationType,
    val groupNo: Int,
    val winningNumber: String,
    val digitScores: List<Int>,
    val totalScore: Int,
    val scoreBand: String,
    val duplicateLabel: String,
    val coldPositions: Set<Int>,
    val coldPriorityScores: Map<Int, Int>,
    val generationSeed: Long,
    val generatedAt: LocalDateTime,
    val generationSnapshot: PensionLotteryGenerationSnapshot? = null,
    val replacesSavedNumberId: Long? = null,
) : java.io.Serializable

data class PensionLotteryGenerationSnapshot(
    val analysisThroughRound: Int,
    val inputDataHash: String,
    val configJson: String,
) : java.io.Serializable {
    val targetRoundNo: Int get() = analysisThroughRound + 1
    val usesAllGroups: Boolean get() = configJson.contains("\"implementationId\":\"pension-individual-all-groups-v2\"") || configJson.contains("\"implementationId\":\"pension-individual-soft-last-digit-v3\"")
    val isIndividual: Boolean get() = usesAllGroups || configJson.contains("\"implementationId\":\"pension-individual-v1\"")
}

internal val PensionLotteryGenerationSnapshot.usesCase36: Boolean
    get() = configJson.contains("\"candidatePipelineId\":\"$PENSION_CASE36_PIPELINE\"")

internal val PensionLotteryGenerationSnapshot.usesCase557: Boolean
    get() = configJson.contains("\"candidatePipelineId\":\"$PENSION_CASE557_PIPELINE\"")

internal val PensionLotteryGenerationSnapshot.usesCase55837: Boolean
    get() = configJson.contains("\"candidatePipelineId\":\"$PENSION_CASE55837_PIPELINE\"")

internal val PensionLotteryGenerationSnapshot.usesCase3019875: Boolean
    get() = configJson.contains("\"candidatePipelineId\":\"$PENSION_CASE3019875_PIPELINE\"")

internal val PensionLotteryGenerationSnapshot.pairMethod: PensionPairMethod?
    get() = PensionPairMethod.entries.firstOrNull { configJson.contains("\"candidatePipelineId\":\"${it.pipeline}\"") }

internal val PensionLotteryGenerationSnapshot.usesFourDigits: Boolean
    get() = pairMethod != null

internal val PensionLotteryGenerationSnapshot.isFourDigitsReplacement: Boolean
    get() = usesFourDigits && configJson.contains("\"replacementPolicy\":\"keep-last-four-v1\"")

// 최초 발급과 교체 모두 32의 배수에 16~19를 더한다. 순서 정보가 없는 과거 개별 번호는 추정하지 않는다.
internal val PensionLotteryGeneratedNumber.firstFourSlot: Int?
    get() = if (generationSnapshot?.let { it.usesCase3019875 || it.usesFourDigits } == true)
        ((generationSeed % 32L).toInt() - 15).takeIf { it in 1..4 } else null

internal val PensionLotteryGenerationSnapshot.isCase3019875Replacement: Boolean
    get() = usesCase3019875 && configJson.contains("\"replacementPolicy\":\"fixed-neighbors-v1\"")

internal val PensionLotteryGenerationSnapshot.usesFirstFourSelection: Boolean
    get() = PensionPairMethod.entries.any { configJson.contains("\"firstFourSelectionPolicy\":\"${it.pipeline}\"") } ||
        configJson.contains("\"firstFourSelectionPolicy\":\"$PENSION_CASE3019875_PIPELINE\"") ||
        configJson.contains("\"firstFourSelectionPolicy\":\"$PENSION_FIRST_FOUR_SELECTION\"")

data class PensionLotteryGeneratorUiState(
    val latestRoundNo: Int? = null,
    val totalDrawCount: Int = 0,
    val targetScoreBand: String? = null,
    val targetScoreBandDrawCount: Int = 0,
    val targetDuplicateLabel: String? = null,
    val targetDuplicateDrawCount: Int = 0,
    val targetZeroScoreCount: Int? = null,
    val targetZeroScoreDrawCount: Int = 0,
    val appearedLastDigitCandidates: List<Int> = emptyList(),
    val coldMixLastDigitCandidates: List<Int> = emptyList(),
    val generatedNumbers: List<PensionLotteryGeneratedNumber> = emptyList(),
    val generationHistory: List<PensionLotteryGenerationHistory> = emptyList(),
    val roundHistory: List<PensionLotteryRoundHistory> = emptyList(),
    val currentRoundHistory: PensionLotteryRoundHistory? = null,
    val backupNumbers: List<PensionLotteryBackupNumber> = emptyList(),
    val statusMessage: String? = null,
    val isGenerating: Boolean = false,
    val isSaving: Boolean = false,
    val regeneratingNumber: String? = null,
    val regeneratableRounds: Set<Int> = emptySet(),
    val outdatedNumbers: Set<String> = emptySet(),
    val generatingBackupType: PensionLotteryGenerationType? = null,
    val hasUnsavedGeneration: Boolean = false,
    val hasGenerationConditionChanged: Boolean = false,
    val hasLatestConditionsChanged: Boolean = false,
    val savedGenerationConditions: PensionLotterySavedGenerationConditions? = null,
    val backupUnavailableReason: String? = null,
    val canGenerate: Boolean = false,
)

data class PensionLotterySavedGenerationConditions(
    val analysisThroughRound: Int,
    val scoreBand: String,
    val duplicateLabel: String,
    val zeroScoreCount: Int,
    val appearedLastDigits: List<Int>,
    val coldMixLastDigits: List<Int>,
)

private data class PensionLotteryStoredGenerationState(
    val history: List<PensionLotteryGenerationHistory>,
    val backups: List<PensionLotteryBackupNumber>,
    val analysis: PensionLotteryGeneratorAnalysis?,
    val rounds: List<PensionLotteryRoundHistory>,
)

private data class PensionLotteryGeneratorOperationState(
    val statusMessage: String?,
    val isGenerating: Boolean,
    val isSaving: Boolean,
    val regeneratingNumber: String?,
    val generatingBackupType: PensionLotteryGenerationType?,
    val now: LocalDateTime = lotteryEvaluationNow(),
)

private fun canRegeneratePensionRound(roundNo: Int?, latestResultRound: Int?, now: LocalDateTime): Boolean =
    roundNo != null && roundNo > 0 && (latestResultRound == null || roundNo > latestResultRound) &&
        now.isBefore(lotteryEvaluationDeadline(LotteryProduct.PENSION_720, roundNo))

data class PensionLotteryGenerationHistory(
    val generationId: String,
    val generatedAt: LocalDateTime,
    val numbers: List<PensionLotteryGeneratedNumber>,
    val targetRoundNo: Int? = null,
)

data class PensionLotteryRoundHistory(
    val targetRoundNo: Int?,
    val generations: List<PensionLotteryGenerationHistory>,
)

data class PensionLotteryBackupNumber(
    val generationId: String,
    val parentGenerationId: String,
    val generatedAt: LocalDateTime,
    val number: PensionLotteryGeneratedNumber,
)

private fun PensionLotteryGeneratedNumber.toEntity(
    generationId: String,
    savedAt: LocalDateTime,
    targetRoundNo: Int? = generationSnapshot?.targetRoundNo,
    analysisThroughRound: Int? = generationSnapshot?.analysisThroughRound,
    generationConfigHash: String? = generationSnapshot?.configJson?.sha256(),
    inputDataHash: String? = generationSnapshot?.inputDataHash,
    isEvaluationTarget: Boolean = false,
): PensionLotteryGeneratedNumberEntity = PensionLotteryGeneratedNumberEntity(
    generationId = generationId,
    generationType = type.name,
    groupNo = groupNo,
    winningNumber = winningNumber,
    digitScores = digitScores.joinToString(","),
    totalScore = totalScore,
    scoreBand = scoreBand,
    duplicateLabel = duplicateLabel,
    coldPositions = coldPositions.sorted().joinToString(","),
    coldPriorityScores = coldPriorityScores.entries
        .sortedBy { entry -> entry.key }
        .joinToString(",") { entry -> "${entry.key}:${entry.value}" },
    generatedAt = generatedAt,
    savedAt = savedAt,
    targetRoundNo = targetRoundNo,
    analysisThroughRound = analysisThroughRound,
    generationVersion = PENSION_GENERATION_VERSION,
    generationConfigHash = generationConfigHash,
    generationConfigJson = generationSnapshot?.configJson,
    inputDataHash = inputDataHash,
    generationSeed = generationSeed,
    isEvaluationTarget = isEvaluationTarget,
)

private fun buildGenerationHistory(
    entities: List<PensionLotteryGeneratedNumberEntity>,
): List<PensionLotteryGenerationHistory> = entities
    .filterNot { entity -> entity.isHidden || entity.generationId.startsWith(BACKUP_GENERATION_PREFIX) }
    .groupBy(PensionLotteryGeneratedNumberEntity::generationId)
    .mapNotNull { (generationId, batchEntities) ->
        val numbers = batchEntities.mapNotNull(PensionLotteryGeneratedNumberEntity::toGeneratedNumber)
            .sortedBy { number -> number.type.ordinal }
        if (numbers.isEmpty()) {
            null
        } else {
            PensionLotteryGenerationHistory(
                generationId = generationId,
                generatedAt = batchEntities.first().generatedAt,
                numbers = numbers,
                targetRoundNo = batchEntities.filterNot { it.isControl }.map { it.targetRoundNo }.distinct().singleOrNull(),
            )
        }
    }
    .sortedByDescending(PensionLotteryGenerationHistory::generatedAt)

private fun restoreGenerationAnalysis(
    numbers: List<PensionLotteryGeneratedNumber>,
    draws: List<PensionLotteryDrawEntity>,
): PensionLotteryGeneratorAnalysis? {
    val snapshot = numbers.firstOrNull()?.generationSnapshot ?: return null
    if (numbers.any { it.generationSnapshot != snapshot }) return null
    return restoreGenerationSettings(snapshot, draws)?.takeIf { if (snapshot.isIndividual)
        numbers.size == 1 && matchesNumberConditions(numbers.single(), it) else matchesCurrentGenerationConditions(numbers, it) }
}

private fun PensionLotteryGenerationSnapshot.isUsableWith(current: PensionLotteryGenerationSnapshot): Boolean {
    if (this == current) return true
    if (inputDataHash != current.inputDataHash || analysisThroughRound != current.analysisThroughRound) return false
    val original = org.json.JSONObject(configJson)
    if (original.optString("roundPool") == LotteryCandidateArchive.PENSION_ROUND_POOL) return true
    if ((current.usesCase36 || current.usesCase557 || current.usesCase55837) &&
        original.optString("candidatePipelineId") == PENSION_PRIZE_PIPELINE && !original.has("roundPool")) {
        // 고정 후보 도입 전의 미저장 번호도 입력·승인·패턴 설정이 그대로면 저장할 수 있다.
        val id = when {
            current.usesCase55837 -> PENSION_CASE55837_PIPELINE
            current.usesCase557 -> PENSION_CASE557_PIPELINE
            else -> PENSION_CASE36_PIPELINE
        }
        original.put("candidatePipelineId", id)
            .put("roundPool", LotteryCandidateArchive.PENSION_ROUND_POOL)
        when (id) {
            PENSION_CASE55837_PIPELINE -> original.applyCase55837Policies()
            PENSION_CASE557_PIPELINE -> original.applyCase557Policies()
            else -> original.applyCase36Policies()
        }
        return LottoDesignRecordJson.decode(original.toString().toByteArray(), requireCanonical = false) ==
            LottoDesignRecordJson.decode(current.configJson.toByteArray(), requireCanonical = false)
    }
    return org.json.JSONObject(current.configJson).apply {
        remove("roundPool")
        remove("shortlistPolicy")
    }.toString() == configJson
}

private fun restoreGenerationSettings(snapshot: PensionLotteryGenerationSnapshot, draws: List<PensionLotteryDrawEntity>): PensionLotteryGeneratorAnalysis? {
    if (snapshot.usesFourDigits || snapshot.usesCase3019875) {
        val original = draws.filter { it.roundNo <= snapshot.analysisThroughRound }
        val analysis = buildGeneratorAnalysis(original, 3, softLastDigit = true) ?: return null
        val method = snapshot.pairMethod
        val expected = if (method != null) analysis.generationSnapshot.forFourDigits(method, snapshot.isFourDigitsReplacement)
            else analysis.generationSnapshot.forCase3019875(snapshot.isCase3019875Replacement)
        if (expected != snapshot) return null
        return analysis.copy(generationSnapshot = snapshot)
    }
    val config = try {
        org.json.JSONObject(snapshot.configJson)
    } catch (_: org.json.JSONException) {
        return null
    }
    val count = config.optInt("appearedLastDigitCandidateCount", -1)
    if (count !in 3..4) return null
    val approvalHash = if (config.has("operatingApprovalHash")) config.optString("operatingApprovalHash") else null
    val individual = snapshot.isIndividual
    val soft = config.optString("lastDigitPolicy") == "all_digits_positive_weight_v1"
    if (soft) {
        val original = draws.filter { it.roundNo <= snapshot.analysisThroughRound }
        if (original.firstOrNull()?.roundNo != snapshot.analysisThroughRound || pensionInputDataHash(original) != snapshot.inputDataHash) return null
        val strength = config.optDouble("lastDigitStrength", 1.0)
        if (strength !in listOf(1.0, 0.5)) return null
        val adaptiveHash = if (config.has("adaptiveRecordHash")) config.optString("adaptiveRecordHash") else null
        if (adaptiveHash != null && !adaptiveHash.matches(Regex("[0-9a-f]{64}"))) return null
        val base = buildGeneratorAnalysis(original, count, approvalHash, softLastDigit = true, lastDigitStrength = strength)
            ?: return null
        val configured = if (individual) base.forIndividualGeneration() else base
        val pipeline = config.optString("candidatePipelineId")
        if (config.optBoolean("candidatePipeline", false) && pipeline !in listOf(
                "pension-250-50-1-weighted-v3", PENSION_PREVIOUS_PIPELINE, PENSION_PRIZE_PIPELINE,
                PENSION_CASE36_PIPELINE, PENSION_CASE557_PIPELINE, PENSION_CASE55837_PIPELINE)) return null
        val restored = (if (config.optBoolean("candidatePipeline", false)) configured.withCandidatePipeline(pipeline,
            roundPool = config.optString("roundPool") == LotteryCandidateArchive.PENSION_ROUND_POOL,
            spreadShortlist = config.optString("shortlistPolicy") == PENSION_SHORTLIST_SPREAD_POLICY) else configured)
            .withAdaptiveHash(adaptiveHash, config.optString("adaptivePolicy", com.habittracker.data.lotto.LotteryAdaptiveSettings.POLICY))
            .let { restored -> if (config.has("patternModel")) restored.withPatternModel(
                com.habittracker.data.lotto.LotteryPatternModel.from(com.habittracker.data.lotto.LottoDesignRecordJson.decode(
                    config.getJSONObject("patternModel").toString().toByteArray(), requireCanonical = false))) else restored }
        val withSelection = if (snapshot.usesFirstFourSelection) restored.withFirstFourSelection() else restored
        return withSelection.takeIf { it.generationSnapshot == snapshot }
    }
    val preferDistinctLastDigits = when (snapshot.configJson) {
        pensionIndividualConfiguration(pensionExperimentConfiguration(count, approvalHash)) -> true
        pensionLegacyIndividualConfiguration(pensionExperimentConfiguration(count, approvalHash)) -> true
        pensionExperimentConfiguration(count, approvalHash) -> true
        pensionExperimentConfiguration(count, approvalHash, preferDistinctLastDigits = false) -> false
        else -> return null
    }
    val originalDraws = draws.filter { it.roundNo <= snapshot.analysisThroughRound }
    if (originalDraws.firstOrNull()?.roundNo != snapshot.analysisThroughRound || pensionInputDataHash(originalDraws) != snapshot.inputDataHash) return null
    val base = buildGeneratorAnalysis(originalDraws, count, approvalHash, preferDistinctLastDigits) ?: return null
    val analysis = if (individual) base.copy(generationSnapshot = base.generationSnapshot.copy(
        configJson = if (snapshot.usesAllGroups) pensionIndividualConfiguration(base.generationSnapshot.configJson)
            else pensionLegacyIndividualConfiguration(base.generationSnapshot.configJson),
    )) else base
    return analysis.takeIf { it.generationSnapshot == snapshot }
}

private fun buildBackupNumbers(
    entities: List<PensionLotteryGeneratedNumberEntity>,
): List<PensionLotteryBackupNumber> = entities.mapNotNull { entity ->
    if (entity.isHidden || !entity.generationId.startsWith(BACKUP_GENERATION_PREFIX)) return@mapNotNull null
    val parentAndType = entity.generationId.removePrefix(BACKUP_GENERATION_PREFIX)
    val parentGenerationId = parentAndType.substringBeforeLast(':', missingDelimiterValue = "")
    if (parentGenerationId.isBlank()) return@mapNotNull null
    val number = entity.toGeneratedNumber() ?: return@mapNotNull null
    PensionLotteryBackupNumber(
        generationId = entity.generationId,
        parentGenerationId = parentGenerationId,
        generatedAt = entity.generatedAt,
        number = number,
    )
}.sortedBy { backup -> backup.number.type.ordinal }

private fun PensionLotteryGeneratedNumberEntity.toGeneratedNumber(): PensionLotteryGeneratedNumber? {
    val type = runCatching { PensionLotteryGenerationType.valueOf(generationType) }.getOrNull() ?: return null
    val parsedDigitScores = digitScores.split(',').mapNotNull(String::toIntOrNull)
    if (parsedDigitScores.size != 6) return null
    val parsedColdPositions = coldPositions
        .split(',')
        .mapNotNull(String::toIntOrNull)
        .filter { position -> position in 0..5 }
        .toSet()
    val parsedColdPriorityScores = coldPriorityScores
        .split(',')
        .mapNotNull { value ->
            val parts = value.split(':', limit = 2)
            val position = parts.getOrNull(0)?.toIntOrNull()
            val score = parts.getOrNull(1)?.toIntOrNull()
            if (position != null && position in 0..5 && score != null) position to score else null
        }
        .toMap()
    return PensionLotteryGeneratedNumber(
        type = type,
        groupNo = groupNo,
        winningNumber = winningNumber,
        digitScores = parsedDigitScores,
        totalScore = totalScore,
        scoreBand = scoreBand,
        duplicateLabel = duplicateLabel,
        coldPositions = parsedColdPositions,
        coldPriorityScores = parsedColdPriorityScores,
        generationSeed = generationSeed ?: 0L,
        generatedAt = generatedAt,
        generationSnapshot = if (analysisThroughRound != null && inputDataHash != null && generationConfigJson != null) {
            PensionLotteryGenerationSnapshot(analysisThroughRound, inputDataHash, generationConfigJson)
        } else null,
    )
}

private data class PensionLotteryGeneratorAnalysis(
    val generationSnapshot: PensionLotteryGenerationSnapshot,
    val preferDistinctLastDigits: Boolean,
    val softLastDigit: Boolean,
    val lastDigitStrength: Double,
    val appearedLastDigitWeights: IntArray,
    val coldLastDigitWeights: IntArray,
    val latestDraws: List<PensionLotteryDrawEntity>,
    val pastWinningNumbers: Set<String>,
    val targetScoreBand: String,
    val targetScoreBandDrawCount: Int,
    val targetDuplicateLabel: String,
    val targetDuplicateDrawCount: Int,
    val targetZeroScoreCount: Int,
    val targetZeroScoreDrawCount: Int,
    val allTimeCounts: List<IntArray>,
    val trendWeightedScores: List<IntArray>,
    val groupSelectionWeights: Map<Int, Int>,
    val appearedDigits: List<List<Int>>,
    val topAppearedLastDigits: List<Int>,
    val zeroScoreDigits: List<List<Int>>,
    val lowestPositiveScoreDigits: List<List<Int>>,
)

private data class CandidateSelection(
    val winningNumber: String,
    val coldPositions: Set<Int>,
    val coldPriorityScores: Map<Int, Int>,
)

private fun matchesCurrentGenerationConditions(
    numbers: List<PensionLotteryGeneratedNumber>,
    analysis: PensionLotteryGeneratorAnalysis,
): Boolean {
    if (numbers.isEmpty()) return false

    val numberByType = numbers.associateBy(PensionLotteryGeneratedNumber::type)
    if (
        numbers.size != PensionLotteryGenerationType.entries.size ||
        numberByType.keys != PensionLotteryGenerationType.entries.toSet()
    ) {
        return false
    }
    for (pairIndex in 1..2) {
        val appearedNumber = numbers.firstOrNull { number ->
            number.type.pairIndex == pairIndex && number.type.pattern == PensionLotteryNumberPattern.APPEARED
        }
        val coldMixNumber = numbers.firstOrNull { number ->
            number.type.pairIndex == pairIndex && number.type.pattern == PensionLotteryNumberPattern.COLD_MIX
        }
        if (
            appearedNumber == null ||
            coldMixNumber == null ||
            differingPositionCount(appearedNumber.winningNumber, coldMixNumber.winningNumber) < 3 ||
            appearedNumber.winningNumber.last() == coldMixNumber.winningNumber.last() ||
            appearedNumber.groupNo == coldMixNumber.groupNo
        ) {
            return false
        }
    }

    return numbers.all { matchesNumberConditions(it, analysis) }
}

private fun matchesNumberConditions(number: PensionLotteryGeneratedNumber, analysis: PensionLotteryGeneratorAnalysis): Boolean {
    if (number.winningNumber.length != 6 || number.winningNumber.any { it !in '0'..'9' } || number.groupNo !in 1..5) return false
    if (number.winningNumber in analysis.pastWinningNumbers) return false
    val duplicateLabel = pensionDuplicateLabel(number.winningNumber)
    val observesNumberStats = analysis.generationSnapshot.let { it.usesCase557 || it.usesCase55837 || it.usesCase3019875 || it.usesFourDigits }
    if (number.duplicateLabel != duplicateLabel) return false
    if (!observesNumberStats && duplicateLabel != analysis.targetDuplicateLabel && !analysis.patternModel().admits(number.winningNumber)) return false

    val currentDigitScores = calculatePensionNumberScores(analysis.latestDraws, number.winningNumber)
    val actualBand = pensionScoreBandLabel(currentDigitScores.sum())
    if (observesNumberStats) return number.groupNo == 1 && number.digitScores == currentDigitScores &&
        number.totalScore == currentDigitScores.sum() && number.scoreBand == actualBand &&
        number.coldPositions.isEmpty() && number.coldPriorityScores.isEmpty()
    if (analysis.generationSnapshot.usesCase36) {
        if (number.groupNo != 1 || number.digitScores != currentDigitScores ||
            number.totalScore != currentDigitScores.sum() || number.scoreBand != actualBand) return false
        if (number.coldPositions.isEmpty()) return number.coldPriorityScores.isEmpty()
        if (number.coldPositions != number.coldPriorityScores.keys) return false
    } else if (actualBand != analysis.targetScoreBand || number.scoreBand != analysis.targetScoreBand) return false

    val digits = number.winningNumber.map { digit -> digit.digitToInt() }
    return when (number.type.pattern) {
        PensionLotteryNumberPattern.APPEARED -> {
            number.coldPositions.isEmpty() &&
                digits.indices.all { position -> (analysis.softLastDigit && position == LAST_DIGIT_POSITION) || digits[position] in analysis.appearedDigits[position] } &&
                digits.last() in analysis.topAppearedLastDigits
        }

        PensionLotteryNumberPattern.COLD_MIX -> {
            val usesZeroScoreTarget = analysis.targetZeroScoreCount > 0
            val hasExpectedColdPositionCount = if (usesZeroScoreTarget) {
                number.coldPositions.size == analysis.targetZeroScoreCount
            } else {
                number.coldPositions.size in 1..2
            }
            val hasPriorityLastDigit = when {
                analysis.softLastDigit -> true
                usesZeroScoreTarget && analysis.zeroScoreDigits[LAST_DIGIT_POSITION].isNotEmpty() ->
                    LAST_DIGIT_POSITION in number.coldPositions
                !usesZeroScoreTarget -> LAST_DIGIT_POSITION in number.coldPositions
                else -> true
            }
            hasExpectedColdPositionCount && hasPriorityLastDigit && digits.indices.all { position ->
                val allowedDigits = when {
                    position !in number.coldPositions -> analysis.appearedDigits[position]
                    usesZeroScoreTarget -> analysis.zeroScoreDigits[position]
                    else -> analysis.lowestPositiveScoreDigits[position]
                }
                if (analysis.softLastDigit && position == LAST_DIGIT_POSITION) {
                    (position in number.coldPositions) == (digits[position] in if (usesZeroScoreTarget) analysis.zeroScoreDigits[position] else analysis.lowestPositiveScoreDigits[position])
                } else digits[position] in allowedDigits
            }
        }
    }
}

private fun buildGeneratorAnalysis(
    draws: List<PensionLotteryDrawEntity>,
    appearedLastDigitCandidateCount: Int = 3,
    approvalHash: String? = null,
    preferDistinctLastDigits: Boolean = true,
    softLastDigit: Boolean = false,
    lastDigitStrength: Double = 1.0,
): PensionLotteryGeneratorAnalysis? {
    require(lastDigitStrength in listOf(1.0, 0.5))
    require(appearedLastDigitCandidateCount in 3..4)
    if (draws.size <= GENERATOR_ANALYSIS_WEEKS) return null

    val historicalDigitScores = draws.mapIndexedNotNull { index, draw ->
        val previousDraws = draws.subList(index + 1, minOf(draws.size, index + 1 + GENERATOR_ANALYSIS_WEEKS))
        if (previousDraws.size < GENERATOR_ANALYSIS_WEEKS) {
            null
        } else {
            calculatePensionNumberScores(previousDraws, draw.winningNumber)
        }
    }
    if (historicalDigitScores.isEmpty()) return null

    val scoreBandCounts = PENSION_SCORE_BAND_LABELS.associateWith { label ->
        historicalDigitScores.count { scores -> pensionScoreBandLabel(scores.sum()) == label }
    }
    val targetScoreBand = PENSION_SCORE_BAND_LABELS.maxBy { label -> scoreBandCounts.getValue(label) }
    val zeroScoreCounts = (0..6).associateWith { zeroScoreCount ->
        historicalDigitScores.count { scores -> scores.count { score -> score == 0 } == zeroScoreCount }
    }
    val targetZeroScoreCount = (0..6).maxBy { zeroScoreCount -> zeroScoreCounts.getValue(zeroScoreCount) }
    val latestDraws = draws.take(GENERATOR_ANALYSIS_WEEKS)
    val longTermDraws = draws.take(LONG_TERM_TREND_WEEKS)
    val recentDuplicateCounts = PENSION_DUPLICATE_LABELS.associateWith { label ->
        latestDraws.count { draw -> pensionDuplicateLabel(draw.winningNumber) == label }
    }
    val longTermDuplicateCounts = PENSION_DUPLICATE_LABELS.associateWith { label ->
        longTermDraws.count { draw -> pensionDuplicateLabel(draw.winningNumber) == label }
    }
    val targetDuplicateLabel = PENSION_DUPLICATE_LABELS.maxBy { label ->
        blendedFrequencyScore(
            recentCount = recentDuplicateCounts.getValue(label),
            recentTotal = latestDraws.size,
            longTermCount = longTermDuplicateCounts.getValue(label),
            longTermTotal = longTermDraws.size,
        )
    }
    val recentWeightedScores = buildPositionWeightedScores(latestDraws)
    val longTermWeightedScores = buildPositionWeightedScores(longTermDraws)
    val trendWeightedScores = blendPositionScores(
        recentScores = recentWeightedScores,
        longTermScores = longTermWeightedScores,
    )
    val allTimeCounts = buildPositionDigitCounts(draws)
    val appearedDigits = recentWeightedScores.map { scores ->
        scores.indices.filter { digit -> scores[digit] > 0 }
    }
    val zeroScoreDigits = recentWeightedScores.map { scores ->
        scores.indices.filter { digit -> scores[digit] == 0 }
    }
    val lowestPositiveScoreDigits = recentWeightedScores.map { scores ->
        val lowestPositiveScore = scores.filter { score -> score > 0 }.minOrNull() ?: 0
        scores.indices.filter { digit -> scores[digit] == lowestPositiveScore }
    }

    return PensionLotteryGeneratorAnalysis(
        generationSnapshot = PensionLotteryGenerationSnapshot(
            analysisThroughRound = draws.first().roundNo,
            inputDataHash = pensionInputDataHash(draws),
            configJson = if (softLastDigit) pensionSoftLastDigitConfiguration(approvalHash, lastDigitStrength) else pensionExperimentConfiguration(appearedLastDigitCandidateCount, approvalHash, preferDistinctLastDigits),
        ),
        preferDistinctLastDigits = preferDistinctLastDigits,
        softLastDigit = softLastDigit,
        lastDigitStrength = lastDigitStrength,
        appearedLastDigitWeights = IntArray(10) { lastDigitWeight(trendWeightedScores.last(), it, lastDigitStrength) },
        coldLastDigitWeights = IntArray(10) { lastDigitWeight(allTimeCounts.last(), it, lastDigitStrength) },
        latestDraws = latestDraws,
        pastWinningNumbers = draws.map(PensionLotteryDrawEntity::winningNumber).toSet(),
        targetScoreBand = targetScoreBand,
        targetScoreBandDrawCount = scoreBandCounts.getValue(targetScoreBand),
        targetDuplicateLabel = targetDuplicateLabel,
        targetDuplicateDrawCount = recentDuplicateCounts.getValue(targetDuplicateLabel),
        targetZeroScoreCount = targetZeroScoreCount,
        targetZeroScoreDrawCount = zeroScoreCounts.getValue(targetZeroScoreCount),
        allTimeCounts = allTimeCounts,
        trendWeightedScores = trendWeightedScores,
        groupSelectionWeights = buildGroupSelectionWeights(latestDraws, longTermDraws),
        appearedDigits = appearedDigits,
        topAppearedLastDigits = if (softLastDigit) (0..9).toList() else appearedDigits.last()
            .sortedByDescending { digit -> trendWeightedScores.last()[digit] }
            .take(appearedLastDigitCandidateCount),
        zeroScoreDigits = zeroScoreDigits,
        lowestPositiveScoreDigits = lowestPositiveScoreDigits,
    )
}

private fun generateCandidateSet(
    analysis: PensionLotteryGeneratorAnalysis,
    excludedWinningNumbers: Set<String>,
    random: Random = Random.Default,
    trace: PensionGenerationTrace? = null,
): List<PensionLotteryGeneratedNumber>? {
    val pairTypes = listOf(
        PensionLotteryGenerationType.APPEARED to PensionLotteryGenerationType.COLD_MIX,
        PensionLotteryGenerationType.APPEARED_SECOND to PensionLotteryGenerationType.COLD_MIX_SECOND,
    )
    repeat(MAX_SET_GENERATION_ATTEMPTS) {
        val selectedNumbers = mutableListOf<PensionLotteryGeneratedNumber>()
        var failed = false
        pairTypes.forEach { (appearedType, coldMixType) ->
            if (failed) return@forEach
            val selectedWinningNumbers = selectedNumbers.map(PensionLotteryGeneratedNumber::winningNumber).toSet()
            val appearedCandidate = generateCandidate(
                analysis = analysis,
                type = appearedType,
                excludedWinningNumbers = excludedWinningNumbers + selectedWinningNumbers,
                otherNumbers = selectedNumbers,
                maximumAttempts = MAX_SET_CANDIDATE_ATTEMPTS,
                generationSeed = random.nextLong(),
                trace = trace,
            )
            if (appearedCandidate == null) {
                failed = true
                return@forEach
            }
            val coldMixCandidate = generateCandidate(
                analysis = analysis,
                type = coldMixType,
                comparisonNumber = appearedCandidate.winningNumber,
                comparisonGroupNo = appearedCandidate.groupNo,
                excludedWinningNumbers = excludedWinningNumbers + selectedWinningNumbers + appearedCandidate.winningNumber,
                otherNumbers = selectedNumbers + appearedCandidate,
                maximumAttempts = MAX_SET_CANDIDATE_ATTEMPTS,
                generationSeed = random.nextLong(),
                trace = trace,
            )
            if (coldMixCandidate == null) {
                failed = true
                return@forEach
            }
            selectedNumbers += appearedCandidate
            selectedNumbers += coldMixCandidate
        }
        if (!failed && selectedNumbers.size == PensionLotteryGenerationType.entries.size) {
            return selectedNumbers.sortedBy { number -> number.type.ordinal }
        }
    }
    return null
}

private data class PensionSelectionWeights(val lastDigits: IntArray, val suffixes: IntArray? = null)

private fun pensionObservedNumber(analysis: PensionLotteryGeneratorAnalysis, type: PensionLotteryGenerationType,
    number: String, seed: Long, shownAt: LocalDateTime): PensionLotteryGeneratedNumber {
    val scores = calculatePensionNumberScores(analysis.latestDraws, number)
    val total = scores.sum()
    return PensionLotteryGeneratedNumber(type, 1, number, scores, total, pensionScoreBandLabel(total),
        pensionDuplicateLabel(number), emptySet(), emptyMap(), seed, shownAt, analysis.generationSnapshot)
}

// Directions.Spec.from(3019875). 당첨 이력은 최신순이며 after는 비교 구간 바로 다음에 나온 회차다.
internal fun pensionCase3019875(
    draws: List<PensionLotteryDrawEntity>, seed: Long, excluded: Set<String>, checkActive: () -> Unit,
): List<String> {
    val sampler = Pension3019875Sampler(draws, seed, excluded, checkActive)
    val path = linkedMapOf<Int, String>()
    for (slot in 1..4) path[slot] = sampler.pick(slot, path)
    return path.values.toList()
}

private class Pension3019875Sampler(
    draws: List<PensionLotteryDrawEntity>, seed: Long, private val excluded: Set<String>, private val checkActive: () -> Unit,
) {
    private val cumulative = Array(6) { IntArray(10) { 1 } }
    private val past = draws.mapTo(hashSetOf()) { it.winningNumber }
    private val random = java.util.SplittableRandom(seed xor 0x71D862945F3BA12CL)
    private val round = draws.first().roundNo + 1

    init {
        val recent = draws.take(20).map { it.winningNumber }
        require(recent.size >= 3 && recent.all { it.length == 6 && it.all { digit -> digit in '0'..'9' } }) {
            "3019875번 생성에 필요한 최근 연금 당첨번호를 확인해 주세요."
        }
        val nearest = (0 until recent.size - 2).sortedBy { after ->
            var distance = 0
            for (t in 0..1) for (position in 0..5) {
                if (recent[t][position] != recent[after + 1 + t][position]) {
                    distance += (if (position >= 4) 3 else 1) * (2 - t)
                }
            }
            distance
        }.take(2 + recent.size / 8)
        nearest.forEachIndexed { rank, after ->
            recent[after].forEachIndexed { position, digit ->
                cumulative[position][digit.digitToInt()] += nearest.size - rank
            }
        }
        for (weights in cumulative) for (digit in 1..9) weights[digit] += weights[digit - 1]
    }

    fun pick(slot: Int?, fixed: Map<Int, String>, others: List<String> = emptyList(), originalEnd: Char? = null,
        suffix: String? = null): String {
        val partner = if (suffix == null) when (slot) { 2 -> 3; 3 -> 2; else -> null } else null
        val forced = partner?.let { fixed[it]?.last() ?: originalEnd }
        val reserved = (fixed.values + others).mapTo(hashSetOf()) { it.takeLast(2) }
        val neighbors = if (slot == null) emptyList() else listOfNotNull(fixed[slot - 1], fixed[slot + 1])
        val digits = CharArray(6)
        if (suffix != null) {
            require(suffix.length == 4 && suffix.all { it in '0'..'9' })
            suffix.forEachIndexed { i, digit -> digits[i + 2] = digit }
        }
        for (attempt in 1..4096) {
            checkActive()
            for (position in (if (suffix != null) 1 else 5) downTo 0) {
                if (position == 5 && forced != null) {
                    digits[position] = forced
                    continue
                }
                val trust = if (position >= 4) 90 else 45
                val digit = if (random.nextInt(100) >= trust) random.nextInt(10) else {
                    val weights = cumulative[position]
                    val pick = random.nextInt(weights.last())
                    weights.indexOfFirst { it > pick }
                }
                digits[position] = digit.digitToChar()
            }
            val number = digits.concatToString()
            if (number in past || number in excluded || number.takeLast(2) in reserved) continue
            if (fixed.any { (other, value) -> other != partner && value.last() == number.last() }) continue
            if (neighbors.any { differingPositionCount(number, it) < 3 }) continue
            if (slot == null && others.takeLast(3).any { it.last() == number.last() }) continue
            return number
        }
        error("${round}회 조건에 맞는 번호를 생성하지 못했습니다.")
    }
}

private fun planFirstPensionFour(draws: List<PensionLotteryDrawEntity>, weights: PensionSelectionWeights,
    appeared: List<String>, mixed: List<String>, firstSeed: Long): PensionFirstFourPlan {
    val seedBase = firstSeed - 1L
    val shortlists = listOf(appeared, mixed)
    val recent = IntArray(100)
    val middle = IntArray(100)
    val long = IntArray(100)
    val lastDigits = IntArray(10)
    val triples = IntArray(1000)
    draws.take(156).forEachIndexed { age, draw ->
        val digits = draw.winningNumber.takeLast(3).toInt()
        val suffix = digits % 100
        long[suffix]++
        lastDigits[suffix % 10]++
        if (age < 78) {
            middle[suffix]++
            triples[digits]++
        }
        if (age < 26) recent[suffix]++
    }
    val base = mutableListOf<String>()
    repeat(4) { slot ->
        val usedEnds = base.map { it.last().digitToInt() }.toSet()
        val usedSuffixes = base.map { it.takeLast(2) }.toSet()
        val prior = base.lastOrNull()
        val choices = shortlists[slot % 2].filter { n ->
            val end = n.last().digitToInt()
            n.takeLast(2) !in usedSuffixes && (prior == null || differingPositionCount(n, prior) >= 3) &&
                (end !in usedEnds || slot == 3 && weights.lastDigits[end] >= 27)
        }.groupBy { it.last().digitToInt() }.toSortedMap()
        require(choices.isNotEmpty()) { "압축 후보에서 ${slot + 1}번째 세트의 조건을 충족할 번호가 없습니다." }
        val random = java.util.Random((seedBase + 17L + slot) xor 0x6229D44E034A208FL)
        val end = choices.keys.drawWeighted(random) { digit ->
            val weight = weights.lastDigits[digit]
            if (digit in usedEnds) (weight * 220 + 50) / 100 else weight
        }
        base += choices.getValue(end).drawWeighted(random) { n ->
            val suffix = n.takeLast(2).toInt()
            if (slot == 3) maxOf(8, 24 + 5 * (3 * recent[suffix] - middle[suffix])) else 12 + 10 * middle[suffix]
        }
    }

    fun hasPair(numbers: List<String>) = numbers.map { it.last() }.toSet().size == 3
    fun replacements(numbers: List<String>, slot: Int): List<String> {
        val ends = numbers.filterIndexed { index, _ -> index != slot }.map { it.last() }.toSet()
        val suffixes = numbers.map { it.takeLast(2) }.toSet()
        val before = numbers[slot - 1]
        val after = numbers.getOrNull(slot + 1)
        return shortlists[slot % 2].filter { n ->
            n.last() in ends && n.takeLast(2) !in suffixes && differingPositionCount(n, before) >= 3 &&
                (after == null || differingPositionCount(n, after) >= 3)
        }
    }

    // 실험의 기준 순서를 먼저 재현하고, 끝자리 쌍이 이미 있으면 두 번째 세트도 유지한다.
    val reference = base.toMutableList()
    val priorEntropy = BigInteger.valueOf(seedBase xor 0x7A638347L).multiply(BigInteger.valueOf(0xE120FC1L))
    if (!hasPair(reference) && priorEntropy.pensionIndex(17, 100) < 10) {
        fun score(n: String) = 30 / (1 + triples[n.takeLast(3).toInt()]) + 2 * middle[n.takeLast(2).toInt()]
        val previous = (2..3).flatMap { slot ->
            replacements(reference, slot).map { n -> Triple(slot, n, score(n) - score(reference[slot])) }
        }.filter { it.third >= 10 }.sortedWith(compareByDescending<Triple<Int, String, Int>> { it.third }
            .thenBy { ((it.second.toInt() + seedBase) / 67L) % 65521L }).take(5)
        if (previous.isNotEmpty()) {
            val (slot, n) = previous[priorEntropy.pensionIndex(33, previous.size)]
            reference[slot] = n
        }
    }
    if (hasPair(reference)) return PensionFirstFourPlan(reference, reference)

    fun score(n: String) = lastDigits[n.last().digitToInt()] + 3 * long[n.takeLast(2).toInt()]
    val secondScore = score(reference[1])
    val otherSum = reference[0].toInt() + reference[2].toInt() + reference[3].toInt()
    val candidates = replacements(reference, 1).filter { score(it) - secondScore >= -15 }
        .sortedWith(compareByDescending<String> { score(it) }.thenBy { ((otherSum + it.toInt() + seedBase) / 57L) % 65521L })
        .take(2)
    if (candidates.isEmpty()) return PensionFirstFourPlan(reference, reference)
    val entropy = BigInteger.valueOf(seedBase xor 0x59A671FD9L).multiply(BigInteger.valueOf(0xE21A7C71L))
    val issued = reference.toMutableList().apply { this[1] = candidates[entropy.pensionIndex(34, candidates.size)] }
    return PensionFirstFourPlan(reference, issued)
}

private fun BigInteger.pensionIndex(shift: Int, size: Int): Int = shiftRight(shift).mod(BigInteger.valueOf(size.toLong())).toInt()

private fun pensionCase557LastDigitWeights(draws: List<PensionLotteryDrawEntity>): IntArray {
    val recent = IntArray(10)
    val previous = IntArray(10)
    draws.take(78).forEachIndexed { index, draw ->
        val counts = if (index < 26) recent else previous
        counts[draw.winningNumber.last().digitToInt()]++
    }
    return IntArray(10) { digit -> 16 + (2 * recent[digit] - previous[digit]).coerceAtLeast(-8) }
}

private fun pensionCase55837Weights(draws: List<PensionLotteryDrawEntity>): PensionSelectionWeights {
    val waiting = IntArray(10) { 36 }
    val suffixCounts = IntArray(100)
    draws.take(78).forEachIndexed { age, draw ->
        val suffix = draw.winningNumber.takeLast(2).toInt()
        val digit = suffix % 10
        waiting[digit] = minOf(waiting[digit], age)
        suffixCounts[suffix]++
    }
    return PensionSelectionWeights(
        lastDigits = IntArray(10) { digit -> 22 + waiting[digit] / 2 },
        suffixes = IntArray(100) { suffix -> 12 + 10 * suffixCounts[suffix] },
    )
}

private fun pensionCase55837Shape(number: String): Int {
    val counts = IntArray(10)
    for (digit in number) counts[digit.digitToInt()]++
    if (counts.any { it >= 3 }) return 3
    return counts.count { it == 2 }
}

private fun pensionCase55837Quotas(draws: List<PensionLotteryDrawEntity>): IntArray {
    val weights = IntArray(4) { 24 }
    draws.take(156).forEachIndexed { age, draw ->
        weights[pensionCase55837Shape(draw.winningNumber)] += if (age < 13) 5 else 4
    }
    val total = weights.sum()
    var cumulative = 0
    var assigned = 0
    return IntArray(weights.size) { shape ->
        cumulative += weights[shape]
        val boundary = 250 * cumulative / total
        val seats = boundary - assigned
        assigned = boundary
        seats
    }
}

private fun generateWeightedPensionPool(
    analysis: PensionLotteryGeneratorAnalysis,
    draws: List<PensionLotteryDrawEntity>,
    type: PensionLotteryGenerationType,
    comparison: String?,
    excluded: Set<String>,
    others: List<PensionLotteryGeneratedNumber>,
    seed: Long,
    weights: PensionSelectionWeights,
    trace: PensionGenerationTrace,
    recordPool: (Map<String, Any?>) -> Unit,
): PensionLotteryGeneratedNumber? {
    val quotas = if (analysis.generationSnapshot.usesCase55837) pensionCase55837Quotas(draws) else null
    val lastDigits = if (quotas == null) {
        val excludedDigit = comparison?.last()?.digitToInt()
        (0..9).filter { it != excludedDigit }.toMutableList().apply {
            java.util.Collections.shuffle(this, java.util.Random(seed xor PENSION_SHORTLIST_SALT))
        }
    } else emptyList()
    val random = java.util.SplittableRandom(seed xor 0x3D64A790237175EAL)
    // 실험 원본과 같은 위치에서 여섯 자리 난수 추출을 시작한다.
    if (quotas != null) random.nextInt(10_000)
    val pool = linkedSetOf<String>()
    repeat(MAX_GENERATION_ATTEMPTS) {
        trace.attempt()
        val value = if (quotas != null) random.nextInt(1_000_000)
            else random.nextInt(100_000) * 10 + lastDigits[pool.size % lastDigits.size]
        val number = value.toString().padStart(6, '0')
        if (number in excluded || number in analysis.pastWinningNumbers || number in pool ||
            (comparison != null && (number.last() == comparison.last() || differingPositionCount(number, comparison) < 3))) return@repeat
        if (quotas != null) {
            val shape = pensionCase55837Shape(number)
            if (quotas[shape] == 0) return@repeat
            quotas[shape]--
        }
        pool.add(number)
        if (pool.size == 250) {
            val generatedAt = lotteryEvaluationNow()
            val candidates = pool.map { value ->
                val scores = calculatePensionNumberScores(analysis.latestDraws, value)
                val total = scores.sum()
                PensionLotteryGeneratedNumber(type, 1, value, scores, total, pensionScoreBandLabel(total), pensionDuplicateLabel(value),
                    emptySet(), emptyMap(), seed, generatedAt, analysis.generationSnapshot)
            }
            val priorUses = others.groupingBy { it.winningNumber.last().digitToInt() }.eachCount()
            // 순차 발급 실험은 새 후보 묶음의 첫 발급 시드로 원본 시드 + 16을 사용한다.
            return selectFromCompressedPensionPool(candidates, false, seed, seed + 16L, comparison, null, excluded, others,
                priorUses, recordPool, null, weights)
        }
    }
    return null
}

private fun pensionCase557Order(candidates: List<PensionLotteryGeneratedNumber>, shuffled: List<Int>): List<Int> {
    val first = IntArray(10) { -1 }
    val last = IntArray(10) { -1 }
    val prefixes = candidates.map { it.winningNumber.take(3) }
    for (index in shuffled) {
        val digit = candidates[index].winningNumber.last().digitToInt()
        if (first[digit] < 0 || prefixes[index] < prefixes[first[digit]]) first[digit] = index
        if (last[digit] < 0 || prefixes[index] > prefixes[last[digit]]) last[digit] = index
    }
    return buildSet {
        for (digit in first.indices) if (first[digit] >= 0) {
            add(first[digit])
            add(last[digit])
        }
        addAll(shuffled)
    }.toList()
}

private fun pensionCase55837Order(candidates: List<PensionLotteryGeneratedNumber>, shuffled: List<Int>): List<Int> {
    val rows = shuffled.groupBy { candidates[it].winningNumber.last() }.values.map { row ->
        val prefixes = mutableSetOf<String>()
        val leading = row.filter { prefixes.add(candidates[it].winningNumber.take(2)) }
        val leadingSet = leading.toSet()
        leading + row.filterNot { it in leadingSet }
    }
    return buildList(candidates.size) {
        // 같은 배정 횟수에서는 섞인 후보에서 먼저 등장한 끝자리를 앞에 둔다.
        for (position in 0 until rows.maxOf { it.size }) {
            for (row in rows) row.getOrNull(position)?.let { add(it) }
        }
    }
}

private fun <T> Iterable<T>.drawWeighted(random: java.util.Random, weight: (T) -> Int): T {
    var ticket = random.nextInt(sumOf(weight))
    return first { item ->
        ticket -= weight(item)
        ticket < 0
    }
}

private fun selectFromCompressedPensionPool(
    candidates: List<PensionLotteryGeneratedNumber>, fixedShortlist: Boolean, seed: Long, issueSeed: Long,
    comparison: String?, comparisonGroup: Int?, excluded: Set<String>, others: List<PensionLotteryGeneratedNumber>,
    lastDigitUses: Map<Int, Int>, recordPool: ((Map<String, Any?>) -> Unit)?,
    captureShortlist: ((List<PensionLotteryGeneratedNumber>, List<PensionLotteryGeneratedNumber>) -> Unit)?,
    weights: PensionSelectionWeights? = null,
): PensionLotteryGeneratedNumber? {
    val shuffled = candidates.indices.toMutableList()
    if (!fixedShortlist) java.util.Collections.shuffle(shuffled, java.util.Random(seed xor PENSION_SHORTLIST_SALT))
    val suffixWeights = weights?.suffixes
    val order = when {
        fixedShortlist || weights == null -> shuffled
        suffixWeights != null -> pensionCase55837Order(candidates, shuffled)
        else -> pensionCase557Order(candidates, shuffled)
    }
    val ranked = order.take(50)
    val bannedSuffixes = others.sortedByDescending { it.generatedAt }.take(3).map { it.winningNumber.takeLast(2) }.toSet()
    fun uses(index: Int): Int = lastDigitUses[candidates[index].winningNumber.last().digitToInt()] ?: 0
    val remaining = ranked.filter { index ->
        val number = candidates[index].winningNumber
        number.takeLast(2) !in bannedSuffixes && number !in excluded && (comparison == null ||
            (number.last() != comparison.last() && differingPositionCount(number, comparison) >= 3))
    }
    val minimum = remaining.minOfOrNull(::uses) ?: return null
    val eligible = remaining.filter { uses(it) == minimum }
    val random = java.util.Random(issueSeed xor 0x6229D44E034A208FL)
    val selected = if (weights == null) {
        eligible[random.nextInt(eligible.size)]
    } else {
        val digits = eligible.groupBy { candidates[it].winningNumber.last().digitToInt() }.toSortedMap()
        val digit = digits.keys.drawWeighted(random) { weights.lastDigits[it] }
        val choices = digits.getValue(digit)
        if (suffixWeights == null) choices[random.nextInt(choices.size)]
        else choices.drawWeighted(random) { suffixWeights[candidates[it].winningNumber.takeLast(2).toInt()] }
    }
    if (recordPool != null) {
        val positions = IntArray(candidates.size)
        order.forEachIndexed { position, index -> positions[index] = position + 1 }
        recordPool(mapOf(
            "type" to candidates[selected].type.name, "pool" to candidates.map { it.winningNumber },
            "allGroups" to true,
            "rankingBasis" to when {
                suffixWeights != null -> LotteryCandidateArchive.PENSION_LAST_DIGIT_PREFIX_SPREAD
                weights != null -> LotteryCandidateArchive.PENSION_LAST_DIGIT_PREFIX_EXTREMES
                else -> LotteryCandidateArchive.PENSION_UNIFORM_SHUFFLE
            },
            "generationContext" to mapOf("comparisonNumber" to comparison, "comparisonGroupNo" to comparisonGroup,
                "excludedWinningNumbers" to excluded.sorted(), "otherNumbers" to others.map { it.winningNumber },
                "seed" to seed.toString(), "issueSeed" to issueSeed.toString()),
            "order" to order, "ranked" to ranked, "selected" to listOf(selected),
            "rankingReason" to when {
                suffixWeights != null -> "끝자리별로 앞 두 자리가 다른 후보를 우선 배분한 결과 50개에 들지 않음"
                weights != null -> "끝자리별 앞 세 자리의 최솟값·최댓값을 먼저 남긴 후 50개 한도에서 제외"
                else -> "균등하게 섞은 250개 후보 중 처음 50개에 들지 않음"
            },
            "scores" to ranked.map { positions[it] },
            "scoreColumns" to listOf(if (weights == null) "균등 추첨 순번" else "압축 순번", "6자리 총점"),
            "allScores" to candidates.mapIndexed { index, number -> listOf(positions[index], number.totalScore) },
            "rankedColdPriorities" to ranked.map { candidates[it].coldPriorityScores.mapKeys { entry -> entry.key.toString() } },
            "selectionReasons" to ranked.associate { index ->
                index.toString() to when {
                    index == selected -> "SELECTED"
                    candidates[index].winningNumber.takeLast(2) in bannedSuffixes -> "DUPLICATE_TWO_DIGIT_SUFFIX"
                    uses(index) > minimum -> "LAST_DIGIT_REUSE"
                    weights == null -> "UNIFORM_FINAL_DRAW"
                    suffixWeights != null && candidates[index].winningNumber.last() != candidates[selected].winningNumber.last() -> "LAST_DIGIT_WAIT_DRAW"
                    suffixWeights != null -> "WITHIN_LAST_DIGIT_SUFFIX_DRAW"
                    candidates[index].winningNumber.last() != candidates[selected].winningNumber.last() -> "LAST_DIGIT_TREND_DRAW"
                    else -> "WITHIN_LAST_DIGIT_DRAW"
                }
            },
        ) + if (weights == null) emptyMap() else mapOf(
            "lastDigitSelection" to buildMap<String, Any> {
                put("chosen", candidates[selected].winningNumber.last().digitToInt())
                put("eligible", eligible.map { candidates[it].winningNumber.last().digitToInt() }.distinct().sorted())
                put("weights", weights.lastDigits.toList())
                put("priorUses", (0..9).map { lastDigitUses[it] ?: 0 })
                if (suffixWeights != null) put("twoDigitSuffixWeights", suffixWeights.toList())
            },
        ))
    }
    captureShortlist?.invoke(candidates, ranked.map(candidates::get))
    return candidates[selected]
}

private fun generateCandidate(
    analysis: PensionLotteryGeneratorAnalysis,
    type: PensionLotteryGenerationType,
    comparisonNumber: String? = null,
    comparisonGroupNo: Int? = null,
    excludedWinningNumbers: Set<String> = emptySet(),
    otherNumbers: List<PensionLotteryGeneratedNumber> = emptyList(),
    maximumAttempts: Int = MAX_GENERATION_ATTEMPTS,
    generationSeed: Long = Random.nextLong(),
    trace: PensionGenerationTrace? = null,
    recordPool: ((Map<String, Any?>) -> Unit)? = null,
    poolSelection: Boolean = org.json.JSONObject(analysis.generationSnapshot.configJson).optBoolean("candidatePipeline", false),
    fixedShortlist: List<PensionLotteryGeneratedNumber>? = null,
    preferredNumber: String? = null,
    captureShortlist: ((List<PensionLotteryGeneratedNumber>, List<PensionLotteryGeneratedNumber>) -> Unit)? = null,
    spreadSuffixes: Boolean = false,
): PensionLotteryGeneratedNumber? {
    val random = Random(generationSeed)
    val patternModel = analysis.patternModel()
    val config = org.json.JSONObject(analysis.generationSnapshot.configJson)
    val case36 = poolSelection && config.optString("candidatePipelineId") == PENSION_CASE36_PIPELINE
    val lastDigitUseCounts = if (analysis.preferDistinctLastDigits) {
        otherNumbers.groupingBy { it.winningNumber.last().digitToInt() }.eachCount()
    } else {
        emptyMap()
    }
    val allowedLastDigits = when (type.pattern) {
        PensionLotteryNumberPattern.APPEARED -> analysis.topAppearedLastDigits
        PensionLotteryNumberPattern.COLD_MIX -> preferredColdMixLastDigits(analysis)
    }.filter { it != comparisonNumber?.lastOrNull()?.digitToInt() }
    val minimumLastDigitUseCount = allowedLastDigits.minOfOrNull { lastDigitUseCounts[it] ?: 0 } ?: 0
    var bestCandidate: PensionLotteryGeneratedNumber? = null
    val pool = linkedMapOf<String, PensionLotteryGeneratedNumber>()
    fun selectPool(): PensionLotteryGeneratedNumber? {
        if (fixedShortlist == null && pool.size < 250) return null
        val candidates = fixedShortlist ?: pool.values.toList()
        if (case36) {
            val initialRoundPool = fixedShortlist == null && config.optString("roundPool") == LotteryCandidateArchive.PENSION_ROUND_POOL
            // 순차 발급 실험은 새 풀의 최초 선택에 원본 시드 + 16을 사용했다.
            val issueSeed = if (initialRoundPool) generationSeed + 16L else generationSeed
            return selectFromCompressedPensionPool(candidates, fixedShortlist != null, generationSeed, issueSeed,
                comparisonNumber, comparisonGroupNo, excludedWinningNumbers, otherNumbers, lastDigitUseCounts,
                recordPool, captureShortlist)
        }
        val weights = if (type.pattern == PensionLotteryNumberPattern.APPEARED) analysis.appearedLastDigitWeights else analysis.coldLastDigitWeights
        val suffixPolicy = config.optString("candidatePipelineId") == PENSION_PRIZE_PIPELINE
        val priorSuffixes = if (suffixPolicy) otherNumbers.sortedByDescending { it.generatedAt }.take(3)
            .map { it.winningNumber.takeLast(2) }.toSet() else emptySet()
        fun available(index: Int) = candidates[index].winningNumber.takeLast(2) !in priorSuffixes
        fun digitsFor(indices: List<Int>): List<Int> {
            val digits = indices.map { candidates[it].winningNumber.last().digitToInt() }.distinct()
            val minimum = digits.minOf { lastDigitUseCounts[it] ?: 0 }
            return digits.filter { (lastDigitUseCounts[it] ?: 0) == minimum }
        }
        fun drawFrom(indices: List<Int>, digits: List<Int> = digitsFor(indices)): Int {
            var draw = random.nextDouble() * digits.sumOf { weights[it].toDouble().coerceAtLeast(1.0) }
            val digit = digits.firstOrNull { draw -= weights[it].toDouble().coerceAtLeast(1.0); draw < 0 } ?: digits.last()
            val choices = indices.filter { candidates[it].winningNumber.last().digitToInt() == digit }
            return choices[random.nextInt(choices.size)]
        }
        if (fixedShortlist != null) {
            val remaining = candidates.indices.filter { i ->
                val number = candidates[i].winningNumber
                number !in excludedWinningNumbers && (comparisonNumber == null ||
                    (number.last() != comparisonNumber.last() && differingPositionCount(number, comparisonNumber) >= 3))
            }
            val eligible = remaining.filter(::available)
            if (eligible.isEmpty()) return null
            if (preferredNumber != null) eligible.firstOrNull { candidates[it].winningNumber == preferredNumber }?.let { return candidates[it] }
            val original = drawFrom(remaining)
            return candidates[if (available(original)) original else drawFrom(eligible)]
        }
        val useTotal = (analysis.lastDigitStrength == 0.5) != patternModel.pensionAlternateRanking
        fun baseScore(index: Int, total: Boolean = useTotal): Double = (if (total) candidates[index].totalScore
            else weights[candidates[index].winningNumber.last().digitToInt()]).toDouble()
        val adjustments = DoubleArray(candidates.size) { index ->
            patternModel.adjustment(candidates[index].winningNumber, lotto = false)
        }
        fun rankingScores(total: Boolean): DoubleArray {
            val scores = DoubleArray(candidates.size) { baseScore(it, total) }
            if (patternModel.weights.isNotEmpty()) {
                val maximum = scores.max().coerceAtLeast(1.0)
                for (index in scores.indices) scores[index] = scores[index] / maximum * 100.0 + adjustments[index]
            }
            return scores
        }
        val scores = rankingScores(useTotal)
        val ordered = candidates.indices.sortedByDescending { scores[it] }
        // 상위 압축에서도 후보에 존재하는 끝자리별 최상위 번호를 남겨 분산 선택을 유지한다.
        val representatives = ordered.distinctBy { candidates[it].winningNumber.last() }
        val spreadShortlist = spreadSuffixes || config.optString("shortlistPolicy") == PENSION_SHORTLIST_SPREAD_POLICY
        fun shortlist(order: List<Int>, protected: List<Int>): List<Int> =
            if (spreadShortlist) PensionShortlistComparison.spreadSeats(order, protected) {
                candidates[it].winningNumber.takeLast(2).toInt()
            } else (protected + order).distinct().take(50)
        val previousRanked = shortlist(ordered, representatives).sortedByDescending { scores[it] }
        val original = drawFrom(previousRanked)
        val ranked = if (previousRanked.any(::available)) previousRanked else {
            val reserve = ordered.firstOrNull(::available) ?: return null
            val replace = previousRanked.last { it !in representatives }
            (previousRanked - replace + reserve).sortedByDescending { scores[it] }
        }
        val eligible = ranked.filter(::available)
        val digits = digitsFor(eligible)
        val selected = if (available(original)) original else drawFrom(eligible, digits)
        val digit = candidates[selected].winningNumber.last().digitToInt()
        val minimumUse = lastDigitUseCounts[digit] ?: 0
        recordPool?.invoke(mapOf("type" to type.name, "pool" to candidates.map { it.winningNumber },
            "allGroups" to analysis.generationSnapshot.usesAllGroups,
            "candidateGroups" to if (analysis.generationSnapshot.usesAllGroups) null else candidates.map { it.groupNo },
            "previousSelection" to original,
            "suffixComparison" to if (suffixPolicy) mapOf("priorSuffixes" to priorSuffixes.sorted(),
                "before" to (priorSuffixes + candidates[original].winningNumber.takeLast(2)).size,
                "after" to (priorSuffixes + candidates[selected].winningNumber.takeLast(2)).size) else null,
            "rankingBasis" to if (useTotal) "HISTORICAL_TOTAL" else "LAST_DIGIT",
            "lastDigitSelection" to mapOf("chosen" to digit, "eligible" to digits,
                "weights" to weights.map { it.coerceAtLeast(1) }, "priorUses" to (0..9).map { lastDigitUseCounts[it] ?: 0 }),
            "alternateRanking" to run {
                val alternativeScores = rankingScores(!useTotal)
                val alternative = candidates.indices.sortedByDescending { alternativeScores[it] }
                shortlist(alternative, alternative.distinctBy { candidates[it].winningNumber.last() })
            },
            "generationContext" to mapOf("comparisonNumber" to comparisonNumber, "comparisonGroupNo" to comparisonGroupNo,
                "excludedWinningNumbers" to excludedWinningNumbers.sorted(),
                "otherNumbers" to otherNumbers.map { it.winningNumber }, "seed" to generationSeed.toString()),
            "ranked" to ranked, "selected" to listOf(selected), "scores" to ranked.map { scores[it] },
            "rankingReason" to if (spreadShortlist) "끝 두 자리 중복이 적은 번호를 우선한 50개에서 제외"
                else "끝자리별 대표를 보존한 뒤 상위 50개 한도에서 제외",
            "order" to ordered, "scoreColumns" to listOf("종합", "기존 순위 점수", "반복 패턴 보정", "6자리 총점"),
            "allScores" to candidates.indices.map { listOf(scores[it], baseScore(it), adjustments[it], candidates[it].totalScore.toDouble()) },
            "selectionReasons" to ranked.associate { index -> index.toString() to when {
                index == selected -> "SELECTED"
                !available(index) -> "DUPLICATE_TWO_DIGIT_SUFFIX"
                (lastDigitUseCounts[candidates[index].winningNumber.last().digitToInt()] ?: 0) > minimumUse -> "LAST_DIGIT_REUSE"
                candidates[index].winningNumber.last().digitToInt() != digit -> "LAST_DIGIT_WEIGHTED_DRAW"
                else -> "WITHIN_LAST_DIGIT_DRAW"
            } }) + if (config.optString("roundPool") == LotteryCandidateArchive.PENSION_ROUND_POOL)
                mapOf("rankedColdPriorities" to ranked.map { index -> candidates[index].coldPriorityScores.mapKeys { it.key.toString() } })
                else emptyMap())
        captureShortlist?.invoke(candidates, ranked.map(candidates::get))
        return candidates[selected]
    }
    if (fixedShortlist != null) {
        require(poolSelection && fixedShortlist.size == 50 && recordPool == null && captureShortlist == null)
        return selectPool()
    }
    var bestLastDigitUseCount = Int.MAX_VALUE
    val coldUnavailable = type.pattern == PensionLotteryNumberPattern.COLD_MIX &&
        analysis.targetZeroScoreCount > 0 &&
        analysis.zeroScoreDigits.count { digits -> digits.isNotEmpty() } < analysis.targetZeroScoreCount
    if (coldUnavailable && !case36) return null
    val uniform = if (case36) java.util.SplittableRandom(generationSeed xor 0x3571008C4A7DE311L) else null
    repeat(maximumAttempts) { attempt ->
        trace?.attempt()
        val selection = when {
            uniform != null && attempt % 2 == 1 -> CandidateSelection(
                uniform.nextInt(1_000_000).toString().padStart(6, '0'), emptySet(), emptyMap())
            coldUnavailable -> null
            type.pattern == PensionLotteryNumberPattern.APPEARED -> buildAppearedSelection(
                analysis = analysis,
                comparisonLastDigit = comparisonNumber?.lastOrNull()?.digitToInt(),
                random = random,
            )

            else -> buildColdMixSelection(
                analysis = analysis,
                comparisonLastDigit = comparisonNumber?.lastOrNull()?.digitToInt(),
                random = random,
            )
        }
        if (!pensionFilter(trace, "selection", selection != null)) return@repeat
        requireNotNull(selection)
        if (!pensionFilter(trace, "pastWinner", selection.winningNumber !in analysis.pastWinningNumbers)) return@repeat
        if (!pensionFilter(trace, "recommendationAndBatch", selection.winningNumber !in excludedWinningNumbers)) return@repeat
        if (!pensionFilter(trace, "pairDifference", comparisonNumber == null || differingPositionCount(selection.winningNumber, comparisonNumber) >= 3)) {
            return@repeat
        }
        if (!pensionFilter(trace, "pairLastDigit", comparisonNumber == null || selection.winningNumber.last() != comparisonNumber.last())) return@repeat
        if (!pensionFilter(trace, "duplicateType", pensionDuplicateLabel(selection.winningNumber) == analysis.targetDuplicateLabel || patternModel.admits(selection.winningNumber))) return@repeat

        val digitScores = calculatePensionNumberScores(analysis.latestDraws, selection.winningNumber)
        val totalScore = digitScores.sum()
        val scoreBand = pensionScoreBandLabel(totalScore)
        if (!case36 && !pensionFilter(trace, "scoreBand", scoreBand == analysis.targetScoreBand)) return@repeat
        val allGroups = analysis.generationSnapshot.usesAllGroups
        val availableGroups = if (allGroups) listOf(1) else (1..5).filter { groupNo -> groupNo != comparisonGroupNo }
        if (!pensionFilter(trace, "group", availableGroups.isNotEmpty())) return@repeat

        val lastDigitUseCount = lastDigitUseCounts[selection.winningNumber.last().digitToInt()] ?: 0
        if (!poolSelection && lastDigitUseCount >= bestLastDigitUseCount) return@repeat
        val candidate = PensionLotteryGeneratedNumber(
            type = type,
            groupNo = if (allGroups) 1 else weightedGroup(
                candidates = availableGroups,
                weights = analysis.groupSelectionWeights,
                random = random,
            ),
            winningNumber = selection.winningNumber,
            digitScores = digitScores,
            totalScore = totalScore,
            scoreBand = scoreBand,
            duplicateLabel = pensionDuplicateLabel(selection.winningNumber),
            coldPositions = selection.coldPositions,
            coldPriorityScores = selection.coldPriorityScores,
            generationSeed = generationSeed,
            generatedAt = lotteryEvaluationNow(),
            generationSnapshot = analysis.generationSnapshot,
        )
        if (poolSelection) {
            pool.putIfAbsent(candidate.winningNumber, candidate)
            if (pool.size == 250) return selectPool()
            return@repeat
        }
        if (lastDigitUseCount == minimumLastDigitUseCount) return candidate
        bestCandidate = candidate
        bestLastDigitUseCount = lastDigitUseCount
    }

    if (poolSelection) return selectPool()
    // 끝자리 분산 때문에 기존 필수 조건을 만족한 번호까지 버리지 않는다.
    if (bestCandidate != null) {
        Log.i("PensionGenerator", "Last digit fallback: throughRound=${analysis.generationSnapshot.analysisThroughRound} type=$type attempts=$maximumAttempts reuse=$bestLastDigitUseCount minimum=$minimumLastDigitUseCount")
    }
    return bestCandidate
}

private fun buildAppearedSelection(
    analysis: PensionLotteryGeneratorAnalysis,
    comparisonLastDigit: Int?,
    random: Random,
): CandidateSelection? {
    val coldMixLastDigits = preferredColdMixLastDigits(analysis)
    val lastDigitCandidates = analysis.topAppearedLastDigits.filter { digit ->
        digit != comparisonLastDigit &&
            (comparisonLastDigit != null || coldMixLastDigits.any { coldDigit -> coldDigit != digit })
    }
    if (lastDigitCandidates.isEmpty()) return null

    val digits = MutableList(LAST_DIGIT_POSITION + 1) { 0 }
    digits[LAST_DIGIT_POSITION] = weightedDigit(
        candidates = lastDigitCandidates,
        random = random,
    ) { digit -> analysis.appearedLastDigitWeights[digit] }
    for (position in 0 until LAST_DIGIT_POSITION) {
        digits[position] = analysis.appearedDigits[position].random(random)
    }
    return CandidateSelection(
        winningNumber = digits.joinToString(""),
        coldPositions = emptySet(),
        coldPriorityScores = emptyMap(),
    )
}

private fun buildColdMixSelection(
    analysis: PensionLotteryGeneratorAnalysis,
    comparisonLastDigit: Int?,
    random: Random,
): CandidateSelection? {
    if (analysis.softLastDigit) return buildSoftColdMixSelection(analysis, comparisonLastDigit, random)
    val zeroScorePositions = analysis.zeroScoreDigits.indices.filter { position ->
        analysis.zeroScoreDigits[position].isNotEmpty()
    }
    val useZeroScoreTarget = analysis.targetZeroScoreCount > 0
    val coldPositions = if (useZeroScoreTarget) {
        if (zeroScorePositions.size < analysis.targetZeroScoreCount) return null
        if (LAST_DIGIT_POSITION in zeroScorePositions) {
            setOf(LAST_DIGIT_POSITION) + zeroScorePositions
                .filter { position -> position != LAST_DIGIT_POSITION }
                .shuffled(random)
                .take(analysis.targetZeroScoreCount - 1)
        } else {
            zeroScorePositions.shuffled(random).take(analysis.targetZeroScoreCount).toSet()
        }
    } else {
        val coldPositionCount = random.nextInt(1, 3)
        setOf(LAST_DIGIT_POSITION) + (0 until LAST_DIGIT_POSITION)
            .shuffled(random)
            .take(coldPositionCount - 1)
    }
    val coldPriorityScores = mutableMapOf<Int, Int>()
    val digits = MutableList(LAST_DIGIT_POSITION + 1) { 0 }

    fun candidatesFor(position: Int): List<Int> = if (position in coldPositions) {
        if (useZeroScoreTarget) {
            analysis.zeroScoreDigits[position]
        } else {
            analysis.lowestPositiveScoreDigits[position]
        }
    } else {
        analysis.appearedDigits[position]
    }

    fun selectDigit(position: Int, candidates: List<Int>): Int {
        return if (position in coldPositions) {
            weightedDigit(
                candidates = candidates,
                random = random,
            ) { digit -> analysis.allTimeCounts[position][digit] }.also { selectedDigit ->
                val maxAllTimeCount = analysis.allTimeCounts[position].maxOrNull()?.coerceAtLeast(1) ?: 1
                val priorityScore = (
                    analysis.allTimeCounts[position][selectedDigit].toDouble() / maxAllTimeCount * 100.0
                    ).roundToInt()
                coldPriorityScores[position] = priorityScore
            }
        } else if (position == LAST_DIGIT_POSITION) {
            weightedDigit(
                candidates = candidates,
                random = random,
            ) { digit -> analysis.trendWeightedScores[position][digit] }
        } else {
            candidates.random(random)
        }
    }

    val lastDigitCandidates = candidatesFor(LAST_DIGIT_POSITION)
        .filter { digit -> digit != comparisonLastDigit }
    if (lastDigitCandidates.isEmpty()) return null
    digits[LAST_DIGIT_POSITION] = selectDigit(LAST_DIGIT_POSITION, lastDigitCandidates)

    for (position in 0 until LAST_DIGIT_POSITION) {
        val candidates = candidatesFor(position)
        if (candidates.isEmpty()) return null
        digits[position] = selectDigit(position, candidates)
    }
    return CandidateSelection(
        winningNumber = digits.joinToString(""),
        coldPositions = coldPositions,
        coldPriorityScores = coldPriorityScores,
    )
}

private fun buildSoftColdMixSelection(
    analysis: PensionLotteryGeneratorAnalysis,
    comparisonLastDigit: Int?,
    random: Random,
): CandidateSelection? {
    val digits = MutableList(6) { 0 }
    digits[LAST_DIGIT_POSITION] = weightedDigit((0..9).filter { it != comparisonLastDigit }, random) {
        analysis.coldLastDigitWeights[it]
    }
    val usesZero = analysis.targetZeroScoreCount > 0
    val coldDigits = if (usesZero) analysis.zeroScoreDigits else analysis.lowestPositiveScoreDigits
    val lastIsCold = digits.last() in coldDigits.last()
    val count = if (usesZero) analysis.targetZeroScoreCount else random.nextInt(1, 3)
    val frontCount = count - if (lastIsCold) 1 else 0
    val eligibleFront = (0 until LAST_DIGIT_POSITION).filter { coldDigits[it].isNotEmpty() }
    if (frontCount !in 0..eligibleFront.size) return null
    val positions = eligibleFront.shuffled(random).take(frontCount).toSet() + if (lastIsCold) setOf(LAST_DIGIT_POSITION) else emptySet()
    val scores = mutableMapOf<Int, Int>()
    for (position in digits.indices) {
        if (position != LAST_DIGIT_POSITION) {
            val candidates = if (position in positions) coldDigits[position] else analysis.appearedDigits[position]
            if (candidates.isEmpty()) return null
            digits[position] = if (position in positions) weightedDigit(candidates, random) { analysis.allTimeCounts[position][it] } else candidates.random(random)
        }
        if (position in positions) {
            val maximum = analysis.allTimeCounts[position].maxOrNull()?.coerceAtLeast(1) ?: 1
            scores[position] = (analysis.allTimeCounts[position][digits[position]].toDouble() / maximum * 100).roundToInt()
        }
    }
    return CandidateSelection(digits.joinToString(""), positions, scores)
}

private fun preferredColdMixLastDigits(analysis: PensionLotteryGeneratorAnalysis): List<Int> = when {
    analysis.softLastDigit -> (0..9).toList()
    analysis.targetZeroScoreCount > 0 && analysis.zeroScoreDigits[LAST_DIGIT_POSITION].isNotEmpty() ->
        analysis.zeroScoreDigits[LAST_DIGIT_POSITION]
    analysis.targetZeroScoreCount == 0 -> analysis.lowestPositiveScoreDigits[LAST_DIGIT_POSITION]
    else -> analysis.appearedDigits[LAST_DIGIT_POSITION]
}

private fun buildPensionControlEntities(
    generationId: String,
    savedAt: LocalDateTime,
    targetRoundNo: Int,
    analysisThroughRound: Int,
    generationConfigHash: String,
    inputDataHash: String,
    analysis: PensionLotteryGeneratorAnalysis,
    excludedNumbers: Set<String>,
    count: Int = PENSION_CONTROL_COUNT,
): List<PensionLotteryGeneratedNumberEntity> {
    val usedNumbers = excludedNumbers.toMutableSet()
    return List(count) { index ->
        var seed: Long
        var random: Random
        var number: String
        do {
            seed = Random.nextLong()
            random = Random(seed)
            number = buildString {
                repeat(6) { append(random.nextInt(10)) }
            }
        } while (!usedNumbers.add(number))
        val digitScores = calculatePensionNumberScores(analysis.latestDraws, number)
        PensionLotteryGeneratedNumberEntity(
            generationId = generationId,
            generationType = "CONTROL_${index + 1}",
            groupNo = if (analysis.generationSnapshot.usesAllGroups) 1 else random.nextInt(1, 6),
            winningNumber = number,
            digitScores = digitScores.joinToString(","),
            totalScore = digitScores.sum(),
            scoreBand = pensionScoreBandLabel(digitScores.sum()),
            duplicateLabel = pensionDuplicateLabel(number),
            coldPositions = "",
            coldPriorityScores = "",
            generatedAt = savedAt,
            savedAt = savedAt,
            targetRoundNo = targetRoundNo,
            analysisThroughRound = analysisThroughRound,
            generationVersion = PENSION_GENERATION_VERSION,
            generationConfigHash = generationConfigHash,
            generationConfigJson = analysis.generationSnapshot.configJson,
            inputDataHash = inputDataHash,
            generationSeed = seed,
            isControl = true,
            isEvaluationTarget = true,
        )
    }
}

private fun pensionInputDataHash(draws: List<PensionLotteryDrawEntity>): String =
    com.habittracker.data.lotto.pensionGenerationInputHash(draws)

private fun String.sha256(): String = MessageDigest.getInstance("SHA-256")
    .digest(toByteArray(Charsets.UTF_8))
    .joinToString("") { byte -> "%02x".format(byte) }

private fun weightedDigit(
    candidates: List<Int>,
    random: Random,
    weight: (Int) -> Int,
): Int {
    val totalWeight = candidates.sumOf { digit -> weight(digit).coerceAtLeast(1) }
    var remaining = random.nextInt(totalWeight)
    candidates.forEach { digit ->
        remaining -= weight(digit).coerceAtLeast(1)
        if (remaining < 0) return digit
    }
    return candidates.last()
}

internal fun pensionComparisonFrequencyWeights(draws: List<PensionLotteryDrawEntity>, strength: Double): Map<PensionLotteryNumberPattern, IntArray> {
    val history = draws.sortedByDescending { it.roundNo }
    val trend = blendPositionScores(buildPositionWeightedScores(history.take(GENERATOR_ANALYSIS_WEEKS)),
        buildPositionWeightedScores(history.take(LONG_TERM_TREND_WEEKS))).last()
    val cumulative = buildPositionDigitCounts(history).last()
    return mapOf(PensionLotteryNumberPattern.APPEARED to IntArray(10) { lastDigitWeight(trend, it, strength) },
        PensionLotteryNumberPattern.COLD_MIX to IntArray(10) { lastDigitWeight(cumulative, it, strength) })
}

private fun buildPositionDigitCounts(draws: List<PensionLotteryDrawEntity>): List<IntArray> {
    val counts = List(6) { IntArray(10) }
    draws.forEach { draw ->
        draw.winningNumber.forEachIndexed { position, digit ->
            counts[position][digit.digitToInt()]++
        }
    }
    return counts
}

private fun buildPositionWeightedScores(draws: List<PensionLotteryDrawEntity>): List<IntArray> {
    val scores = List(6) { IntArray(10) }
    draws.forEachIndexed { index, draw ->
        val weight = draws.size - index
        draw.winningNumber.forEachIndexed { position, digit ->
            scores[position][digit.digitToInt()] += weight
        }
    }
    return scores
}

private fun blendPositionScores(
    recentScores: List<IntArray>,
    longTermScores: List<IntArray>,
): List<IntArray> = recentScores.indices.map { position ->
    val recentTotal = recentScores[position].sum().coerceAtLeast(1)
    val longTermTotal = longTermScores[position].sum().coerceAtLeast(1)
    IntArray(10) { digit ->
        (blendedFrequencyScore(
            recentCount = recentScores[position][digit],
            recentTotal = recentTotal,
            longTermCount = longTermScores[position][digit],
            longTermTotal = longTermTotal,
        ) * TREND_SCORE_SCALE).roundToInt()
    }
}

private fun buildGroupSelectionWeights(
    recentDraws: List<PensionLotteryDrawEntity>,
    longTermDraws: List<PensionLotteryDrawEntity>,
): Map<Int, Int> = (1..5).associateWith { groupNo ->
    val recentFrequency = recentDraws.count { draw -> draw.groupNo == groupNo }.toDouble() /
        recentDraws.size.coerceAtLeast(1)
    val longTermFrequency = longTermDraws.count { draw -> draw.groupNo == groupNo }.toDouble() /
        longTermDraws.size.coerceAtLeast(1)
    val adjustedFrequency = UNIFORM_GROUP_WEIGHT * UNIFORM_GROUP_FREQUENCY +
        RECENT_TREND_WEIGHT * recentFrequency +
        LONG_TERM_GROUP_WEIGHT * longTermFrequency
    (adjustedFrequency * TREND_SCORE_SCALE).roundToInt().coerceAtLeast(1)
}

private fun blendedFrequencyScore(
    recentCount: Int,
    recentTotal: Int,
    longTermCount: Int,
    longTermTotal: Int,
): Double = RECENT_TREND_WEIGHT * recentCount.toDouble() / recentTotal.coerceAtLeast(1) +
    LONG_TERM_TREND_WEIGHT * longTermCount.toDouble() / longTermTotal.coerceAtLeast(1)

private fun weightedGroup(
    candidates: List<Int>,
    weights: Map<Int, Int>,
    random: Random,
): Int {
    val totalWeight = candidates.sumOf { groupNo -> weights[groupNo]?.coerceAtLeast(1) ?: 1 }
    var remaining = random.nextInt(totalWeight)
    candidates.forEach { groupNo ->
        remaining -= weights[groupNo]?.coerceAtLeast(1) ?: 1
        if (remaining < 0) return groupNo
    }
    return candidates.last()
}

private fun differingPositionCount(first: String, second: String): Int =
    first.indices.count { index -> first[index] != second[index] }

private const val GENERATOR_ANALYSIS_WEEKS = 16
private const val LONG_TERM_TREND_WEEKS = 156
private const val RECENT_TREND_WEIGHT = 0.25
private const val LONG_TERM_TREND_WEIGHT = 0.75
private const val UNIFORM_GROUP_WEIGHT = 0.25
private const val LONG_TERM_GROUP_WEIGHT = 0.50
private const val UNIFORM_GROUP_FREQUENCY = 0.20
private const val TREND_SCORE_SCALE = 1_000
private const val MAX_GENERATION_ATTEMPTS = 20_000
private const val MAX_SET_GENERATION_ATTEMPTS = 10
private const val MAX_SET_CANDIDATE_ATTEMPTS = 2_000
private const val LAST_DIGIT_POSITION = 5
private const val GENERATION_CONDITION_CHANGED_MESSAGE =
    "최근 당첨번호 반영으로 번호 생성 적용 조건이 변경되었습니다. 해당 번호를 다시 생성해 주세요."
private const val GENERATION_INPUT_CHANGED_MESSAGE =
    "생성 당시 분석 입력이 없거나 현재 입력과 다릅니다. 해당 번호를 다시 생성해 주세요."
private const val BACKUP_GENERATION_PREFIX = "backup:"
private const val PENSION_CONTROL_COUNT = 4
private const val PENSION_GENERATION_VERSION = "pension-collection-v1"
private val PENSION_GENERATION_CONFIG = """
    {
      "implementationId": "pension-snapshot-v1",
      "recent": $GENERATOR_ANALYSIS_WEEKS, "long": $LONG_TERM_TREND_WEEKS,
      "recentWeight": $RECENT_TREND_WEIGHT, "longWeight": $LONG_TERM_TREND_WEIGHT,
      "types": {"appeared": 2, "coldMix": 2}, "appearedLastDigitCandidateCount": 3,
      "groupWeights": {"uniform": $UNIFORM_GROUP_WEIGHT, "recent": $RECENT_TREND_WEIGHT, "long": $LONG_TERM_GROUP_WEIGHT},
      "trendScoreScale": $TREND_SCORE_SCALE,
      "scoreBandUpperBounds": [50, 70, 90, 110], "scoreBandPolicy": "historical_mode",
      "duplicateTypes": ["tripleOrMore", "twoPairsOrMore", "onePair", "none"], "duplicatePolicy": "blended_mode",
      "coldPositionPolicy": "historical_modal_zero_count_or_1_to_2_lowest_positive_last_position_first",
      "coldDigitWeight": "all_time_position_frequency_min_1", "appearedFrontDigitWeight": "uniform",
      "maxAttempts": $MAX_GENERATION_ATTEMPTS, "maxSetAttempts": $MAX_SET_GENERATION_ATTEMPTS,
      "maxSetCandidateAttempts": $MAX_SET_CANDIDATE_ATTEMPTS,
      "excludePolicy": ["past_winners", "saved_recommendations", "batch_duplicates"],
      "pairMinimumDifferentPositions": 3, "pairDifferentLastDigit": true, "pairDifferentGroup": true,
      "controlCount": $PENSION_CONTROL_COUNT
    }
""".trimIndent()

private fun lastDigitWeight(scores: IntArray, digit: Int, strength: Double): Int =
    if (strength == 1.0) scores[digit] else (scores[digit].coerceAtLeast(1) * strength + scores.map { it.coerceAtLeast(1) }.average() * (1.0 - strength)).roundToInt().coerceAtLeast(1)

internal fun pensionSoftLastDigitConfiguration(approvalHash: String? = null, strength: Double = 1.0): String = org.json.JSONObject(pensionExperimentConfiguration(3, approvalHash))
    .put("implementationId", "pension-soft-last-digit-v1")
    .put("lastDigitPolicy", "all_digits_positive_weight_v1")
    .put("lastDigitImplementationId", "pension-soft-last-digit-v1")
    .put("appearedLastDigitWeight", "recent_0.25_long_0.75_min_1")
    .put("coldLastDigitWeight", "all_time_position_frequency_min_1")
    .put("coldPositionPolicy", "historical_count_selected_last_digit_then_front_positions")
    .put("lastDigitCandidates", org.json.JSONArray((0..9).toList()))
    .apply { if (strength != 1.0) {
        put("lastDigitStrength", strength); put("lastDigitImplementationId", "pension-soft-last-digit-strength-v2")
        put("lastDigitStrengthPolicy", "strength_times_positive_weight_plus_remaining_times_mean_positive_weight")
    } }.toString()

internal fun pensionExperimentConfiguration(
    count: Int,
    approvalHash: String? = null,
    preferDistinctLastDigits: Boolean = true,
): String {
    require(count in 3..4)
    val config = PENSION_GENERATION_CONFIG.replace("\"appearedLastDigitCandidateCount\": 3", "\"appearedLastDigitCandidateCount\": $count")
    if (preferDistinctLastDigits) {
        return org.json.JSONObject(config)
            .put("implementationId", "pension-batch-last-digit-diversity-v1")
            .put("batchLastDigitPolicy", "least_reused_valid_candidate_within_existing_attempt_limit")
            .apply { if (approvalHash != null) put("operatingApprovalHash", approvalHash) }
            .toString()
    }
    return if (approvalHash == null) config else org.json.JSONObject(config).put("operatingApprovalHash", approvalHash).toString()
}

private fun pensionLegacyIndividualConfiguration(batchConfig: String): String = org.json.JSONObject(batchConfig)
    .put("implementationId", "pension-individual-v1")
    .put("types", org.json.JSONObject().put("selection", "one_at_a_time")
        .put("allowed", org.json.JSONArray(listOf("APPEARED", "COLD_MIX"))))
    .put("controlCount", 1)
    .put("comparisonPolicy", "latest_opposite_pattern_in_same_round")
    .put("lastDigitContext", "pending_and_visible_saved_recommendations_in_same_round_except_replaced")
    .toString()

private fun pensionIndividualConfiguration(batchConfig: String): String = org.json.JSONObject(pensionLegacyIndividualConfiguration(batchConfig))
    .put("implementationId", if (org.json.JSONObject(batchConfig).has("lastDigitPolicy")) "pension-individual-soft-last-digit-v3" else "pension-individual-all-groups-v2")
    .put("pairDifferentGroup", false)
    .put("purchaseGroups", org.json.JSONArray((1..5).toList()))
    .put("storedGroupNoMeaning", "compatibility_placeholder_1_not_recommendation")
    .apply { remove("groupWeights") }
    .toString()

internal fun pensionIndividualWeightConfiguration(strength: Double): String = pensionIndividualConfiguration(pensionSoftLastDigitConfiguration(strength = strength))

private const val PENSION_PREVIOUS_PIPELINE = "pension-250-50-1-prize-trial-v4"
internal const val PENSION_PRIZE_PIPELINE = "pension-250-50-1-distinct-suffix-v5"
internal const val PENSION_CASE36_PIPELINE = "pension-250-50-1-mixed-uniform-v6"
internal const val PENSION_CASE557_PIPELINE = "pension-250-50-1-balanced-tail-trend-v7"
internal const val PENSION_CASE55837_PIPELINE = "pension-250-50-1-repeat-quota-tail-wait-v8"
internal const val PENSION_CASE3019875_PIPELINE = "pension-3019875-nearest-20-direct-four-v1"
internal const val PENSION_CASE3019875_SOURCE = "3019875번 · 유사 구간"
internal const val PENSION_CASE3019875_REPLACEMENT = "3019875번 · 개별 재생성"
internal const val PENSION_FOUR_DIGITS_PIPELINE = "pension-78073164-90621369-156236598-180723005-pairs-v1"
internal const val PENSION_CASE18487575_PIPELINE = "pension-18487575-pairs-v1"
internal const val PENSION_CASE6170005370782_PIPELINE = "pension-6170005370782-pairs-v1"

internal enum class PensionPairMethod(val number: String, val pipeline: String) {
    LEGACY("180723005", PENSION_FOUR_DIGITS_PIPELINE),
    CASE_18487575("18487575", PENSION_CASE18487575_PIPELINE),
    CASE_6170005370782("6170005370782", PENSION_CASE6170005370782_PIPELINE);

    val sources = listOf("${number}번 · 1~2세트", "${number}번 · 3~4세트")
    val replacementSource = "${number}번 · 개별 재생성"

    companion object {
        fun fromSource(source: String?) = entries.firstOrNull { source == it.replacementSource || source in it.sources }
        fun fromPipeline(pipeline: String?) = entries.firstOrNull { it.pipeline == pipeline }
    }
}
internal const val PENSION_FIRST_FOUR_SELECTION = "second-set-single-tail-pair-v1"
private const val PENSION_SHORTLIST_SALT = 0x10AF14B51D7180B3L
private const val PENSION_SHORTLIST_SPREAD_POLICY = "pension-shortlist-two-digit-spread-v1"

private fun org.json.JSONObject.applyCase36Policies() = apply {
    put("proposalPolicy", "alternate_type_builder_and_uniform_six_digits")
    put("scoreBandPolicy", "record_actual_band_without_filter")
    put("rankingPolicy", "uniform_shuffle_without_replacement")
    put("shortlistPolicy", "uniform_50_from_250")
    put("finalSelectionPolicy", "uniform_among_eligible_least_used_last_digits")
    put("recentTwoDigitSuffixExclusionCount", 3)
}

private fun org.json.JSONObject.applyCase557Policies() = apply {
    put("proposalPolicy", "cycle_available_last_digits_and_uniform_prefix")
    put("scoreBandPolicy", "record_actual_band_without_filter")
    put("rankingPolicy", "reserve_prefix_extremes_then_uniform_shuffle")
    put("shortlistPolicy", "per_last_digit_min_max_three_digit_prefix")
    put("finalSelectionPolicy", "least_used_last_digits_weighted_by_26_vs_52_change")
    put("recentTwoDigitSuffixExclusionCount", 3)
    put("duplicatePolicy", "record_actual_type_without_filter")
    put("coldPositionPolicy", "display_observed_zero_scores")
}

private fun org.json.JSONObject.applyCase55837Policies() = apply {
    put("proposalPolicy", "uniform_six_digits_by_repeat_shape_quota_156_plus_13")
    put("scoreBandPolicy", "record_actual_band_without_filter")
    put("rankingPolicy", "cycle_last_digits_after_distinct_two_digit_prefixes")
    put("shortlistPolicy", "per_last_digit_two_digit_prefix_spread")
    put("finalSelectionPolicy", "least_used_last_digits_weighted_by_wait_then_78_draw_suffix_frequency")
    put("recentTwoDigitSuffixExclusionCount", 3)
    put("duplicatePolicy", "historical_repeat_shape_quota_and_record_actual_type")
    put("coldPositionPolicy", "display_observed_zero_scores")
}

private fun PensionLotteryGeneratorAnalysis.withCandidatePipeline(id: String = PENSION_PRIZE_PIPELINE, roundPool: Boolean = false,
    spreadShortlist: Boolean = roundPool): PensionLotteryGeneratorAnalysis = copy(
    generationSnapshot = generationSnapshot.copy(configJson = org.json.JSONObject(generationSnapshot.configJson)
        .put("candidatePipeline", true).put("candidatePipelineId", id)
        .put("rankingPolicy", if (lastDigitStrength == 0.5) "total_historical_score" else "last_digit_weight")
        .put("candidatePoolPerType", 250).put("finalistsPerType", 50)
        .apply {
            if (roundPool) put("roundPool", LotteryCandidateArchive.PENSION_ROUND_POOL)
            if (id == PENSION_CASE55837_PIPELINE) applyCase55837Policies()
            else if (id == PENSION_CASE557_PIPELINE) applyCase557Policies()
            else if (id == PENSION_CASE36_PIPELINE) applyCase36Policies()
            else if (spreadShortlist) put("shortlistPolicy", PENSION_SHORTLIST_SPREAD_POLICY)
        }.toString()))

internal fun PensionLotteryGenerationSnapshot.forFourDigits(
    method: PensionPairMethod,
    replacement: Boolean = false,
): PensionLotteryGenerationSnapshot = copy(
    configJson = org.json.JSONObject(pensionIndividualConfiguration("{}")).apply {
        remove("comparisonPolicy")
        remove("lastDigitContext")
        put("types", "alternating_storage_slots_only")
        put("candidatePipeline", true)
        put("candidatePipelineId", method.pipeline)
        if (replacement) put("replacementPolicy", "keep-last-four-v1")
        else put("firstFourSelectionPolicy", method.pipeline)
        put("roundPool", LotteryCandidateArchive.PENSION_ROUND_POOL)
        if (method == PensionPairMethod.CASE_18487575 || method == PensionPairMethod.CASE_6170005370782) {
            val basePolicy = "a_18296151_1165500_7769126_149329_18487575"
            put("proposalPolicy", if (method == PensionPairMethod.CASE_6170005370782 && !replacement)
                "${basePolicy}_6170005370782" else basePolicy)
            put("prefixRepair", "keep_suffix4_step37")
        } else put("proposalPolicy", "nearest_20_prefix_45_percent")
        put("batchLastDigitPolicy", "distinct_ascending_two_at_a_time")
        put("scoreBandPolicy", "record_actual_band_without_filter")
        put("duplicatePolicy", "record_actual_type_without_filter")
    }.toString(),
)

internal fun PensionLotteryGenerationSnapshot.forCase3019875(replacement: Boolean = false): PensionLotteryGenerationSnapshot = copy(
    configJson = org.json.JSONObject(pensionIndividualConfiguration("{}")).apply {
        remove("comparisonPolicy")
        remove("lastDigitContext")
        put("types", "alternating_storage_slots_only")
        put("candidatePipeline", true)
        put("candidatePipelineId", PENSION_CASE3019875_PIPELINE)
        if (replacement) put("replacementPolicy", "fixed-neighbors-v1")
        else put("firstFourSelectionPolicy", PENSION_CASE3019875_PIPELINE)
        put("roundPool", LotteryCandidateArchive.PENSION_ROUND_POOL)
        put("proposalPolicy", "nearest_two_draw_hamming_20_successors_rank_weighted_add_one")
        put("batchLastDigitPolicy", "only_slots_2_3_share_last_digit_distinct_suffixes")
        put("positionTrustPercent", org.json.JSONArray(listOf(45, 45, 45, 45, 90, 90)))
        put("scoreBandPolicy", "record_actual_band_without_filter")
        put("duplicatePolicy", "record_actual_type_without_filter")
    }.toString(),
)

private fun PensionLotteryGeneratorAnalysis.withFirstFourSelection(): PensionLotteryGeneratorAnalysis = copy(
    generationSnapshot = generationSnapshot.copy(configJson = org.json.JSONObject(generationSnapshot.configJson)
        .put("firstFourSelectionPolicy", PENSION_FIRST_FOUR_SELECTION).toString()))

internal enum class PensionBatchComparisonMode { REUSE_SHORTLIST, SPREAD_SUFFIXES, ALLOW_UNSEEN_TENS }
internal data class PensionComparisonBatch(val games: List<String>, val shortlists: List<List<String>>)

internal fun generatePensionComparisonBatch(draws: List<PensionLotteryDrawEntity>, seed: Long, strength: Double,
    patternModel: com.habittracker.data.lotto.LotteryPatternModel, checkActive: () -> Unit,
    mode: PensionBatchComparisonMode, observeShortlist: (List<String>, List<String>) -> Unit): PensionComparisonBatch {
    val analysis = requireNotNull(buildGeneratorAnalysis(draws, 3, softLastDigit = true, lastDigitStrength = strength))
        .forIndividualGeneration().withCandidatePipeline().withPatternModel(patternModel)
    val appearedAnalysis = if (mode == PensionBatchComparisonMode.ALLOW_UNSEEN_TENS) {
        analysis.copy(appearedDigits = analysis.appearedDigits.mapIndexed { position, digits ->
            if (position == LAST_DIGIT_POSITION - 1) (0..9).toList() else digits
        })
    } else analysis
    val fixed = linkedMapOf<PensionLotteryNumberPattern, List<PensionLotteryGeneratedNumber>>()
    val shortlists = mutableListOf<List<String>>()
    val shown = mutableListOf<PensionLotteryGeneratedNumber>()
    val seeds = Random(seed)
    for (type in PensionLotteryGenerationType.entries) {
        checkActive()
        val cached = fixed[type.pattern]
        val selected = generateCandidate(if (type.pattern == PensionLotteryNumberPattern.APPEARED) appearedAnalysis else analysis, type,
            comparisonNumber = shown.lastOrNull { it.type.pattern != type.pattern }?.winningNumber,
            excludedWinningNumbers = shown.map { it.winningNumber }.toSet(), otherNumbers = shown,
            generationSeed = seeds.nextLong(), trace = PensionGenerationTrace(checkActive), fixedShortlist = cached,
            spreadSuffixes = mode == PensionBatchComparisonMode.SPREAD_SUFFIXES,
            captureShortlist = if (cached == null) { pool, games ->
                if (mode == PensionBatchComparisonMode.REUSE_SHORTLIST) fixed[type.pattern] = games
                val numbers = games.map { it.winningNumber }
                shortlists += numbers
                observeShortlist(pool.map { it.winningNumber }, numbers)
            } else null)
        shown += requireNotNull(selected) { "${draws.first().roundNo + 1}회 ${type.label} $mode 비교에서 4번호를 완성할 수 없습니다." }
    }
    return PensionComparisonBatch(shown.map { it.winningNumber }, shortlists)
}

internal fun generateTrackedPension(draws: List<PensionLotteryDrawEntity>, seed: Long, strength: Double,
    checkActive: () -> Unit = {},
    patternModel: com.habittracker.data.lotto.LotteryPatternModel = com.habittracker.data.lotto.LotteryPatternModel(),
    record: (Map<String, Any?>) -> Unit): List<PensionLotteryGeneratedNumber> {
    val base = requireNotNull(buildGeneratorAnalysis(draws, 3, softLastDigit = true, lastDigitStrength = strength)).forIndividualGeneration()
    fun batch(pipeline: String, capture: ((Map<String, Any?>) -> Unit)?): List<PensionLotteryGeneratedNumber>? {
        val analysis = base.withCandidatePipeline(pipeline).withPatternModel(patternModel)
        val selected = mutableListOf<PensionLotteryGeneratedNumber>()
        val random = Random(seed)
        for (type in PensionLotteryGenerationType.entries) {
            val ticket = generateCandidate(analysis, type,
                comparisonNumber = selected.lastOrNull { it.type.pattern != type.pattern }?.winningNumber,
                excludedWinningNumbers = selected.map { it.winningNumber }.toSet(), otherNumbers = selected,
                generationSeed = random.nextLong(), trace = PensionGenerationTrace(checkActive), recordPool = capture)
            if (ticket == null) {
                Log.w("PensionGenerator", "phase=tracked-batch type=$type pipeline=$pipeline seed=$seed eligible selection unavailable")
                return null
            }
            selected += ticket
        }
        return selected
    }
    val stages = mutableListOf<Map<String, Any?>>()
    val selected = requireNotNull(batch(PENSION_PRIZE_PIPELINE) { stages += it }) { "서로 다른 끝 두 자리의 연금 4번호 확보 실패: seed=$seed" }
    val changed = stages.any { it["previousSelection"] != (it["selected"] as List<*>).single() }
    val previous = if (changed) batch(PENSION_PREVIOUS_PIPELINE, null) else selected
    val previousNumbers = previous?.map { it.winningNumber }
    val wins = selected.map { it.winningNumber.takeLast(2) }.distinct().size
    check(wins == 4) { "연금 최종 4번호의 끝 두 자리 중복: seed=$seed" }
    val comparison = mapOf("policy" to PENSION_PRIZE_PIPELINE, "total" to 100,
        "before" to previousNumbers?.distinctBy { it.takeLast(2) }?.size, "after" to wins, "previousNumbers" to previousNumbers)
    stages.forEachIndexed { index, stage ->
        record(if (index == stages.lastIndex) stage + ("batchCoverage" to comparison) else stage)
    }
    return selected
}

private fun PensionLotteryGeneratorAnalysis.forIndividualGeneration(): PensionLotteryGeneratorAnalysis = copy(
    generationSnapshot = generationSnapshot.copy(configJson = pensionIndividualConfiguration(generationSnapshot.configJson)),
)

private fun PensionLotteryGeneratorAnalysis.withPatternModel(model: com.habittracker.data.lotto.LotteryPatternModel): PensionLotteryGeneratorAnalysis =
    if (model.throughRound == 0) this else copy(generationSnapshot = generationSnapshot.copy(
        configJson = org.json.JSONObject(generationSnapshot.configJson).put("patternModel", org.json.JSONObject(model.json()))
            .apply {
                if (model.pensionAlternateRanking && !generationSnapshot.usesCase36 &&
                    !generationSnapshot.usesCase557 && !generationSnapshot.usesCase55837) {
                    put("rankingPolicy", if (lastDigitStrength == 0.5) "last_digit_weight" else "total_historical_score")
                }
            }.toString()))

private fun PensionLotteryGeneratorAnalysis.patternModel(): com.habittracker.data.lotto.LotteryPatternModel {
    val config = org.json.JSONObject(generationSnapshot.configJson)
    return if (!config.has("patternModel")) com.habittracker.data.lotto.LotteryPatternModel() else
        com.habittracker.data.lotto.LotteryPatternModel.from(com.habittracker.data.lotto.LottoDesignRecordJson.decode(
            config.getJSONObject("patternModel").toString().toByteArray(), requireCanonical = false))
}

private fun PensionLotteryGeneratorAnalysis.withAdaptiveHash(hash: String?, policy: String = com.habittracker.data.lotto.LotteryAdaptiveSettings.POLICY): PensionLotteryGeneratorAnalysis =
    if (hash == null) this else copy(generationSnapshot = generationSnapshot.copy(configJson = org.json.JSONObject(generationSnapshot.configJson)
        .put("adaptivePolicy", policy).put("adaptiveRecordHash", hash).toString()))

internal class PensionGenerationTrace(private val checkActive: () -> Unit = {}) {
    var attempts: Long = 0
        private set
    private val reached = linkedMapOf<String, Long>()
    private val passed = linkedMapOf<String, Long>()
    fun attempt() { checkActive(); attempts++ }
    fun filter(name: String, accepted: Boolean): Boolean {
        reached[name] = reached.getOrDefault(name, 0) + 1
        if (accepted) passed[name] = passed.getOrDefault(name, 0) + 1
        return accepted
    }
    fun snapshot(): Map<String, Any?> = mapOf("attempts" to attempts, "filters" to reached.mapValues { (name, total) ->
        mapOf("reached" to total, "passed" to passed.getOrDefault(name, 0), "conditionalPassRate" to passed.getOrDefault(name, 0).toDouble() / total)
    }, "allFiltersPassRate" to if (attempts == 0L) null else passed.getOrDefault("group", 0).toDouble() / attempts)
}

private fun pensionFilter(trace: PensionGenerationTrace?, name: String, accepted: Boolean): Boolean =
    trace?.filter(name, accepted) ?: accepted

internal fun generatePensionExperimentBatch(
    draws: List<PensionLotteryDrawEntity>, count: Int, seed: Long, exclusions: Set<String>, trace: PensionGenerationTrace,
    softLastDigit: Boolean = false,
    lastDigitStrength: Double = 1.0,
    individualGeneration: Boolean = false,
): List<PensionLotteryGeneratedNumber> {
    val analysis = requireNotNull(buildGeneratorAnalysis(draws, count, softLastDigit = softLastDigit, lastDigitStrength = lastDigitStrength)) { "연금 생성 입력은 직전 회차까지 최소 17회가 필요합니다." }
    if (individualGeneration) {
        val selected = mutableListOf<PensionLotteryGeneratedNumber>()
        val random = Random(seed)
        val individual = analysis.forIndividualGeneration()
        for (type in PensionLotteryGenerationType.entries) {
            val opposite = selected.lastOrNull { it.type.pattern != type.pattern }
            selected += requireNotNull(generateCandidate(individual, type, comparisonNumber = opposite?.winningNumber,
                excludedWinningNumbers = exclusions + selected.map { it.winningNumber }, otherNumbers = selected,
                generationSeed = random.nextLong(), trace = trace)) { "연금 개별 생성 비교 실패: type=$type seed=$seed" }
        }
        return selected
    }
    return requireNotNull(generateCandidateSet(analysis, exclusions, Random(seed), trace)) {
        "필수 조건을 만족하는 전체 4개 배치를 찾지 못했습니다. 후보 시도=${trace.attempts}"
    }
}

internal suspend fun generatePensionOperatingBatch(
    store: com.habittracker.data.lotto.PensionExperimentStore,
    draws: List<PensionLotteryDrawEntity>, exclusions: Set<String>, random: Random = Random.Default,
): List<PensionLotteryGeneratedNumber> {
    val setting = store.setting()
    return withContext(Dispatchers.Default) {
        val context = kotlinx.coroutines.currentCoroutineContext()
        val analysis = requireNotNull(buildGeneratorAnalysis(draws, setting.count, setting.approvalHash)) { "번호 생성을 위해 당첨번호가 17회 이상 필요합니다." }
        requireNotNull(generateCandidateSet(analysis, exclusions, random, PensionGenerationTrace { context.ensureActive() })) {
            "현재 적용 조건을 모두 만족하는 네 번호를 찾지 못했습니다."
        }
    }
}
