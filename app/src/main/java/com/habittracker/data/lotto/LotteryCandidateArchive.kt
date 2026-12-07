package com.habittracker.data.lotto

import android.content.Context
import com.habittracker.ui.lotto.PENSION_CASE36_PIPELINE
import com.habittracker.ui.lotto.PENSION_CASE557_PIPELINE
import com.habittracker.ui.lotto.PENSION_CASE55837_PIPELINE
import com.habittracker.ui.lotto.generateTrackedPension
import com.habittracker.ui.lotto.PensionLotteryGeneratedNumber
import com.habittracker.ui.lotto.PensionLotteryGenerationSnapshot
import com.habittracker.ui.lotto.PensionLotteryGenerationType
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.withContext
import java.io.ByteArrayOutputStream
import java.io.File
import java.time.Instant
import java.time.LocalDateTime
import java.util.UUID
import java.util.zip.GZIPInputStream
import java.util.zip.GZIPOutputStream
import kotlin.random.Random

/** 후보는 추첨 결과를 받기 전에 고정한다. 단계는 원본 후보의 인덱스만 참조한다. */
internal class LotteryCandidateArchive(context: Context, private val now: () -> LocalDateTime = ::lotteryEvaluationNow) {
    private val app = context.applicationContext
    private val root = File(app.filesDir.canonicalFile, "lottery-candidates")
    private val patterns = LotteryPatternEvolution(app)
    private val adaptive = LotteryAdaptiveSettings(app)
    private val upperPrizeBuild by lazy {
        val sourceFiles = listOf("data/lotto/UpperPrizeComparison", "data/lotto/LotteryCandidateArchive",
            "data/lotto/LotteryPrizeDiagnostics", "data/lotto/LottoNumberGenerator", "ui/lotto/PensionLotteryGeneratorViewModel")
        val sources = sourceFiles.associateWith { name ->
            app.assets.open("lottery-experiment-source/app/src/main/java/com/habittracker/$name.kt").use {
                LottoDesignRecordJson.hash(it.readBytes())
            }
        }
        mapOf("apkHash" to LottoDesignRecordJson.hash(File(app.applicationInfo.sourceDir).readBytes()),
            "sourceHashes" to sources)
    }
    private val historyIndexes = mutableMapOf<LotteryProduct, HistoryIndex>()

    internal class HistoryIndex(val sources: Map<Int, List<File>>, private val records: Map<Int, List<File>>,
        val stamp: Triple<Long, Long, Long>? = null) {
        val slotStudies = records.mapValues { (_, files) -> LastSlotStudy.entries.filter { study ->
            files.any { it.name.endsWith(study.suffix) || it.name.endsWith(study.proofSuffix) }
        } }.filterValues { it.isNotEmpty() }
        val rounds = (sources.keys + slotStudies.keys).sortedDescending()
        fun sourceKey(round: Int): String = records[round].orEmpty().joinToString("\n") {
            "${it.parentFile?.name}/${it.name}:${it.length()}:${it.lastModified()}"
        }
    }

    private enum class DrawStudy(stem: String, val label: String, val policy: String) {
        LOTTO_FOUR("disjoint-five", "분산형 4방식", MiddleFrequencyGapComparison.DISJOINT_POLICY),
        LOTTO_RANK_BANDS("lotto-four-rank-bands", "균형형 점수 구간별 압축", UpperPrizeComparison.LOTTO_POLICY),
        PENSION_TENS("pension-appeared-tens", "출현형 십의 자리 완화", UpperPrizeComparison.PENSION_POLICY),
        PENSION_FREQUENCY("pension-frequency-50", "연금 끝 한 자리 빈도", PensionShortlistComparison.POLICY),
        PENSION_REUSE("pension-reused-four", "연금 4번호 재사용", PensionShortlistComparison.REUSE_POLICY),
        PENSION_SPREAD("pension-spread-50", "연금 끝 두 자리 중복 완화", PensionShortlistComparison.SPREAD_POLICY);

        val fileSuffix = ".$stem.gz"
        val proofSuffix = ".$stem.confirmed.gz"
        val upperPrize get() = this == LOTTO_RANK_BANDS || this == PENSION_TENS
    }

    @Synchronized
    fun historyIndex(product: LotteryProduct): HistoryIndex {
        val directory = File(root, product.name)
        if (!directory.exists()) {
            historyIndexes.remove(product)
            return HistoryIndex(emptyMap(), emptyMap())
        }
        require(directory.isDirectory && directory.canonicalFile == directory.absoluteFile)
        val stamp = Triple(directory.lastModified(), userFolder(product).lastModified(), archiveWrites.get())
        historyIndexes[product]?.takeIf { it.stamp == stamp }?.let { return it }
        val automatic = requireNotNull(directory.listFiles()).asList()
        val direct = userFiles(product)
        val sources = buildSet<File> {
            for (file in automatic) {
                val name = file.name.removeSuffix(".started.gz")
                if (name.removeSuffix(".json.gz").toIntOrNull() != null && name.endsWith(".json.gz")) add(File(directory, name))
            }
            for (file in direct) {
                if (file.name.matches(USER_RECORD_NAME)) add(file)
                else if (file.name.endsWith(".committed.gz")) {
                    val name = file.name.removeSuffix(".committed.gz") + ".json.gz"
                    if (name.matches(USER_RECORD_NAME)) add(File(file.parentFile, name))
                }
            }
        }.groupBy { it.name.substringBefore('.').substringBefore('-').toInt() }
        val records = (automatic + direct)
            .filter { it.name.endsWith(".json.gz") || it.name.endsWith(".started.gz") ||
                it.name.endsWith(".committed.gz") || it.name.endsWith(".evaluation.gz") ||
                LastSlotStudy.entries.any { study -> it.name.endsWith(study.suffix) || it.name.endsWith(study.proofSuffix) } ||
                product == LotteryProduct.PENSION_720 && (it.name.endsWith(DrawStudy.PENSION_TENS.fileSuffix) ||
                    it.name.endsWith(DrawStudy.PENSION_TENS.proofSuffix)) }
            .sortedBy { it.path }.groupBy { it.name.substringBefore('.').substringBefore('-').toIntOrNull() }
            .filterKeys { it != null }.mapKeys { requireNotNull(it.key) }
        return HistoryIndex(sources, records, stamp).also { historyIndexes[product] = it }
    }

    suspend fun historyRound(input: LotteryResearchInput, round: Int, index: HistoryIndex, strict: Boolean = false): CandidateRoundResult {
        val directory = File(root, input.product.name)
        currentCoroutineContext().ensureActive()
        var latestPool: CandidatePoolResult? = null
        var latestCompletion: LocalDateTime? = null
        val lottoPools = mutableMapOf<String, CandidatePoolResult>()
        val lottoCompletions = mutableMapOf<String, LocalDateTime>()
        val notes = linkedSetOf<String>()
        var middleGapReport: String? = null
        val lottoBatches = mutableListOf<LottoGapBatchComparison>()
        val files = index.sources[round].orEmpty()
        val isLotto = input.product == LotteryProduct.LOTTO_645
        val lottoDraw = if (isLotto) input.lotto.firstOrNull { it.roundNo == round } else null
        val bonus = if (input.product == LotteryProduct.PENSION_720)
            input.pension.firstOrNull { it.roundNo == round }?.bonusNumber != null else true
        if (files.isEmpty()) notes += "후보 기록 없음"
        val hash = if (files.isNotEmpty() && (lottoDraw != null || input.pension.any { it.roundNo == round }))
            LottoDesignRecordJson.hash(input.through(round).generationJson()) else null
        for (source in files.sortedWith(compareBy<File> { it.parentFile == directory }.thenBy { it.name })) {
            currentCoroutineContext().ensureActive()
            val user = source.parentFile != directory
            val hasDirect = !user && latestPool?.direct == true
            val id = source.name.removeSuffix(".json.gz")
            val committed = File(source.parentFile, "$id.committed.gz")
            try {
                if (!source.isFile || user && !committed.isFile) { notes += "생성 기록 미완료"; continue }
                if (hash == null) {
                    notes += CANDIDATE_DRAW_PENDING
                    if (!isLotto && user) continue
                }
                val evaluation = if (hash == null) null else listOf(EVALUATION_SUFFIX, "-batch-v5.evaluation.gz")
                    .map { File(source.parentFile, "$id-$hash$it") }.firstOrNull { it.isFile }
                val assessment = evaluation?.takeIf { isLotto || !user }?.let(::read)?.also {
                    require(it["targetDataHash"] == hash && LottoDesignRecordJson.integer(it["round"]) == round &&
                        (!user || it["userRunId"] == id))
                }
                if (!user && assessment?.get("preDraw") == true) middleGapReport = listOfNotNull(middleGapDescription(assessment, input.product),
                    PensionShortlistComparison.description(assessment), PensionShortlistComparison.batchDescription(assessment),
                    PensionShortlistComparison.spreadDescription(assessment), UpperPrizeComparison.description(assessment))
                    .takeIf { it.isNotEmpty() }?.joinToString("\n")
                if (hasDirect && !isLotto) continue
                // 연금 평가 파일의 등위 합계에는 묶음 간 중복을 판별할 6자리 번호가 없다.
                val evaluated = isLotto && assessment != null
                val record = if (evaluated) requireNotNull(assessment) else if (user) requireNotNull(readUserRecord(source)) else read(source)
                if (record["preDraw"] != true) { notes += "추첨 후 기록 제외"; continue }
                val completion = if (user) {
                    val proof = if (evaluated) read(committed) else record
                    require(proof["preDraw"] == true) { "${round}회 사전 생성 완료 기록이 일치하지 않습니다." }
                    LocalDateTime.parse(LottoDesignRecordJson.string(proof.getValue("completedAt")))
                } else null
                if (!evaluated) {
                    require(record["product"] == input.product.name && LottoDesignRecordJson.integer(record["target"]) == round)
                    if (!generationInputMatches(record, input, round)) { notes += "생성 입력 정정 · 확인 보류"; continue }
                }
                if (isLotto) lottoBatches += lottoGapBatches(record, user, evaluated, lottoDraw)
                if (!isLotto && hash == null) {
                    middleGapReport = if (confirmedComparison(DrawStudy.PENSION_TENS, input.product, round, record) != null)
                        "기존 방식·십의 자리 제한 완화·무작위 각 4번호 사전 등록 완료\n추첨 후 일반 5등 이상(끝 세 자리 이상 일치) 결과를 비교합니다."
                    else "이 회차에는 일반 5등 이상 비교가 사전 등록되지 않았습니다."
                }
                if (!isLotto && (hash == null || hasDirect || completion != null && latestCompletion?.isAfter(completion) == true)) continue
                if (isLotto && !user && lottoCompletions.keys.containsAll(lottoCandidateStrategyLabels.keys)) continue
                val found = withContext(Dispatchers.Default) {
                    candidatePoolResults(record, input, round, evaluated)
                }
                if (found.isEmpty()) notes += "해당 후보 규모의 기록 없음"
                for (pool in found) {
                    val strategy = pool.lottoStrategy
                    if (strategy == null) {
                        if (isLotto && hash == null) {
                            notes += "후보 생성 방식 확인 불가"
                            continue
                        }
                        if (latestCompletion != null && (completion == null || latestCompletion.isAfter(completion))) continue
                        latestPool = pool
                        latestCompletion = completion
                    } else {
                        val previous = lottoCompletions[strategy]
                        if (previous != null && (completion == null || previous.isAfter(completion))) continue
                        lottoPools[strategy] = pool
                        if (completion != null) lottoCompletions[strategy] = completion
                    }
                }
            } catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
            catch (error: Exception) {
                android.util.Log.e("LotteryCandidates", "product=${input.product} round=$round run=$id phase=history", error)
                if (strict) throw IllegalStateException("${round}회 후보 기록을 읽지 못했습니다.", error)
                notes += CANDIDATE_RECORD_READ_ERROR
            }
        }
        val directStrategies = lottoBatches.filter { it.generatedAt != null }.map { it.strategy }.toSet()
        val slotStudies = buildMap {
            for (study in index.slotStudies[round].orEmpty()) try {
                lastSlotResult(study, input, round, notes)?.let { put(study, it) }
            } catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
            catch (error: Exception) {
                android.util.Log.e("LotteryCandidates", "product=${input.product} round=$round study=$study phase=last-slot-history", error)
                if (strict) throw IllegalStateException("${round}회 ${study.title} 기록을 읽지 못했습니다.", error)
                notes += CANDIDATE_RECORD_READ_ERROR
            }
        }
        return CandidateRoundResult(round, listOfNotNull(latestPool).roundTotals(), notes.toList(), bonus, middleGapReport,
            lottoBatches.filter { it.generatedAt != null || it.strategy !in directStrategies }
                .sortedWith(compareBy<LottoGapBatchComparison> { it.strategy }.thenBy { it.generatedAt }),
            pensionRankedWinners = latestPool?.takeUnless { isLotto }?.pensionSets?.filter { it.ranked }
                ?.flatMap { hit -> hit.grades.map { grade -> grade to hit.number } }
                ?.groupBy({ it.first }, { it.second }), slotStudies = slotStudies,
            lottoPools = lottoPools.mapValues { (_, pool) -> if (lottoDraw == null) null else listOf(pool).roundTotals() },
            lottoRangeStudies = lottoPools.mapNotNull { (strategy, pool) -> pool.rangeStudy?.let { strategy to it } }.toMap(),
            lottoFrequencyPools = lottoPools.mapNotNull { (strategy, pool) -> pool.frequencyPool?.let { strategy to it } }.toMap())
    }

    fun summary(product: LotteryProduct, input: LotteryResearchInput? = null): String? {
        val directory = File(root, product.name)
        if (!directory.exists()) return null
        val evaluated = requireNotNull(directory.listFiles()).filter { it.name.endsWith(".evaluation.gz") }
        val automatic = if (product == LotteryProduct.PENSION_720 && input != null) {
            val drawn = input.rounds().toSet()
            val byRound = evaluated.groupBy { it.name.substringBefore('-').toIntOrNull() }
            byRound.keys.filterNotNull().filter { it in drawn }.sortedDescending().firstNotNullOfOrNull { round ->
                val hash = LottoDesignRecordJson.hash(input.through(round).generationJson())
                byRound.getValue(round).filter { it.name.startsWith("$round-$hash-") }.maxByOrNull { it.lastModified() }
            }
        } else evaluated.maxByOrNull { it.lastModified() }
        val userSummary = synchronized(userRecordsGate) {
            val folder = File(directory, "user")
            folder.listFiles()?.filter { it.name.endsWith(".evaluation.gz") }?.maxByOrNull { it.lastModified() }
                ?.let { summarize(read(it), product, "직접 생성 후보") }
        }
        val batches = input?.takeIf { it.product == product }?.let { batchSummary(directory, it) }
        val waiting = if (product == LotteryProduct.PENSION_720) input?.rounds()?.maxOrNull()?.plus(1)?.takeIf {
            File(directory, "$it${DrawStudy.PENSION_FREQUENCY.proofSuffix}").isFile
        }?.let { "${it}회 연금 끝 한 자리 빈도 비교 · 네 유형의 세 목록 저장 완료, 추첨 결과 대기" } else null
        return listOfNotNull(batches, waiting, automatic?.let { summarize(read(it), product, "자동 비교 후보") }, userSummary)
            .takeIf { it.isNotEmpty() }?.joinToString("\n\n")
    }

    private fun batchSummary(directory: File, input: LotteryResearchInput): String? {
        val lotto = input.product == LotteryProduct.LOTTO_645
        val studies = if (lotto) mapOf(DrawStudy.LOTTO_FOUR to "fourWayResult", DrawStudy.LOTTO_RANK_BANDS to "upperPrizeResult")
            else mapOf(DrawStudy.PENSION_REUSE to "pensionReuseResult", DrawStudy.PENSION_SPREAD to "pensionSpreadResult",
                DrawStudy.PENSION_TENS to "upperPrizeResult")
        val files = requireNotNull(directory.listFiles())
        val registered = studies.keys.associateWith { study -> files.mapNotNull {
            if (it.name.endsWith(study.proofSuffix)) it.name.removeSuffix(study.proofSuffix).toIntOrNull() else null
        }.toSortedSet() }
        val drawn = input.rounds().toSet()
        val studyHits = studies.keys.associateWith { mutableListOf<Map<String, Any?>>() }
        val coverageByRound = mutableMapOf<Int, Map<String, Any?>>()
        for (round in registered.values.flatten().toSortedSet().filter { it in drawn }) {
            val dataHash = LottoDesignRecordJson.hash(input.through(round).generationJson())
            val file = File(directory, "$round-$dataHash$EVALUATION_SUFFIX")
            if (!file.exists()) continue
            val result = read(file)
            for ((study, key) in studies) {
                if (round !in registered.getValue(study)) continue
                val comparison = result[key]?.let(LottoDesignRecordJson::objectValue) ?: continue
                require(result["preDraw"] == true && result["targetDataHash"] == dataHash &&
                    LottoDesignRecordJson.integer(result["round"]) == round && comparison["policy"] == study.policy &&
                    comparison["registrationHash"] == read(File(directory, "$round${study.proofSuffix}"))["registrationHash"])
                studyHits.getValue(study).add(LottoDesignRecordJson.objectValue(comparison.getValue("hits")))
                if (study == DrawStudy.PENSION_REUSE) comparison["suffixCoverage"]?.let { coverageByRound[round] = LottoDesignRecordJson.objectValue(it) }
            }
        }
        return registered.filterValues { it.isNotEmpty() }.map { (study, rounds) ->
            val hits = studyHits.getValue(study)
            fun count(key: String) = hits.count { it.getValue(key) as Boolean }
            val waiting = rounds.filter { it !in drawn }
            val held = rounds.size - hits.size - waiting.size
            buildString {
                if (study.upperPrize) {
                    val target = if (lotto) "최종 5게임 4등 이상" else "최종 4번호 일반 5등 이상"
                    append("${study.label} · $target 적중 회차 / 비교 ${hits.size}회")
                    if (hits.isNotEmpty()) append("\n" + UpperPrizeComparison.arms.entries.joinToString(" · ") { (key, label) -> "$label ${count(key)}회" })
                } else if (study == DrawStudy.PENSION_SPREAD) {
                    append("끝 두 자리 중복 완화 · 비교 ${hits.size}회 (기존 / 중복 완화)")
                    if (hits.isNotEmpty()) {
                        append("\n같은 후보의 50개 적중 · ${count("existing50")}회 / ${count("fixedSpread50")}회")
                        append("\n순차 생성의 50개 적중 · ${count("existing50")}회 / ${count("spread50")}회")
                        append("\n최종 4번호 일반 6등 이상 · ${count("existing4")}회 / ${count("spread4")}회")
                    }
                } else {
                    append(if (lotto) "분산형 최종 5게임 · 5등 이상 적중" else "연금 최종 4번호 · 일반 6등 이상 적중")
                    append(" / 비교 ${hits.size}회")
                    val arms = if (lotto) MiddleFrequencyGapComparison.comparisonArms else PensionShortlistComparison.batchArms
                    if (hits.isNotEmpty()) append("\n" + arms.entries.joinToString(" · ") { (key, label) -> "$label ${count(key)}회" })
                    PensionShortlistComparison.coverageSummary(coverageByRound)?.let {
                        append("\n${PensionShortlistComparison.coverageDescription(it)}")
                    }
                }
                if (waiting.isNotEmpty()) append("\n${waiting.joinToString()}회 추첨 결과 대기")
                if (held > 0) append("\n결과 확인·입력 정정으로 비교 대기 ${held}회")
            }
        }.takeIf { it.isNotEmpty() }?.joinToString("\n\n")
    }

    private fun summarize(result: Map<String, Any?>, product: LotteryProduct, label: String): String {
        val models = LottoDesignRecordJson.objectValue(result.getValue("models"))
        val candidate = LottoDesignRecordJson.objectValue(models["user"] ?: models["patternCandidate"] ?:
            models["patternDiversifiedCandidate"] ?: models.getValue("candidate"))
        val stages = LottoDesignRecordJson.list(candidate.getValue("stages")).map(LottoDesignRecordJson::objectValue)
        fun hits(key: String) = stages.sumOf { stage ->
            val counts = LottoDesignRecordJson.list(LottoDesignRecordJson.objectValue(stage.getValue(key)).getValue("matchCounts")).map(LottoDesignRecordJson::integer)
            counts.drop(if (product == LotteryProduct.LOTTO_645) 3 else 2).sum()
        }
        val diagnostics = stages.mapNotNull { it["diagnostics"]?.let(LottoDesignRecordJson::objectValue) }
        val rankingBasis = stages.singleOrNull()?.get("prizes")?.let(LottoDesignRecordJson::objectValue)?.get("rankingBasis")
        val compressionLabel = when (rankingBasis) {
            PENSION_UNIFORM_SHUFFLE -> "균등 압축"
            PENSION_LAST_DIGIT_PREFIX_EXTREMES, PENSION_LAST_DIGIT_PREFIX_SPREAD -> "압축"
            else -> "순위"
        }
        val lost = diagnostics.sumOf { LottoDesignRecordJson.integer(it.getValue("rankingLostHits")) }
        val examples = diagnostics.flatMap { LottoDesignRecordJson.list(it.getValue("examples")) }
            .take(3).joinToString("\n") { raw ->
                val row = LottoDesignRecordJson.objectValue(raw)
                val columns = diagnostics.firstNotNullOfOrNull { it["scoreColumns"] }?.let(LottoDesignRecordJson::list).orEmpty()
                val scores = LottoDesignRecordJson.list(row.getValue("scores"))
                val details = columns.zip(scores).joinToString { (name, score) -> "$name=$score" }
                val position = when (rankingBasis) {
                    PENSION_UNIFORM_SHUFFLE -> "추첨 순번 ${row["rank"]}"
                    PENSION_LAST_DIGIT_PREFIX_EXTREMES, PENSION_LAST_DIGIT_PREFIX_SPREAD -> "압축 순번 ${row["rank"]}"
                    else -> "${row["rank"]}위"
                }
                val cutoff = row["cutoffScore"]?.let { " · 경계 $it" }.orEmpty()
                "${row["number"]} · $position · ${row["reason"]} · $details$cutoff"
            }
        val eligibility = if (result["preDraw"] == true) "추첨 전 기록" else "추첨 후 기록 · 학습 제외"
        val comparison = stages.firstNotNullOfOrNull { it["batchCoverage"]?.let(LottoDesignRecordJson::objectValue) }
        val coverageText = comparison?.let { value ->
            val total = LottoDesignRecordJson.decimal(value.getValue("total"))
            val before = value["before"]?.let(LottoDesignRecordJson::decimal) ?: return@let "\n기존 묶음 생성 실패 · 확률 비교 보류"
            val after = LottoDesignRecordJson.decimal(value.getValue("after"))
            val basis = if (value["replay"] == true) "저장 후보 재계산" else "생성 당시"
            "\n" + String.format(java.util.Locale.KOREA, "%s 묶음 당첨 확률 · 기존 %.3f%% → 변경 %.3f%% (%+.3f%%p)",
                basis, before * 100 / total, after * 100 / total, (after - before) * 100 / total)
        }.orEmpty()
        val portfolio = stages.singleOrNull()?.takeIf { it["portfolioPolicy"] == LottoBatchCoverage.PORTFOLIO_POLICY }
        val userDetails = if (portfolio != null) "\n${result["source"]} · 회차별 사전 선택 20게임" else
            if (result["observationSource"] == "user") "\n${result["source"]} · ${result["generatedAt"]} · 생성 번호 " +
                stages.flatMap { LottoDesignRecordJson.list(it.getValue("selectedNumbers")) }.joinToString(" / ") else ""
        val middleGapText = listOfNotNull(middleGapDescription(result, product), PensionShortlistComparison.description(result),
            PensionShortlistComparison.batchDescription(result), PensionShortlistComparison.spreadDescription(result), UpperPrizeComparison.description(result))
            .joinToString("") { "\n$it" }
        val four = portfolio?.get("firstFour")?.let(LottoDesignRecordJson::objectValue)?.let { study ->
            fun arm(key: String): String {
                val value = LottoDesignRecordJson.objectValue(study.getValue(key))
                val wins = LottoDesignRecordJson.decimal(value.getValue("wins"))
                val percent = 100 * wins / LottoDesignRecordJson.decimal(study.getValue("total"))
                return String.format(java.util.Locale.KOREA, "%.2f%%", percent) +
                    if (value["batchHit"] == true) " 적중" else " 미적중"
            }
            "\n사전 4게임 · 5등 이상 확률과 결과 · 추천 ${arm("recommended")} / 균등 무작위 ${arm("control")}"
        }.orEmpty()
        val stagesText = if (portfolio?.get("strategy") == "DIVERSIFIED")
            "전체 ${hits("generated")}개 중 겹침 선택 ${hits("selected")}개 · 점수 상위 260개에는 ${hits("ranked")}개"
            else "전체 ${hits("generated")} → 압축 ${hits("ranked")} → 최종 ${hits("selected")}개"
        return "${result["round"]}회 $label · $eligibility · 기준 이상 일치 $stagesText$userDetails$four$coverageText$middleGapText" +
            if (diagnostics.isEmpty()) "\n과거 기록에는 항목별 탈락 점수가 없습니다."
            else "\n$compressionLabel 탈락 ${lost}개\n$examples"
    }

    private fun middleGapDescription(result: Map<String, Any?>, product: LotteryProduct): String? {
        val study = result["middleGapResult"]?.let(LottoDesignRecordJson::objectValue) ?: return null
        if (study["error"] != null) return "중간 빈도 가점 비교 보류 · ${study["error"]}"
        val pairs = LottoDesignRecordJson.list(study.getValue("pairs")).map(LottoDesignRecordJson::objectValue)
        fun counts(rows: List<Map<String, Any?>>) = listOf("before", "after").joinToString(" → ") { key ->
            val total = rows.sumOf { LottoDesignRecordJson.integer(it.getValue(key)) }
            if (rows.size == 1) "${total}개" else String.format(java.util.Locale.KOREA, "%.2f개", total.toDouble() / rows.size)
        }
        val details = if (product == LotteryProduct.PENSION_720) "50개 중 일반 6등 이상 · 4유형 평균 ${counts(pairs)}"
            else "260개 중 5등 이상 · " + pairs.joinToString(" · ") { row ->
                (if (row["group"] == "BALANCED") "균형형 " else "분산형 ") + counts(listOf(row))
            }
        val fourWay = result["fourWayResult"]?.let { raw ->
            val hits = LottoDesignRecordJson.objectValue(LottoDesignRecordJson.objectValue(raw).getValue("hits"))
            MiddleFrequencyGapComparison.comparisonArms.map { (key, label) ->
                "$label ${if (hits.getValue(key) == true) "적중" else "미적중"}"
            }.joinToString(" · ", prefix = "\n분산형 최종 5게임 · ")
        }.orEmpty()
        return "자동 비교 후보 · 기존 → 가점\n$details$fourWay"
    }

    suspend fun recordUserGeneration(input: LotteryResearchInput, generationInputHash: String, configJson: String,
        source: String, seed: Long, startedAt: LocalDateTime, stages: List<Map<String, Any?>>, resultAlreadyKnown: Boolean,
        portfolio: Map<String, Any?>? = null): String =
        withContext(Dispatchers.IO) {
            val coroutine = currentCoroutineContext()
            synchronized(userRecordsGate) {
                require(stages.isNotEmpty()) { "직접 생성 후보 기록이 없습니다: ${input.product}" }
                val target = requireNotNull(input.rounds().maxOrNull()) + 1
                val recordedAt = now()
                val pensionPool = input.product == LotteryProduct.PENSION_720 &&
                    org.json.JSONObject(configJson).optString("roundPool") == PENSION_ROUND_POOL
                val id = when {
                    portfolio != null -> portfolioId(target, source, generationInputHash, laboratoryPolicy(source, configJson))
                    pensionPool -> pensionPoolId(target, source, generationInputHash)
                    else -> "$target-${UUID.randomUUID()}"
                }
                if (pensionPool) {
                    val stage = stages.single()
                    val expectedBasis = when (org.json.JSONObject(configJson).optString("candidatePipelineId")) {
                        PENSION_CASE36_PIPELINE -> PENSION_UNIFORM_SHUFFLE
                        PENSION_CASE557_PIPELINE -> PENSION_LAST_DIGIT_PREFIX_EXTREMES
                        PENSION_CASE55837_PIPELINE -> PENSION_LAST_DIGIT_PREFIX_SPREAD
                        else -> null
                    }
                    val basis = stage["rankingBasis"]
                    require(if (expectedBasis == null) !isPensionCompressionOrder(basis) else basis == expectedBasis) {
                        "${target}회 $source 압축 방식이 생성 설정과 다릅니다."
                    }
                    if (expectedBasis != null) {
                        val pool = LottoDesignRecordJson.list(stage.getValue("pool"))
                        fun indices(key: String) = LottoDesignRecordJson.list(stage.getValue(key)).map(LottoDesignRecordJson::integer)
                        val order = indices("order")
                        val ranked = indices("ranked")
                        require(pool.size == 250 && pool.toSet().size == pool.size && order.size == pool.size &&
                            order.toSet() == pool.indices.toSet() && ranked == order.take(50) && indices("selected").single() in ranked &&
                            LottoDesignRecordJson.list(stage.getValue("rankedColdPriorities")).size == ranked.size) {
                            "${target}회 $source 압축 순서와 최종 후보가 일치하지 않습니다."
                        }
                    }
                }
                val deadline = lotteryEvaluationDeadline(input.product, target)
                val paired = input.product == LotteryProduct.LOTTO_645 &&
                    org.json.JSONObject(configJson).optString("gapBatchPolicy") == MiddleFrequencyGapComparison.LOTTO_BATCH_POLICY
                val preDraw = !resultAlreadyKnown && !recordedAt.isBefore(startedAt) &&
                    startedAt.isBefore(deadline) && recordedAt.isBefore(deadline)
                if (portfolio != null) {
                    val stage = stages.single()
                    val pool = LottoDesignRecordJson.list(stage.getValue("pool"))
                    val games = LottoRoundPortfolio.numbers(portfolio)
                    require(input.product == LotteryProduct.LOTTO_645 && portfolio["inputHash"] == generationInputHash &&
                        portfolio["config"] == configJson && portfolio["source"] == source && portfolio["seed"] == seed.toString() &&
                        stage["portfolioPolicy"] == LottoBatchCoverage.PORTFOLIO_POLICY && pool.size == LottoGenerationMode.PRECISE.candidatePoolSize &&
                        games.size == LottoBatchCoverage.PORTFOLIO_SIZE && games.map { it.joinToString(",") } ==
                        LottoDesignRecordJson.list(stage.getValue("selected")).map { pool[LottoDesignRecordJson.integer(it)] }) {
                        "${target}회 $source 추천 순서가 원본 후보 기록과 다릅니다."
                    }
                    val config = org.json.JSONObject(configJson)
                    if (source == LottoLaboratoryPool.SOURCE_LABEL) {
                        val generation = LottoDesignRecordJson.objectValue(stage.getValue("rawPoolGeneration"))
                        val sampling = config.getJSONObject("candidateSampling")
                        val compression = LottoDesignRecordJson.objectValue(stage.getValue("laboratoryCompression"))
                        fun indices(key: String) = LottoDesignRecordJson.list(compression.getValue(key)).map(LottoDesignRecordJson::integer)
                        val first = indices("initial")
                        val middle = indices("middle")
                        val final = indices("final")
                        val reserved = LottoDesignRecordJson.list(stage.getValue("reservedIndices")).map(LottoDesignRecordJson::integer).toSet()
                        require(stage["strategy"] == "DIVERSIFIED" && sampling.getString("method") == LottoLaboratoryPool.POLICY &&
                            sampling.getInt("case") == LottoLaboratoryPool.RAW_CASE && generation["policy"] == LottoLaboratoryPool.POLICY &&
                            LottoDesignRecordJson.integer(generation.getValue("case")) == LottoLaboratoryPool.RAW_CASE &&
                            generation["seed"] == seed.toString() && pool.toSet().size == pool.size &&
                            sampling.getInt("primaryParent") == LottoLaboratoryPool.PRIMARY_PARENT &&
                            LottoDesignRecordJson.integer(generation.getValue("primaryParent")) == LottoLaboratoryPool.PRIMARY_PARENT &&
                            LottoDesignRecordJson.integer(generation.getValue("retainedSize")) == LottoLaboratoryPool.RETAINED_SIZE &&
                            LottoDesignRecordJson.integer(generation.getValue("donorSize")) == pool.size - LottoLaboratoryPool.RETAINED_SIZE &&
                            sampling.getInt("initialRange") == LottoLaboratoryPool.INITIAL_RANGE &&
                            sampling.getInt("compressionCase") == LottoLaboratoryPool.COMPRESSION_CASE &&
                            LottoDesignRecordJson.integer(compression.getValue("case")) == LottoLaboratoryPool.COMPRESSION_CASE &&
                            first.size == LottoLaboratoryPool.INITIAL_SIZE && first.toSet().size == first.size &&
                            first.all { it in pool.indices && it !in reserved } &&
                            middle.size == LottoLaboratoryPool.MIDDLE_SIZE && middle.toSet().size == middle.size && first.containsAll(middle) &&
                            final.size == LottoLaboratoryPool.FINAL_SIZE && final.toSet().size == final.size && middle.containsAll(final) &&
                            final == LottoDesignRecordJson.list(stage.getValue("selected")).take(final.size).map(LottoDesignRecordJson::integer)) {
                            "${target}회 실험실 ${LottoLaboratoryPool.RAW_CASE}번 원본 또는 ${LottoLaboratoryPool.COMPRESSION_CASE}번 압축 기록이 일치하지 않습니다."
                        }
                    }
                    if (config.has("selectionRangeStudy")) {
                        val study = LottoSelectionRangeStudy.from(stage.getValue("selectionRangeStudy"))
                        fun indices(key: String) = LottoDesignRecordJson.list(stage.getValue(key)).map(LottoDesignRecordJson::integer)
                        val ranked = indices("ranked").toSet()
                        val reserved = indices("reservedIndices").toSet()
                        val actual = if (stage["strategy"] == "BALANCED") study.top260 else study.fullPool
                        require(config.getString("selectionRangeStudy") == LottoSelectionRangeStudy.POLICY &&
                            study.matches == null && actual == indices("selected") && study.top260.all(ranked::contains) &&
                            study.eligibleTop == ranked.count { it !in reserved } && (study.top260 + study.fullPool).none(reserved::contains)) {
                            "${target}회 $source 선택 범위 비교가 추천 원본과 일치하지 않습니다."
                        }
                    }
                    if (config.has("frequencyPoolStudy")) {
                        val raw = LottoDesignRecordJson.objectValue(stage.getValue("frequencyPoolStudy"))
                        val policy = config.getString("frequencyPoolStudy")
                        require((policy == LottoFrequencyPoolStudy.POLICY || LottoFrequencyPoolStudy.comparesWithUniform(policy)) &&
                            raw["policy"] == policy && raw["seed"] == seed.toString()) { "${target}회 $source 원본이 생성 설정과 일치하지 않습니다." }
                        if (policy == LottoHedgePool.POLICY) {
                            val generation = LottoDesignRecordJson.objectValue(raw.getValue("rawPoolGeneration"))
                            require(generation["policy"] == policy && generation["seed"] == seed.toString() &&
                                config.getJSONObject("candidateSampling").getString("method") == policy &&
                                LottoDesignRecordJson.integer(generation.getValue("retainedSize")) == 4_800 &&
                                pool.toSet().size == pool.size) { "${target}회 $source 핵심 번호 원본 생성 기록이 일치하지 않습니다." }
                        }
                        if (LottoFrequencyPoolStudy.comparesWithUniform(policy)) {
                            val uniform = LottoDesignRecordJson.list(raw.getValue("masks")).map(LottoDesignRecordJson::longInteger).toSet()
                            val first = LottoDesignRecordJson.list(raw.getValue("uniformFirstFive")).map(LottoDesignRecordJson::longInteger)
                            val recommended = if (policy == LottoHedgePool.POLICY) "recommendedFirstFive" else "frequencyFirstFive"
                            val actual = LottoDesignRecordJson.list(raw.getValue(recommended)).map(LottoDesignRecordJson::longInteger)
                            require((policy != LottoFrequencyPoolStudy.DIVERSIFIED_TRIAL || source == "분산형") &&
                                lottoCandidateStrategyLabels[stage["strategy"] as? String] == source && uniform.size == pool.size &&
                                first.toSet().size == LottoRoundPortfolio.GAMES_PER_SET && first.size == LottoRoundPortfolio.GAMES_PER_SET &&
                                first.all(uniform::contains) && actual == games.take(LottoRoundPortfolio.GAMES_PER_SET).map(LottoBatchCoverage::mask)) {
                                "${target}회 $source 실제 추천과 원본 비교의 첫 세트가 일치하지 않습니다."
                            }
                        }
                    }
                }
                if (paired) {
                    require(preDraw) { "${target}회 추첨 전 등록 시간이 지나 가점 추천을 확정할 수 없습니다." }
                    val stage = stages.single()
                    val pool = LottoDesignRecordJson.list(stage.getValue("pool"))
                    val batches = listOf(stage.getValue("gapBatch")) + stage["otherGapBatches"]?.let(LottoDesignRecordJson::list).orEmpty()
                    fun games(key: String) = batches.flatMap {
                        val batch = LottoDesignRecordJson.objectValue(it)
                        LottoDesignRecordJson.list(LottoDesignRecordJson.objectValue(batch.getValue(key)).getValue("games"))
                    }
                    require(pool.size == 12_000 && games("before").all(pool::contains) &&
                        games("after") == LottoDesignRecordJson.list(stage.getValue("selected")).map { pool[LottoDesignRecordJson.integer(it)] }) {
                        "${target}회 가점 비교 묶음과 실제 추천의 후보 풀이 일치하지 않습니다."
                    }
                }
                val body = mapOf("implementation" to IMPLEMENTATION, "userFormatVersion" to 1,
                    "product" to input.product.name, "target" to target, "userRunId" to id,
                    "source" to source, "seed" to seed.toString(), "startedAt" to startedAt.toString(),
                    "createdAt" to recordedAt.toString(), "generationInputHash" to generationInputHash,
                    "preDraw" to preDraw,
                    "input" to input.generationJson(), "inputHash" to LottoDesignRecordJson.hash(input.generationJson()),
                    "settings" to configJson, "historyPresenceGuaranteed" to false,
                    "models" to mapOf("user" to mapOf("seed" to seed.toString(), "stages" to stages))) +
                    (portfolio?.let { mapOf("portfolio" to it) } ?: emptyMap())
                coroutine.ensureActive()
                write(File(userFolder(input.product), "$id.json.gz"), body)
                coroutine.ensureActive()
                val completedAt = now()
                val committedPreDraw = preDraw && !completedAt.isBefore(recordedAt) && completedAt.isBefore(deadline)
                write(File(userFolder(input.product), "$id.committed.gz"), mapOf("candidateHash" to LottoDesignRecordJson.hash(body),
                    "completedAt" to completedAt.toString(),
                    "preDraw" to committedPreDraw) + (portfolio?.let { mapOf("portfolio" to it) } ?: emptyMap()))
                require(!paired || committedPreDraw) { "${target}회 추첨 전에 기록을 마치지 못해 가점 추천을 확정하지 않았습니다." }
                id
            }
        }

    /** 구매·저장·화면 노출 여부와 관계없이 생성 시 고정한 모든 성공 후보를 평가한다. */
    fun evaluateUserPending(input: LotteryResearchInput): Boolean = synchronized(userRecordsGate) {
        var changed = false
        for (file in userFiles(input.product).filter { it.name.matches(USER_RECORD_NAME) }) {
            val frozen = readUserRecord(file) ?: continue
            val round = LottoDesignRecordJson.integer(frozen.getValue("target"))
            if (round !in input.rounds()) continue
            if (!generationInputMatches(frozen, input, round)) {
                android.util.Log.w("LotteryCandidates", "product=${input.product} run=${frozen["userRunId"]} round=$round phase=user-evaluation held: input changed")
                continue
            }
            val evaluation = File(userFolder(input.product), "${frozen.getValue("userRunId")}-${LottoDesignRecordJson.hash(input.through(round).generationJson())}$EVALUATION_SUFFIX")
            if (evaluation.exists()) { read(evaluation); continue }
            val result = evaluate(frozen, input, round) + mapOf("userRunId" to frozen.getValue("userRunId"),
                "generatedAt" to frozen["startedAt"],
                "source" to frozen["source"], "settings" to frozen["settings"], "observationSource" to "user")
            write(evaluation, result)
            changed = true
        }
        changed
    }

    private fun userEvaluations(input: LotteryResearchInput): List<Map<String, Any?>> = synchronized(userRecordsGate) {
        userFiles(input.product).filter { it.name.endsWith(EVALUATION_SUFFIX) }.map(::read).filter { result ->
            val round = LottoDesignRecordJson.integer(result.getValue("round"))
            val runId = LottoDesignRecordJson.string(result.getValue("userRunId"))
            require("$runId.json.gz".matches(USER_RECORD_NAME)) { "직접 생성 기록 ID 오류" }
            val file = File(userFolder(input.product), "$runId.json.gz")
            round in input.rounds() && file.isFile &&
                result["targetDataHash"] == LottoDesignRecordJson.hash(input.through(round).generationJson()) &&
                readUserRecord(file)?.let { frozen ->
                    generationInputMatches(frozen, input, round) &&
                        result["candidateHash"] == LottoDesignRecordJson.hash(frozen)
                } == true
        }
    }

    private fun userFolder(product: LotteryProduct) = File(File(root, product.name), "user")

    private fun pensionPoolId(round: Int, source: String, inputHash: String): String {
        val key = "$PENSION_ROUND_POOL|$round|$source|$inputHash"
        return "$round-${UUID.nameUUIDFromBytes(key.toByteArray(Charsets.UTF_8))}"
    }

    private data class LastSlotPool(val id: String, val hash: String, val body: Map<String, Any?>) {
        val source = LottoDesignRecordJson.string(body.getValue("source"))
        fun stage(): Map<String, Any?> = with(LottoDesignRecordJson) {
            val user = objectValue(objectValue(body.getValue("models")).getValue("user"))
            objectValue(list(user.getValue("stages")).single())
        }
    }

    private fun lastSlotPool(product: LotteryProduct, round: Int, id: String): LastSlotPool? {
        val folder = userFolder(product)
        val proofFile = File(folder, "$id.committed.gz")
        if (!proofFile.isFile) return null
        val proof = read(proofFile)
        if (proof["preDraw"] != true) return null
        val body = read(File(folder, "$id.json.gz"))
        val hash = LottoDesignRecordJson.string(proof.getValue("candidateHash"))
        require(body["product"] == product.name && body["userRunId"] == id && body["preDraw"] == true &&
            LottoDesignRecordJson.integer(body["target"]) == round && LottoDesignRecordJson.hash(body) == hash &&
            LocalDateTime.parse(proof["completedAt"] as String).isBefore(lotteryEvaluationDeadline(product, round)))
        return LastSlotPool(id, hash, body)
    }

    private fun lastSlotPlan(base: LastSlotPool, other: LastSlotPool?, prefix: List<String>, choices: List<String>,
        receipt: Map<String, Any?>): Map<String, Any?> {
        if (other != null) require(base.source != other.source && base.body.getValue("inputHash") == other.body.getValue("inputHash") &&
            base.body.getValue("generationInputHash") == other.body.getValue("generationInputHash"))
        val input = LottoDesignRecordJson.objectValue(base.body.getValue("input"))
        val firstRound = LottoDesignRecordJson.list(input.getValue("draws")).minOf {
            LottoDesignRecordJson.integer(LottoDesignRecordJson.objectValue(it).getValue("roundNo"))
        }
        val comparison = LastSlotComparison(base.source, other?.source ?: base.source, choices, null)
        require(prefix.size == if (base.body["product"] == LotteryProduct.LOTTO_645.name) 4 else 3)
        require(prefix.distinct().size == prefix.size && choices.none(prefix::contains))
        return comparison.json() + mapOf("fixed" to prefix, "inputHash" to base.body.getValue("inputHash"),
            "firstRound" to firstRound, "sources" to listOfNotNull(base, other).map { mapOf("id" to it.id, "hash" to it.hash,
                "seed" to it.body.getValue("seed"), "settingsHash" to LottoDesignRecordJson.hash(it.body.getValue("settings"))) },
            "receipt" to receipt)
    }

    private fun nextShortlistPlan(base: LastSlotPool, prefix: List<String>, existing: String, receipt: Map<String, Any?>,
        eligible: (String) -> Boolean): Map<String, Any?>? = with(LottoDesignRecordJson) {
        val stage = base.stage()
        val numbers = list(stage.getValue("pool")).map(::string)
        val order = list(stage.getValue("order")).map(::integer)
        val ranked = list(stage.getValue("ranked")).map(::integer).toSet()
        val lotto = base.body["product"] == LotteryProduct.LOTTO_645.name
        require(numbers.size == (if (lotto) 12_000 else 250) && ranked.size == (if (lotto) 260 else 50) &&
            order.size == numbers.size && order.toSet() == numbers.indices.toSet() && ranked.all { it in numbers.indices })
        val first = order.filter(ranked::contains)
        val next = order.asSequence().filterNot(ranked::contains).take(first.size).toList()
        val reserved = stage["reservedIndices"]?.let { list(it).map(::integer).toSet() }.orEmpty()
        fun pick(indices: List<Int>) = indices.asSequence().filterNot(reserved::contains).map(numbers::get)
            .firstOrNull { it != existing && it !in prefix && eligible(it) }
        val same = pick(first) ?: return@with null
        val different = pick(next) ?: return@with null
        lastSlotPlan(base, null, prefix, listOf(existing, same, different), receipt) +
            ("shortlists" to listOf(first, next))
    }

    private suspend fun registerLastSlot(study: LastSlotStudy, product: LotteryProduct, round: Int, inputIsCurrent: suspend () -> Boolean,
        proposal: suspend () -> Map<String, Any?>?) {
        val folder = userFolder(product)
        val file = File(folder, "$round${study.suffix}")
        val proof = File(folder, "$round${study.proofSuffix}")
        val deadline = lotteryEvaluationDeadline(product, round)
        if (file.exists() || proof.exists() || !now().isBefore(deadline)) return
        try {
            val plan = proposal() ?: return
            val record = plan + mapOf("policy" to study.policy, "product" to product.name,
                "round" to round, "build" to upperPrizeBuild)
            require(inputIsCurrent() && now().isBefore(deadline)) { "생성 입력 변경 또는 추첨 마감" }
            write(file, record)
            val hash = LottoDesignRecordJson.hash(record)
            require(inputIsCurrent()) { "사전 등록 중 입력 변경" }
            val completedAt = now()
            require(completedAt.isBefore(deadline)) { "사전 등록 중 추첨 마감" }
            write(proof, mapOf("round" to round, "registrationHash" to hash, "completedAt" to completedAt.toString()))
        } catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
        catch (error: Exception) {
            // 관찰 기록의 실패로 이미 발급한 운영 추천을 취소하지 않는다.
            android.util.Log.e("LotteryCandidates", "product=$product round=$round study=$study phase=last-slot-registration", error)
        }
    }

    private fun lastSlotResult(kind: LastSlotStudy, input: LotteryResearchInput, round: Int, notes: MutableSet<String>): LastSlotComparison? {
        val folder = userFolder(input.product)
        val proofFile = File(folder, "$round${kind.proofSuffix}")
        if (!proofFile.isFile) {
            notes += "${kind.title} 사전 등록 미완료"
            return null
        }
        val proof = read(proofFile)
        val study = read(File(folder, "$round${kind.suffix}"))
        require(study["policy"] == kind.policy && study["product"] == input.product.name &&
            LottoDesignRecordJson.integer(study["round"]) == round && LottoDesignRecordJson.integer(proof["round"]) == round &&
            proof["registrationHash"] == LottoDesignRecordJson.hash(study) &&
            LocalDateTime.parse(proof["completedAt"] as String).isBefore(lotteryEvaluationDeadline(input.product, round)))
        val first = LottoDesignRecordJson.integer(study.getValue("firstRound"))
        val before = input.through(round - 1)
        val matchingInput = before.copy(lotto = before.lotto.filter { it.roundNo >= first }, pension = before.pension.filter { it.roundNo >= first })
        if (LottoDesignRecordJson.hash(matchingInput.generationJson()) != study["inputHash"]) {
            notes += "${kind.title} · 생성 입력 정정으로 평가 보류"
            return null
        }
        val comparison = LastSlotComparison.from(study)
        val lotto = input.product == LotteryProduct.LOTTO_645
        val main = input.lotto.firstOrNull { it.roundNo == round }?.numbers()?.toSet()
        val pension = input.pension.firstOrNull { it.roundNo == round }?.winningNumber
        if (if (lotto) main == null else pension == null) return comparison
        fun matches(number: String) = if (main != null) number.split(',').map(String::toInt).count(main::contains)
            else pensionLotteryMatchingSuffixLength(number, pension)
        val shortlistHits = if (kind == LastSlotStudy.NEXT_SHORTLIST) with(LottoDesignRecordJson) {
            val source = objectValue(list(study.getValue("sources")).single())
            val base = requireNotNull(lastSlotPool(input.product, round, string(source.getValue("id"))))
            require(base.hash == source["hash"])
            val pool = list(base.stage().getValue("pool")).map(::string)
            list(study.getValue("shortlists")).map { indices ->
                list(indices).count { matches(pool[integer(it)]) >= (if (lotto) 4 else 3) }
            }
        } else null
        return comparison.copy(matches = comparison.choices.map(::matches), shortlistHits = shortlistHits)
    }

    suspend fun nextPensionNumber(snapshot: PensionLotteryGenerationSnapshot, type: PensionLotteryGenerationType,
        others: List<PensionLotteryGeneratedNumber>, excluded: Set<String>,
        inputIsCurrent: suspend () -> Boolean, create: suspend (Set<String>) -> Unit,
        select: (Map<String, Any?>, PensionLotteryGenerationSnapshot, Set<String>, Long, Boolean) -> PensionLotteryGeneratedNumber,
    ): PensionLotteryGeneratedNumber = withContext(Dispatchers.IO) {
        LotteryAutoImprovement.withRecordLock {
            val round = snapshot.targetRoundNo
            val source = type.label
            val id = pensionPoolId(round, source, snapshot.inputDataHash)
            val folder = userFolder(LotteryProduct.PENSION_720)
            val bodyFile = File(folder, "$id.json.gz")
            val proofFile = File(folder, "$id.committed.gz")
            val receipts = File(folder, "$round-pension-shown")
            val shown = if (receipts.exists()) requireNotNull(receipts.listFiles())
                .filter { it.name.endsWith(".shown.gz") }.map { it.name.removeSuffix(".shown.gz") }.toSet() else emptySet()
            val newPool = !bodyFile.exists() && !proofFile.exists()
            if (newPool) create(shown)
            val body = read(bodyFile)
            require(body["product"] == LotteryProduct.PENSION_720.name && body["target"]?.let(LottoDesignRecordJson::integer) == round &&
                body["generationInputHash"] == snapshot.inputDataHash && body["userRunId"] == id && body["source"] == source)
            val hash = LottoDesignRecordJson.hash(body)
            if (!proofFile.exists()) {
                val completed = now()
                val preDraw = body["preDraw"] == true && !completed.isBefore(LocalDateTime.parse(body["createdAt"] as String)) &&
                    completed.isBefore(lotteryEvaluationDeadline(LotteryProduct.PENSION_720, round))
                write(proofFile, mapOf("candidateHash" to hash, "completedAt" to completed.toString(), "preDraw" to preDraw))
            }
            require(read(proofFile)["candidateHash"] == hash) { "${round}회 $source 후보 원본이 완료 기록과 다릅니다." }
            val model = LottoDesignRecordJson.objectValue(LottoDesignRecordJson.objectValue(body.getValue("models")).getValue("user"))
            val stage = LottoDesignRecordJson.objectValue(LottoDesignRecordJson.list(model.getValue("stages")).single())
            val frozen = snapshot.copy(configJson = LottoDesignRecordJson.string(body.getValue("settings")))
            // 원본 저장 직후 중단했다면 표시 영수증이 생길 때까지 같은 첫 선택을 재현한다.
            val firstIssue = isPensionCompressionOrder(stage["rankingBasis"]) && (newPool || shown.isEmpty() || with(LottoDesignRecordJson) {
                val pool = list(stage.getValue("pool"))
                list(stage.getValue("ranked")).none { raw ->
                    val number = string(pool[integer(raw)])
                    number in shown && read(File(receipts, "$number.shown.gz"))["poolId"] == id
                }
            })
            val number = withContext(Dispatchers.Default) {
                select(stage, frozen, shown, LottoDesignRecordJson.string(body.getValue("seed")).toLong(), firstIssue)
            }
            require(number.winningNumber !in shown && number.generationSnapshot == frozen)
            require(inputIsCurrent()) { "${round}회 후보 입력이 바뀌었습니다. 다시 생성해 주세요." }
            currentCoroutineContext().ensureActive()
            write(File(receipts, "${number.winningNumber}.shown.gz"), mapOf("candidateHash" to hash, "poolId" to id,
                "number" to number.winningNumber, "shownAt" to number.generatedAt.toString(), "seed" to number.generationSeed.toString()))
            val product = LotteryProduct.PENSION_720
            val otherType = if (type == PensionLotteryGenerationType.APPEARED) PensionLotteryGenerationType.COLD_MIX else PensionLotteryGenerationType.APPEARED
            val currentPool by lazy { lastSlotPool(product, round, id) }
            val otherPool by lazy { lastSlotPool(product, round, pensionPoolId(round, otherType.label, snapshot.inputDataHash)) }
            val recent = others.sortedByDescending { it.generatedAt }
            val prefix = recent.take(3).asReversed()
            for (study in LastSlotStudy.entries) registerLastSlot(study, product, round, inputIsCurrent) {
                if (prefix.size != 3 || prefix.any { it.generationSnapshot?.inputDataHash != snapshot.inputDataHash }) return@registerLastSlot null
                val base = currentPool ?: return@registerLastSlot null
                for (prior in prefix) {
                    val receipt = File(receipts, "${prior.winningNumber}.shown.gz")
                    if (!receipt.isFile) return@registerLastSlot null
                    val item = read(receipt)
                    val expected = if (prior.type == type) base else otherPool ?: return@registerLastSlot null
                    if (item["poolId"] != expected.id || item["candidateHash"] != expected.hash ||
                        item["number"] != prior.winningNumber || item["shownAt"] != prior.generatedAt.toString()) return@registerLastSlot null
                }
                val fixed = prefix.map { it.winningNumber }
                val receipt = mapOf("shownAt" to number.generatedAt.toString(), "seed" to number.generationSeed.toString())
                val suffixes = fixed.map { it.takeLast(2) }.toSet()
                fun eligible(n: String, armType: PensionLotteryGenerationType): Boolean {
                    val opposite = recent.firstOrNull { it.type.pattern != armType.pattern }?.winningNumber
                    return n !in excluded && n !in shown && n != number.winningNumber && n.takeLast(2) !in suffixes &&
                        (opposite == null || n.last() != opposite.last() && n.indices.count { n[it] != opposite[it] } >= 3)
                }
                if (study == LastSlotStudy.NEXT_SHORTLIST) return@registerLastSlot nextShortlistPlan(base, fixed, number.winningNumber, receipt) {
                    eligible(it, type)
                }
                val other = otherPool ?: return@registerLastSlot null
                fun alternative(pool: LastSlotPool, armType: PensionLotteryGenerationType, except: String?): String? {
                    val stage = pool.stage()
                    val candidates = LottoDesignRecordJson.list(stage.getValue("pool")).map(LottoDesignRecordJson::string)
                    val ranked = LottoDesignRecordJson.list(stage.getValue("ranked")).map(LottoDesignRecordJson::integer)
                    require(stage["type"] == armType.name && candidates.size == 250 && ranked.size == 50 && ranked.distinct().size == 50 &&
                        ranked.all { it in candidates.indices })
                    return ranked.asSequence().map(candidates::get).firstOrNull { it != except && eligible(it, armType) }
                }
                val same = alternative(base, type, null) ?: return@registerLastSlot null
                val different = alternative(other, otherType, same) ?: return@registerLastSlot null
                lastSlotPlan(base, other, fixed, listOf(number.winningNumber, same, different), receipt)
            }
            number
        }
    }

    private fun laboratoryPolicy(source: String, configJson: String): String? =
        if (source == LottoLaboratoryPool.SOURCE_LABEL &&
            org.json.JSONObject(configJson).optJSONObject("candidateSampling")?.optString("method") == LottoLaboratoryPool.POLICY)
            LottoLaboratoryPool.POLICY else null

    private fun portfolioId(round: Int, source: String, inputHash: String, laboratoryPolicy: String? = null): String {
        val key = "${LottoBatchCoverage.PORTFOLIO_POLICY}|$round|$source|$inputHash" + laboratoryPolicy?.let { "|$it" }.orEmpty()
        return "$round-${UUID.nameUUIDFromBytes(key.toByteArray(Charsets.UTF_8))}"
    }

    private fun portfolioFile(id: String, extension: String) = File(userFolder(LotteryProduct.LOTTO_645), "$id.$extension.gz")

    private fun extensions(id: String): List<File> {
        val folder = File(userFolder(LotteryProduct.LOTTO_645), id)
        if (!folder.exists()) return emptyList()
        return requireNotNull(folder.listFiles()).filter { it.name.endsWith(".block.gz") }.sortedBy {
            it.name.substringBefore('.').toInt()
        }
    }

    private fun reservedMasks(id: String): Set<Long> {
        val first = listOf(portfolioFile(id, "committed"), portfolioFile(id, "json")).firstOrNull(File::exists)
            ?: return emptySet()
        return (listOf(first) + extensions(id)).flatMap { file ->
            LottoRoundPortfolio.numbers(LottoDesignRecordJson.objectValue(read(file).getValue("portfolio"))).map(LottoBatchCoverage::mask)
        }.toSet()
    }

    suspend fun accessLottoPortfolio(snapshot: LottoGenerationSnapshot, source: String, otherSources: Set<String>,
        issuePage: Boolean,
        inputIsCurrent: suspend () -> Boolean, savedMasks: suspend () -> Set<Long>,
        create: suspend (Set<Long>) -> Unit): LottoPortfolioPage? = withContext(Dispatchers.IO) {
        LotteryAutoImprovement.withRecordLock {
            val round = snapshot.targetRoundNo
            val policy = laboratoryPolicy(source, snapshot.configJson)
            val id = portfolioId(round, source, snapshot.inputDataHash, policy)
            val otherIds = buildSet {
                otherSources.mapTo(this) { portfolioId(round, it, snapshot.inputDataHash) }
                if (LottoLaboratoryPool.SOURCE_LABEL in otherSources) add(portfolioId(round,
                    LottoLaboratoryPool.SOURCE_LABEL, snapshot.inputDataHash, LottoLaboratoryPool.POLICY))
                if (policy != null) add(portfolioId(round, source, snapshot.inputDataHash))
            }
            suspend fun reservedForOtherSources() = otherIds.flatMap(::reservedMasks).toSet() + savedMasks()
            val bodyFile = portfolioFile(id, "json")
            val proofFile = portfolioFile(id, "committed")
            if (!bodyFile.exists() && !proofFile.exists()) {
                create(reservedForOtherSources())
            }
            require(bodyFile.isFile) { "${round}회 $source 후보 원본이 누락되었습니다." }
            require(inputIsCurrent()) { "대상 회차 또는 당첨 이력이 바뀌었습니다. 다시 눌러 주세요." }
            if (!proofFile.exists()) {
                // 원본 저장 직후 프로세스가 중단된 경우 같은 20게임으로만 등록을 마친다.
                val body = read(bodyFile)
                val completed = now()
                require(body["generationInputHash"] == snapshot.inputDataHash && body["source"] == source && body["userRunId"] == id)
                val preDraw = body["preDraw"] == true && completed.isBefore(lotteryEvaluationDeadline(LotteryProduct.LOTTO_645, round)) &&
                    !completed.isBefore(LocalDateTime.parse(LottoDesignRecordJson.string(body["createdAt"])))
                write(proofFile, mapOf("candidateHash" to LottoDesignRecordJson.hash(body), "completedAt" to completed.toString(),
                    "preDraw" to preDraw, "portfolio" to body.getValue("portfolio")))
            }
            val proof = read(proofFile)
            val plan = LottoDesignRecordJson.objectValue(proof.getValue("portfolio"))
            val frozen = LottoRoundPortfolio.snapshot(plan, snapshot, source)
            require(proof["preDraw"] == true || frozen.middleGapNumbers == null) { "${round}회 추첨 전에 확정된 추천 묶음이 없습니다." }
            if (!issuePage) {
                val config = org.json.JSONObject(frozen.configJson)
                val expectedPolicy = if (source == LottoLaboratoryPool.SOURCE_LABEL) {
                    config.optJSONObject("candidateSampling")?.optString("method") == LottoLaboratoryPool.POLICY
                } else config.optString("frequencyPoolStudy") == LottoHedgePool.POLICY
                require(proof["preDraw"] == true && expectedPolicy) {
                    "${round}회 $source 원본이 새 생성 방식으로 추첨 전에 확정되지 않았습니다."
                }
                return@withRecordLock null
            }
            val folder = File(requireNotNull(bodyFile.parentFile), id)
            val hash = proof.getValue("candidateHash")
            val last = if (!folder.exists()) null else requireNotNull(folder.listFiles())
                .filter { it.name.endsWith(".shown.gz") }.maxByOrNull { it.name.substringBefore('.').toInt() }
            val shown = last?.let {
                val receipt = read(it)
                require(receipt["candidateHash"] == hash)
                LottoDesignRecordJson.integer(receipt.getValue("through")).also { n -> require(n == it.name.substringBefore('.').toInt()) }
            } ?: 0
            suspend fun blockAt(blockIndex: Int): Map<String, Any?> {
                if (blockIndex == 0) return plan
                val blockFile = File(folder, "$blockIndex.block.gz")
                if (blockFile.exists()) {
                    val block = read(blockFile)
                    require(block["candidateHash"] == hash)
                    return LottoDesignRecordJson.objectValue(block.getValue("portfolio"))
                }
                val body = read(bodyFile)
                require(LottoDesignRecordJson.hash(body) == hash)
                val models = LottoDesignRecordJson.objectValue(body.getValue("models"))
                val model = LottoDesignRecordJson.objectValue(models.getValue("user"))
                val stage = LottoDesignRecordJson.objectValue(LottoDesignRecordJson.list(model.getValue("stages")).single())
                val prior = reservedMasks(id)
                val reserved = reservedForOtherSources()
                val tickets = withContext(Dispatchers.Default) {
                    LottoNumberGenerator.extendRoundPortfolio(stage, frozen, LottoDesignRecordJson.string(plan["seed"]).toLong(), prior, reserved)
                }
                val extended = LottoRoundPortfolio.freeze(frozen, source, tickets)
                require(inputIsCurrent()) { "후보를 고르는 동안 추첨 입력이 변경되었습니다." }
                write(blockFile, mapOf("candidateHash" to hash, "portfolio" to extended, "createdAt" to now().toString()))
                return extended
            }
            val size = LottoBatchCoverage.PORTFOLIO_SIZE
            val tickets = mutableListOf<LottoGeneratedTicket>()
            while (tickets.size < LottoRoundPortfolio.GAMES_PER_SET) {
                val cursor = shown + tickets.size
                val offset = cursor % size
                val count = minOf(LottoRoundPortfolio.GAMES_PER_SET - tickets.size, size - offset)
                tickets += LottoRoundPortfolio.tickets(blockAt(cursor / size), frozen, offset, count)
            }
            val page = LottoPortfolioPage(shown + tickets.size, tickets)
            write(File(folder, "${page.lastOrdinal}.shown.gz"), mapOf("candidateHash" to hash, "through" to page.lastOrdinal,
                "from" to shown + 1, "shownAt" to now().toString()))
            if (source != "균형형") return@withRecordLock page
            val product = LotteryProduct.LOTTO_645
            registerLastSlot(LastSlotStudy.NEXT_SHORTLIST, product, round, inputIsCurrent) {
                val base = lastSlotPool(product, round, id) ?: return@registerLastSlot null
                val actual = tickets.map { it.numbers.joinToString(",") }
                val lastIndex = page.lastOrdinal - 1
                val lastBlock = lastIndex / size
                fun issuedBlock(i: Int): Map<String, Any?> {
                    if (i == 0) return plan
                    val saved = read(File(folder, "$i.block.gz"))
                    require(saved["candidateHash"] == hash)
                    return LottoDesignRecordJson.objectValue(saved.getValue("portfolio"))
                }
                val block = issuedBlock(lastBlock)
                val ordered = LottoRoundPortfolio.numbers(block).map { it.joinToString(",") }
                require(ordered[lastIndex % size] == actual.last())
                val receipt = mapOf("through" to page.lastOrdinal, "blockHash" to LottoDesignRecordJson.hash(block))
                val unavailable = reservedForOtherSources().toMutableSet()
                for (i in 0..lastBlock) {
                    val issued = if (i == lastBlock) LottoRoundPortfolio.numbers(block).take(lastIndex % size + 1)
                        else LottoRoundPortfolio.numbers(issuedBlock(i))
                    issued.mapTo(unavailable, LottoBatchCoverage::mask)
                }
                nextShortlistPlan(base, actual.dropLast(1), actual.last(), receipt) {
                    LottoBatchCoverage.mask(it.split(',').map(String::toInt)) !in unavailable
                }
            }
            page
        }
    }

    fun isFrozenLottoPage(snapshot: LottoGenerationSnapshot, source: String, tickets: List<LottoGeneratedTicket>): Boolean {
        val id = portfolioId(snapshot.targetRoundNo, source, snapshot.inputDataHash, laboratoryPolicy(source, snapshot.configJson))
        val proof = portfolioFile(id, "committed")
        if (!proof.isFile) return false
        val registration = read(proof)
        val plan = LottoDesignRecordJson.objectValue(registration.getValue("portfolio"))
        if (plan["config"] != snapshot.configJson || plan["version"] != snapshot.generationVersion ||
            tickets.any { it.generationSeed.toString() != plan["seed"] }) return false
        val numbers = tickets.map { it.numbers }
        if (numbers.size !in listOf(1, 2, LottoRoundPortfolio.GAMES_PER_SET)) return false
        val folder = File(requireNotNull(proof.parentFile), id)
        val ordered = sequence {
            yield(LottoRoundPortfolio.numbers(plan))
            for (file in extensions(id)) {
                val block = read(file)
                require(block["candidateHash"] == registration["candidateHash"])
                yield(LottoRoundPortfolio.numbers(LottoDesignRecordJson.objectValue(block.getValue("portfolio"))))
            }
        }.flatten().iterator()
        var first = 0
        do {
            if (!ordered.hasNext()) return false
            first++
        } while (ordered.next() != numbers.first())
        if (!numbers.drop(1).all { ordered.hasNext() && ordered.next() == it }) return false
        val through = first + numbers.size - 1
        val receipt = File(folder, "$through.shown.gz")
        if (!receipt.isFile) return false
        val shown = read(receipt)
        if (shown["candidateHash"] != registration["candidateHash"] || LottoDesignRecordJson.integer(shown["through"]) != through) return false
        val from = shown["from"]?.let(LottoDesignRecordJson::integer)
        if (from != null) return from == first && numbers.size == LottoRoundPortfolio.GAMES_PER_SET
        // 이전 앱에서 표시를 확정한 2게임 또는 1게임 묶음도 그대로 저장할 수 있다.
        return "shownAt" in shown && (first == 1 && numbers.size == 2 || first > 2 && numbers.size == 1)
    }

    private fun readUserRecord(file: File): Map<String, Any?>? {
        val id = file.name.removeSuffix(".json.gz")
        val committed = File(requireNotNull(file.parentFile), "$id.committed.gz")
        if (!committed.exists()) {
            android.util.Log.w("LotteryCandidates", "run=$id phase=user-read held: registration incomplete")
            return null
        }
        val body = read(file)
        val completion = read(committed)
        require(completion["candidateHash"] == LottoDesignRecordJson.hash(body)) { "직접 생성 등록 참조 오류: $id" }
        return body + mapOf("preDraw" to completion.getValue("preDraw"), "completedAt" to completion.getValue("completedAt"))
    }

    private fun userFiles(product: LotteryProduct): List<File> {
        val folder = userFolder(product)
        if (!folder.exists()) return emptyList()
        require(folder.isDirectory && folder.canonicalFile == folder.absoluteFile) { "직접 생성 기록 경로 오류: $product" }
        return requireNotNull(folder.listFiles()).toList()
    }

    private fun generationInputMatches(frozen: Map<String, Any?>, input: LotteryResearchInput, round: Int): Boolean {
        var before = input.through(round - 1)
        if (frozen["userRunId"] != null) {
            val original = LottoDesignRecordJson.objectValue(frozen.getValue("input"))
            val first = LottoDesignRecordJson.list(original.getValue("draws")).minOf { raw ->
                LottoDesignRecordJson.integer(LottoDesignRecordJson.objectValue(raw).getValue("roundNo"))
            }
            before = before.copy(lotto = before.lotto.filter { it.roundNo >= first }, pension = before.pension.filter { it.roundNo >= first })
        }
        return frozen["inputHash"] == LottoDesignRecordJson.hash(before.generationJson())
    }

    fun recorded(input: LotteryResearchInput, round: Int): Map<String, Any?>? {
        val file = File(File(root, input.product.name), "$round.json.gz")
        return if (file.exists()) read(file).takeIf { it["implementation"] in readableImplementations &&
            it["inputHash"] == LottoDesignRecordJson.hash(input.through(round - 1).generationJson()) } else null
    }

    fun eligible(input: LotteryResearchInput, round: Int): Boolean {
        val frozen = recorded(input, round) ?: return false
        return frozen["preDraw"] == true
    }

    suspend fun registerDrawComparison(input: LotteryResearchInput, frozen: Map<String, Any?>, round: Int,
        inputIsCurrent: suspend () -> Boolean): String? {
        val product = input.product
        require(frozen["product"] == product.name && frozen["preDraw"] == true &&
            LottoDesignRecordJson.integer(frozen["target"]) == round)
        val studies = if (product == LotteryProduct.LOTTO_645) listOf(DrawStudy.LOTTO_RANK_BANDS)
            else listOf(DrawStudy.PENSION_FREQUENCY, DrawStudy.PENSION_REUSE, DrawStudy.PENSION_SPREAD, DrawStudy.PENSION_TENS)
        return studies.mapNotNull { registerStudy(it, input, frozen, round, inputIsCurrent) }
            .takeIf { it.isNotEmpty() }?.joinToString("\n")
    }

    private suspend fun registerStudy(study: DrawStudy, input: LotteryResearchInput, frozen: Map<String, Any?>, round: Int,
        inputIsCurrent: suspend () -> Boolean): String? {
        val product = input.product
        val directory = File(root, product.name)
        val file = File(directory, "$round${study.fileSuffix}")
        val confirmation = File(directory, "$round${study.proofSuffix}")
        val deadline = lotteryEvaluationDeadline(product, round)
        return try {
            if (confirmation.exists()) {
                confirmedComparison(study, product, round, frozen)
                return null
            }
            require(now().isBefore(deadline)) { "추첨 전 등록 시간이 지났습니다." }
            val registration = if (file.exists()) read(file) else {
                val proposal = if (study == DrawStudy.LOTTO_FOUR) requireNotNull(MiddleFrequencyGapComparison.freezeFourBatches(frozen, round)) {
                    "원본 후보에 분산형 가점 사용·미사용 사전 묶음이 없습니다."
                } else {
                    val gap = frozen["middleGapStudy"]?.let(LottoDesignRecordJson::objectValue)
                    val role = gap?.get("referenceRole")?.let(LottoDesignRecordJson::string)
                        ?: if (adaptive.value(product) == (if (product == LotteryProduct.LOTTO_645) 64.0 else 0.5)) "candidate" else "baseline"
                    if (study == DrawStudy.PENSION_FREQUENCY) PensionShortlistComparison.freeze(frozen, input, round, role)
                    else withContext(Dispatchers.Default) {
                        val context = currentCoroutineContext()
                        if (study.upperPrize) UpperPrizeComparison.freeze(frozen, input, round, role) { context.ensureActive() }
                        else if (study == DrawStudy.PENSION_SPREAD) PensionShortlistComparison.freezeSpread(frozen, input, round, role) { context.ensureActive() }
                        else PensionShortlistComparison.freezeBatches(frozen, input, round, role) { context.ensureActive() }
                    }
                }
                val record = if (study.upperPrize) proposal + ("build" to withContext(Dispatchers.IO) { upperPrizeBuild }) else proposal
                write(file, record)
                record
            }
            require(inputIsCurrent()) { "생성 입력이 변경되었거나 결과가 이미 등록됐습니다." }
            val completedAt = now()
            require(completedAt.isBefore(deadline)) { "비교 목록 저장이 추첨 마감 전에 끝나지 않았습니다." }
            checkRegistration(study, frozen, registration, round)
            write(confirmation, mapOf("round" to round, "completedAt" to completedAt.toString(),
                "registrationHash" to LottoDesignRecordJson.hash(registration)))
            null
        } catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
        catch (error: Exception) {
            android.util.Log.e("LotteryCandidates", "product=$product round=$round study=$study phase=draw-comparison-freeze", error)
            "${round}회 ${study.label} 비교 보류 · ${error.message ?: error.javaClass.simpleName}"
        }
    }

    private fun checkRegistration(study: DrawStudy, frozen: Map<String, Any?>, registration: Map<String, Any?>, round: Int) {
        require(LottoDesignRecordJson.integer(registration["round"]) == round && registration["inputHash"] == frozen["inputHash"] &&
            registration["policy"] == study.policy)
        if (study == DrawStudy.LOTTO_FOUR) {
            val gap = LottoDesignRecordJson.objectValue(frozen.getValue("middleGapStudy"))
            require(registration["pairedRegistrationHash"] == gap.getValue("batchRegistrationHash"))
        } else if (study.upperPrize) {
            val role = LottoDesignRecordJson.string(registration.getValue("referenceRole"))
            require(registration["sourceHash"] == UpperPrizeComparison.sourceHash(frozen, role)) {
                "${round}회 ${study.label}의 기준 또는 무작위 대조군이 사전 기록과 다릅니다."
            }
        } else if (study == DrawStudy.PENSION_REUSE || study == DrawStudy.PENSION_SPREAD) PensionShortlistComparison.checkBatchSource(registration, frozen)
    }

    private fun confirmedComparison(study: DrawStudy, product: LotteryProduct, round: Int, frozen: Map<String, Any?>): Map<String, Any?>? {
        val directory = File(root, product.name)
        val file = File(directory, "$round${study.proofSuffix}")
        if (!file.exists()) {
            require(study == DrawStudy.LOTTO_FOUR || !File(directory, "$round${study.fileSuffix}").exists()) { "${round}회 ${study.label} 비교의 추첨 전 저장 완료를 확인할 수 없습니다." }
            return null
        }
        val proof = read(file)
        val registration = read(File(directory, "$round${study.fileSuffix}"))
        checkRegistration(study, frozen, registration, round)
        require(LottoDesignRecordJson.integer(proof["round"]) == round &&
            LocalDateTime.parse(LottoDesignRecordJson.string(proof["completedAt"])).isBefore(lotteryEvaluationDeadline(product, round)) &&
            proof["registrationHash"] == LottoDesignRecordJson.hash(registration)) { "${round}회 비교 목록의 사전 등록이 일치하지 않습니다." }
        return registration
    }

    suspend fun freeze(input: LotteryResearchInput, target: Int, destination: File? = null): Map<String, Any?> {
        val future = destination == null
        val file = destination ?: File(File(root, input.product.name), "$target.json.gz")
        if (file.exists()) return read(file).also {
            require(it["implementation"] in readableImplementations) { "고정 후보 구현을 확인할 수 없습니다: $target" }
            require(it["product"] == input.product.name && LottoDesignRecordJson.integer(it.getValue("target")) == target)
            require(it["inputHash"] == LottoDesignRecordJson.hash(input.generationJson())) { "고정 후보의 입력이 변경됐습니다: $target 회차" }
        }
        require(input.rounds().maxOrNull() == target - 1) { "후보 입력은 직전 회차까지 필요합니다: $target" }
        if (future) require(lotteryEvaluationNow().isBefore(lotteryEvaluationDeadline(input.product, target))) { "추첨 시각이 지나 후보를 사전 등록하지 않습니다: $target" }
        val started = File(requireNotNull(file.parentFile), "${file.name}.started.gz")
        require(!started.exists()) { "후보 생성 실패·중단 기록을 자동 재실행하지 않습니다: $target" }
        write(started, mapOf("target" to target, "implementation" to IMPLEMENTATION, "inputHash" to LottoDesignRecordJson.hash(input.generationJson())))
        val context = currentCoroutineContext()
        val trial = if (future) patterns.trial(input.product) else null
        val operatingModel = if (future) patterns.model(input.product) else LotteryPatternModel()
        val seed = 0x145B2L + target.toLong() * 1_000_003L
        val models = withContext(Dispatchers.Default) {
            val roles = buildList {
                addAll(listOf("baseline", "candidate", "control"))
                if (trial != null) addAll(listOf("patternBaseline", "patternCandidate"))
            }
            roles.associateWith { role ->
                context.ensureActive()
                val stages = mutableListOf<Map<String, Any?>>()
                val modelSeed = if (role == "control") -seed else seed
                val patternModel = if (role.startsWith("pattern")) LotteryPatternModel.from(trial?.get(
                    if (role.endsWith("Candidate")) "after" else "before")) else operatingModel
                val trialValue = trial?.get("operatingValue")?.let(LottoDesignRecordJson::decimal)
                if (role == "control") {
                    val random = Random(modelSeed)
                    val pool = linkedSetOf<String>()
                    val size = if (input.product == LotteryProduct.LOTTO_645) 12000 else 1000
                    while (pool.size < size) {
                        context.ensureActive()
                        pool += if (input.product == LotteryProduct.LOTTO_645) (1..45).shuffled(random).take(6).sorted().joinToString(",")
                        else random.nextInt(1_000_000).toString().padStart(6, '0')
                    }
                    val finalists = if (input.product == LotteryProduct.LOTTO_645) 260 else 200
                    stages += mapOf("pool" to pool.toList(), "allGroups" to (input.product == LotteryProduct.PENSION_720),
                        "ranked" to (0 until finalists).toList(),
                        "selected" to (0 until if (input.product == LotteryProduct.LOTTO_645) 5 else 4).toList())
                } else if (input.product == LotteryProduct.LOTTO_645) {
                    LottoNumberGenerator.generateTracked(input.lotto.sortedByDescending { it.roundNo }.map { it.numbers() },
                        modelSeed, target - 1, if (role.startsWith("pattern")) requireNotNull(trialValue)
                        else if (role == "baseline") 32.0 else 64.0, patternModel) { stages += it }
                } else {
                    generateTrackedPension(input.pension.sortedByDescending { it.roundNo }, modelSeed,
                        if (role.startsWith("pattern")) requireNotNull(trialValue) else if (role == "baseline") 1.0 else 0.5,
                        checkActive = { context.ensureActive() }, patternModel = patternModel) { stages += it }
                }
                mapOf("seed" to modelSeed.toString(), "stages" to stages)
            }
        }
        val sharedPools = linkedMapOf<String, Any?>()
        val compactModels = models.mapValues { (_, model) -> model + ("stages" to
            LottoDesignRecordJson.list(model.getValue("stages")).map { raw ->
                val stage = LottoDesignRecordJson.objectValue(raw)
                val pool = stage.getValue("pool")
                val hash = LottoDesignRecordJson.hash(pool)
                sharedPools[hash] = pool
                (stage - "pool") + ("poolRef" to hash)
            }) }
        val middleGap = if (future) withContext(Dispatchers.Default) {
            val lotto = input.product == LotteryProduct.LOTTO_645
            val plan = mapOf("policy" to MiddleFrequencyGapComparison.POLICY, "recordOnly" to true,
                "seed" to seed.toString()) + if (lotto) mapOf("lottoStrategyScope" to BALANCED_TRIAL_SCOPE) else emptyMap()
            try {
                val setting = adaptive.value(input.product) ?: if (lotto) 32.0 else 1.0
                val role = if (setting == (if (lotto) 64.0 else 0.5)) "candidate" else "baseline"
                val study = MiddleFrequencyGapComparison.prepare(input)
                val pairs = mutableListOf<Map<String, Any?>>()
                fun capture(stage: Map<String, Any?>) {
                    context.ensureActive()
                    val pool = stage.getValue("pool")
                    val hash = LottoDesignRecordJson.hash(pool)
                    val pair = study.freezeStage(stage, operatingModel, hash)
                    sharedPools.putIfAbsent(hash, pool)
                    pairs += pair
                }
                LottoDesignRecordJson.list(models.getValue(role).getValue("stages"))
                    .forEach { capture(LottoDesignRecordJson.objectValue(it)) }
                val evidence = plan + mapOf("referenceRole" to role, "operatingValue" to setting,
                    "eligible" to study.eligible.map { it.toList() }, "pairs" to pairs)
                if (lotto) {
                    // 전체 후보 압축·저장이 추첨 시각을 넘더라도 비교할 두 묶음은 먼저 확정돼 있어야 한다.
                    val batches = pairs.map { it.filterKeys { key -> key in setOf("group", "poolRef", "gapBatch") } }
                    val registration = mapOf("target" to target, "seed" to seed.toString(), "pairs" to batches,
                        "inputHash" to LottoDesignRecordJson.hash(input.generationJson()))
                    withContext(Dispatchers.IO) { write(File(file.parentFile, "$target.gap-batches.gz"), registration) }
                    val completedAt = now()
                    require(completedAt.isBefore(lotteryEvaluationDeadline(input.product, target))) { "${target}회 자동 비교 묶음의 추첨 전 저장 시간이 지났습니다." }
                    evidence + mapOf("batchRegistrationHash" to LottoDesignRecordJson.hash(registration), "batchRegisteredAt" to completedAt.toString())
                } else evidence
            } catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
            catch (error: Exception) {
                android.util.Log.e("LotteryCandidates", "product=${input.product} round=$target phase=middle-gap-freeze", error)
                plan + ("error" to (error.message ?: error.javaClass.simpleName))
            }
        } else null
        val body = mapOf("implementation" to IMPLEMENTATION, "product" to input.product.name, "target" to target,
            "createdAt" to Instant.now().toString(), "preDraw" to future,
            "patternTrialId" to trial?.get("trialId"), "patternTrial" to trial, "operatingModel" to operatingModel.json(),
            "input" to input.generationJson(), "inputHash" to LottoDesignRecordJson.hash(input.generationJson()),
            "apkHash" to LottoDesignRecordJson.hash(File(app.applicationInfo.sourceDir).readBytes()),
            "splitApkHashes" to app.applicationInfo.splitSourceDirs.orEmpty().map { LottoDesignRecordJson.hash(File(it).readBytes()) },
            "settings" to listOf(if (input.product == LotteryProduct.LOTTO_645) 32.0 else 1.0,
                if (input.product == LotteryProduct.LOTTO_645) 64.0 else 0.5).map { LotteryAdaptiveSettings.configurationFor(input.product, it) },
            "historyPresenceGuaranteed" to false, "pools" to sharedPools, "models" to compactModels,
            "middleGapStudy" to middleGap)
        context.ensureActive()
        if (future) require(lotteryEvaluationNow().isBefore(lotteryEvaluationDeadline(input.product, target))) { "후보 생성 중 추첨 시각이 지났습니다: $target" }
        write(file, body)
        return body
    }

    fun evaluate(frozen: Map<String, Any?>, input: LotteryResearchInput, round: Int): Map<String, Any?> {
        require(frozen["product"] == input.product.name && LottoDesignRecordJson.integer(frozen.getValue("target")) == round)
        require(generationInputMatches(frozen, input, round)) { "평가 입력이 고정 당시와 다릅니다: $round" }
        val lotto = input.product == LotteryProduct.LOTTO_645
        val lottoDraw = if (lotto) input.lotto.single { it.roundNo == round } else null
        val pensionDraw = if (lotto) null else input.pension.single { it.roundNo == round }
        val target = lottoDraw?.numbers()?.sorted()?.joinToString(",") ?: requireNotNull(pensionDraw).winningNumber
        val legacy = frozen["implementation"] == LEGACY_IMPLEMENTATION
        val legacyAllGroups = pensionDraw != null && legacyPensionAllGroups(frozen)
        val targetNumbers = target.split(',').toSet()
        fun matches(number: String): Int = if (input.product == LotteryProduct.LOTTO_645)
            number.split(',').count { it in targetNumbers }
        else number.reversed().zip(target.reversed()).takeWhile { (a, b) -> a == b }.size
        val threshold = if (input.product == LotteryProduct.LOTTO_645) 3 else 2
        val models = LottoDesignRecordJson.objectValue(frozen.getValue("models"))
        val metrics = models.mapValues { (role, value) ->
            val pools = LottoDesignRecordJson.list(LottoDesignRecordJson.objectValue(value).getValue("stages")).map { raw ->
                val stage = LottoDesignRecordJson.objectValue(raw)
                val storedPool = stage["pool"] ?: LottoDesignRecordJson.objectValue(frozen.getValue("pools")).getValue(LottoDesignRecordJson.string(stage.getValue("poolRef"))).also {
                    require(LottoDesignRecordJson.hash(it) == stage["poolRef"]) { "후보 풀 참조 오류: $round" }
                }
                val pool = LottoDesignRecordJson.list(storedPool).map(LottoDesignRecordJson::string)
                require(pool.distinct().size == pool.size) { "후보 중복 오류: $round" }
                val matchValues = pool.map(::matches)
                val matchCache = pool.zip(matchValues).toMap()
                fun ids(key: String) = LottoDesignRecordJson.list(stage.getValue(key)).map(LottoDesignRecordJson::integer).also { ids ->
                    require(ids.distinct().size == ids.size && ids.all { it in pool.indices }) { "후보 단계 참조 오류: $round" }
                }
                val ranked = ids("ranked"); val selected = ids("selected")
                val portfolio = lotto && role == "user" && stage["portfolioPolicy"] == LottoBatchCoverage.PORTFOLIO_POLICY
                val fullSelection = portfolio && stage["strategy"] == "DIVERSIFIED"
                require(!portfolio || selected.size == LottoBatchCoverage.PORTFOLIO_SIZE)
                require(fullSelection || selected.all { it in ranked })
                fun metric(numbers: List<String>): Map<String, Any?> {
                    require(numbers.isNotEmpty())
                    val counts = numbers.map { matchCache.getValue(it) }
                    return mapOf("count" to numbers.size, "exact" to (target in numbers), "rate" to counts.count { it >= threshold }.toDouble() / counts.size,
                        "secondary" to counts.average(), "matchCounts" to (0..6).map { n -> counts.count { it == n } })
                }
                val ordered = stage["order"]?.let { LottoDesignRecordJson.list(it).map(LottoDesignRecordJson::integer) }
                val allScores = stage["allScores"]?.let(LottoDesignRecordJson::list)
                val reasons = stage["selectionReasons"]?.let(LottoDesignRecordJson::objectValue).orEmpty()
                val positions = ordered?.withIndex()?.associate { it.value to it.index + 1 }.orEmpty()
                val rankedSet = ranked.toSet()
                val selectedSet = selected.toSet()
                val reserved = stage["reservedIndices"]?.let { ids("reservedIndices").toSet() }.orEmpty()
                fun lostAtRanking(index: Int) = !fullSelection && index !in rankedSet
                val shortlist = if (portfolio && frozen["preDraw"] == true) LottoRoundPortfolio.assessShortlist(stage,
                    LottoDesignRecordJson.objectValue(frozen.getValue("portfolio")), matchValues, rankedSet) else null
                val lostHits = pool.indices.filter { matchValues[it] >= threshold && it !in selectedSet }
                val patternGroups = pool.indices.flatMap { index ->
                    LotteryPatternModel.keys(pool[index], input.product == LotteryProduct.LOTTO_645).map { it to index }
                }.groupBy({ it.first }, { it.second })
                val patternOutcomes = patternGroups.mapValues { (_, indices) ->
                    val hitIndices = indices.filter { matchValues[it] >= threshold }
                    mapOf("count" to indices.size, "hits" to hitIndices.size,
                        "rankingLostHits" to hitIndices.count(::lostAtRanking),
                        "selectionLostHits" to hitIndices.count { !lostAtRanking(it) && it !in selectedSet })
                }
                val rankingBasis = stage["rankingBasis"]
                val hasPensionCompressionOrder = isPensionCompressionOrder(rankingBasis)
                val cutoff = if (hasPensionCompressionOrder) null else ranked.lastOrNull()?.let { index -> allScores?.get(index)?.let(LottoDesignRecordJson::list)?.firstOrNull() }
                val diagnostics = if (allScores == null) null else mapOf(
                    "scoreColumns" to stage["scoreColumns"], "cutoffScore" to cutoff,
                    "rankingLostHits" to lostHits.count(::lostAtRanking),
                    "selectionLostHits" to lostHits.count { !lostAtRanking(it) },
                    "randomWithinPool" to metric(pool.indices.shuffled(Random(round.toLong())).take(ranked.size).map { pool[it] }),
                    "examples" to lostHits.sortedByDescending { matchValues[it] }.take(10).map { index -> mapOf(
                        "number" to pool[index], "rank" to positions[index], "matches" to matchValues[index],
                        "scores" to allScores[index], "cutoffScore" to cutoff,
                        "reason" to if (lostAtRanking(index)) stage["rankingReason"] ?: "종합 점수 상위 260개에서 제외"
                            else if (index in reserved) "이미 확보한 추천과 같은 조합"
                            else if (portfolio) "당첨 구간 겹침을 줄인 20게임에 들지 않음" else when (reasons[index.toString()]) {
                            "PAIR_OVERLAP" -> "최종 게임과 번호 중복 한도 초과"
                            "NUMBER_REUSE" -> "번호 재사용 한도 초과"
                            "DIVERSITY_ADJUSTED_SCORE" -> "분산 보정 후 선택 점수에서 밀림"
                            "EXACT_BATCH_COVERAGE" -> "당첨 확률로 고른 최종 5게임 묶음에 포함되지 않음"
                            "DUPLICATE_TWO_DIGIT_SUFFIX" -> "같은 묶음의 다른 번호와 끝 두 자리가 겹침"
                            "LAST_DIGIT_REUSE" -> "끝자리 재사용이 더 많음"
                            "LAST_DIGIT_WEIGHTED_DRAW" -> "끝자리 가중 추첨에서 제외"
                            "WITHIN_LAST_DIGIT_DRAW" -> "같은 끝자리 후보 내 추첨에서 제외"
                            "WITHIN_LAST_DIGIT_SUFFIX_DRAW" -> "같은 끝자리 후보 중 최근 78회 끝 두 자리 빈도를 반영한 추첨에서 제외"
                            "UNIFORM_FINAL_DRAW" -> "최종 후보 간 균등 추첨에서 뽑히지 않음"
                            "LAST_DIGIT_TREND_DRAW" -> "최근 26회와 앞선 52회의 빈도 차이를 반영한 끝자리 추첨에서 뽑히지 않음"
                            "LAST_DIGIT_WAIT_DRAW" -> "마지막 출현 이후 경과 회차를 반영한 끝자리 추첨에서 뽑히지 않음"
                            else -> "과거 기록에 선택 사유 없음"
                        },
                        "patterns" to LotteryPatternModel.keys(pool[index], input.product == LotteryProduct.LOTTO_645)) },
                    "exactRank" to pool.indexOf(target).takeIf { it >= 0 }?.let { positions[it] })
                val prizes = prizeDiagnostics(pool, matchValues, ranked, selectedSet, stage, role, lottoDraw, pensionDraw,
                    legacy, legacyAllGroups)
                val coverage = stage["batchCoverage"] ?: if (lotto && stage["mode"] == "PRECISE" &&
                    frozen["implementation"] in listOf(LEGACY_IMPLEMENTATION, PREVIOUS_IMPLEMENTATION) &&
                    ranked.size == 260 && selected.size == 5) {
                    val replay = LottoBatchCoverage.select(ranked.map { LottoBatchCoverage.mask(pool[it].split(',').map(String::toInt)) },
                        selected.map(ranked::indexOf), 2)
                    mapOf("policy" to LottoBatchCoverage.POLICY, "total" to LottoBatchCoverage.TOTAL, "replay" to true,
                        "before" to replay.previousWins, "after" to replay.selectedWins, "previousSelected" to selected,
                        "proposedSelected" to replay.indices.map(ranked::get))
                } else null
                mapOf("generated" to metric(pool), "ranked" to metric(ranked.map { pool[it] }),
                    "batchCoverage" to coverage, "suffixComparison" to stage["suffixComparison"],
                    "prizes" to prizes, "strategy" to stage["strategy"], "mode" to stage["mode"],
                    "diagnostics" to diagnostics,
                    "patternOutcomes" to patternOutcomes,
                    "selected" to metric(selected.map { pool[it] }), "selectedNumbers" to selected.map { pool[it] },
                    "exactLoss" to pool.indexOf(target).let { index -> when {
                        index < 0 -> "NOT_IN_POOL"
                        index in selectedSet -> "RETAINED"
                        lostAtRanking(index) -> "RANKING"
                        else -> "SELECTION"
                    } }) + (shortlist?.let { mapOf("shortlistComparison" to it) } ?: emptyMap()) +
                    (stage["frequencyPoolStudy"]?.takeIf { portfolio && frozen["preDraw"] == true }?.let {
                        mapOf("frequencyPoolStudy" to LottoFrequencyPoolStudy.result(it, requireNotNull(lottoDraw)).json())
                    } ?: emptyMap()) +
                    (stage["selectionRangeStudy"]?.takeIf { portfolio && frozen["preDraw"] == true }?.let {
                        val study = LottoSelectionRangeStudy.from(it)
                        mapOf("selectionRangeStudy" to study.assess(requireNotNull(lottoDraw), pool::get).json())
                    } ?: emptyMap()) +
                    (stage["firstFour"]?.takeIf { portfolio && frozen["preDraw"] == true }?.let {
                        mapOf("firstFour" to LottoRoundPortfolio.assessFirstFour(it, requireNotNull(lottoDraw)))
                    } ?: emptyMap()) +
                    (if (portfolio) mapOf("portfolioPolicy" to stage["portfolioPolicy"]) else emptyMap()) +
                    (stage["gapBatch"]?.takeIf { frozen["preDraw"] == true }?.let {
                        val draw = requireNotNull(lottoDraw)
                        mapOf("gapBatch" to MiddleFrequencyGapComparison.assessBatch(it, draw)) +
                            (stage["otherGapBatches"]?.let { others -> mapOf("otherGapBatches" to
                                LottoDesignRecordJson.list(others).map { batch -> MiddleFrequencyGapComparison.assessBatch(batch, draw) }) }
                                ?: emptyMap())
                    } ?: emptyMap())
            }
            val final = pools.map { LottoDesignRecordJson.objectValue(it.getValue("selected")) }
            val total = final.sumOf { LottoDesignRecordJson.integer(it.getValue("count")) }
            fun mean(key: String) = final.sumOf { LottoDesignRecordJson.decimal(it.getValue(key)) * LottoDesignRecordJson.integer(it.getValue("count")) } / total
            val completeBatch = total == (if (lotto) 5 else 4)
            require(frozen["implementation"] != IMPLEMENTATION || role == "user" || completeBatch) { "$round 회 $role 최종 추천 묶음이 불완전합니다." }
            val batchHit = if (completeBatch) {
                if (final.any { LottoDesignRecordJson.decimal(it.getValue("rate")) > 0.0 }) 1 else 0
            } else null
            mapOf("stages" to pools, "rate" to mean("rate"), "secondary" to mean("secondary"), "batchHit" to batchHit)
        }
        val result = mutableMapOf<String, Any?>("round" to round, "preDraw" to frozen["preDraw"],
            "patternTrialId" to frozen["patternTrialId"], "evaluationPolicy" to LotteryAdaptiveSettings.POLICY,
            "candidateImplementation" to frozen["implementation"], "operatingModel" to frozen["operatingModel"],
            "candidateHash" to LottoDesignRecordJson.hash(frozen), "target" to target,
            "targetDataHash" to LottoDesignRecordJson.hash(input.through(round).generationJson()), "models" to metrics)
        frozen["middleGapStudy"]?.let { raw ->
            val study = LottoDesignRecordJson.objectValue(raw)
            val evidence = study - "pairs"
            result["middleGapResult"] = try {
                require(study["policy"] == MiddleFrequencyGapComparison.POLICY && study["recordOnly"] == true && frozen["preDraw"] == true)
                if (study["error"] != null) evidence else {
                    val pools = LottoDesignRecordJson.objectValue(frozen.getValue("pools"))
                    val pairs = LottoDesignRecordJson.list(study.getValue("pairs")).map { value ->
                        val pair = LottoDesignRecordJson.objectValue(value)
                        val ref = LottoDesignRecordJson.string(pair.getValue("poolRef"))
                        val pool = LottoDesignRecordJson.list(pools.getValue(ref))
                        require(LottoDesignRecordJson.hash(pool) == ref) { "${round}회 가점 비교의 후보 풀 참조 오류" }
                        MiddleFrequencyGapComparison.outcome(pair, pool, input, round)
                    }
                    val groups = if (lotto) when (study["lottoStrategyScope"]) {
                        BALANCED_TRIAL_SCOPE -> listOf("BALANCED")
                        null -> listOf("BALANCED", "DIVERSIFIED")
                        else -> error("${round}회 가점 시험의 로또 전략 범위를 확인할 수 없습니다.")
                    } else listOf("APPEARED", "APPEARED_SECOND", "COLD_MIX", "COLD_MIX_SECOND")
                    require(pairs.map { it["group"] } == groups) { "${round}회 중간 빈도 가점 시험의 전략 또는 유형 누락" }
                    evidence + ("pairs" to pairs)
                }
            } catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
            catch (error: Exception) {
                android.util.Log.e("LotteryCandidates", "product=${input.product} round=$round phase=middle-gap-evaluation", error)
                evidence + ("error" to (error.message ?: error.javaClass.simpleName))
            }
        }
        metrics.forEach { (role, metric) ->
            result[role + "Rate"] = metric.getValue("rate")
            result[role + "Secondary"] = metric.getValue("secondary")
            result[role + "BatchHit"] = metric.getValue("batchHit")
        }
        if (lottoDraw != null && frozen["preDraw"] == true && "control" in metrics && "userRunId" !in frozen) {
            try {
                confirmedComparison(DrawStudy.LOTTO_FOUR, input.product, round, frozen)?.let { registration ->
                    val hits = MiddleFrequencyGapComparison.fourBatchHits(registration, lottoDraw)
                    val control = metrics.getValue("control")
                    val stage = LottoDesignRecordJson.objectValue(LottoDesignRecordJson.list(control.getValue("stages")).single())
                    require(LottoDesignRecordJson.objectValue(registration.getValue("games"))["control"] == stage["selectedNumbers"] &&
                        (if (hits.getValue("control")) 1 else 0) == control["batchHit"]) {
                        "${round}회 비교 묶음이 사전 등록한 기존 무작위 5게임과 일치하지 않습니다."
                    }
                    result["fourWayResult"] = mapOf("policy" to MiddleFrequencyGapComparison.DISJOINT_POLICY,
                        "registrationHash" to LottoDesignRecordJson.hash(registration), "hits" to hits)
                }
            } catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
            catch (error: Exception) {
                android.util.Log.e("LotteryCandidates", "round=$round phase=four-way-evaluation", error)
                result["fourWayError"] = error.message ?: error.javaClass.simpleName
            }
        }
        if (pensionDraw != null && frozen["preDraw"] == true && "control" in metrics && "userRunId" !in frozen) {
            try {
                confirmedComparison(DrawStudy.PENSION_FREQUENCY, input.product, round, frozen)?.let { registration ->
                    result["pensionShortlistResult"] = PensionShortlistComparison.evaluate(registration, frozen, target)
                }
            } catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
            catch (error: Exception) {
                android.util.Log.e("LotteryCandidates", "round=$round phase=pension-shortlist-evaluation", error)
                result["pensionShortlistError"] = error.message ?: error.javaClass.simpleName
            }
            try {
                confirmedComparison(DrawStudy.PENSION_REUSE, input.product, round, frozen)?.let { registration ->
                    val role = LottoDesignRecordJson.string(registration.getValue("referenceRole"))
                    val baseline = metrics.getValue(role)
                    val stages = LottoDesignRecordJson.list(baseline.getValue("stages")).map(LottoDesignRecordJson::objectValue)
                    val selected = stages.flatMap { LottoDesignRecordJson.list(it.getValue("selectedNumbers")) }
                    val hits = PensionShortlistComparison.batchHits(registration, target)
                    require(LottoDesignRecordJson.objectValue(registration.getValue("games"))["fresh"] == selected &&
                        (if (hits.getValue("fresh")) 1 else 0) == baseline["batchHit"]) { "${round}회 매번 생성한 4번호의 사전 기록이 일치하지 않습니다." }
                    result["pensionReuseResult"] = buildMap<String, Any?> {
                        put("policy", DrawStudy.PENSION_REUSE.policy)
                        put("registrationHash", LottoDesignRecordJson.hash(registration))
                        put("hits", hits)
                        PensionShortlistComparison.assessCoverage(registration, target)?.let { put("suffixCoverage", it) }
                    }
                }
            } catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
            catch (error: Exception) {
                android.util.Log.e("LotteryCandidates", "round=$round phase=pension-reuse-evaluation", error)
                result["pensionReuseError"] = error.message ?: error.javaClass.simpleName
            }
            try {
                confirmedComparison(DrawStudy.PENSION_SPREAD, input.product, round, frozen)?.let { registration ->
                    result["pensionSpreadResult"] = PensionShortlistComparison.evaluateSpread(registration, target)
                }
            } catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
            catch (error: Exception) {
                android.util.Log.e("LotteryCandidates", "round=$round phase=pension-spread-evaluation", error)
                result["pensionSpreadError"] = error.message ?: error.javaClass.simpleName
            }
        }
        if (frozen["preDraw"] == true && "control" in metrics && "userRunId" !in frozen) {
            val study = if (lotto) DrawStudy.LOTTO_RANK_BANDS else DrawStudy.PENSION_TENS
            try {
                confirmedComparison(study, input.product, round, frozen)?.let { registration ->
                    result["upperPrizeResult"] = UpperPrizeComparison.assess(registration, frozen, ::matches)
                }
            } catch (cancelled: kotlinx.coroutines.CancellationException) { throw cancelled }
            catch (error: Exception) {
                android.util.Log.e("LotteryCandidates", "product=${input.product} round=$round phase=upper-prize-evaluation", error)
                result["upperPrizeError"] = error.message ?: error.javaClass.simpleName
            }
        }
        return result
    }

    fun evaluatePending(input: LotteryResearchInput): List<Int> {
        val held = mutableListOf<Int>()
        val directory = File(root, input.product.name)
        if (!directory.exists()) return held
        require(directory.isDirectory && directory.canonicalFile == directory.absoluteFile)
        for (file in requireNotNull(directory.listFiles()).filter { it.name.matches(Regex("[0-9]+\\.json\\.gz")) }.sortedBy { it.name }) {
            val round = file.name.substringBefore('.').toInt()
            if (round !in input.rounds()) continue
            val frozen = read(file)
            if (frozen["implementation"] !in readableImplementations || frozen["inputHash"] != LottoDesignRecordJson.hash(input.through(round - 1).generationJson())) {
                android.util.Log.w("LotteryCandidates", "product=${input.product} round=$round phase=evaluation held: implementation/input changed")
                held += round
                continue
            }
            val evaluation = File(directory, "$round-${LottoDesignRecordJson.hash(input.through(round).generationJson())}$EVALUATION_SUFFIX")
            if (evaluation.exists()) { read(evaluation); continue }
            write(evaluation, evaluate(frozen, input, round))
        }
        return held
    }

    fun evaluations(input: LotteryResearchInput): List<Map<String, Any?>> {
        val folder = File(root, input.product.name)
        if (!folder.exists()) return emptyList()
        return requireNotNull(folder.listFiles()).filter { it.name.endsWith(EVALUATION_SUFFIX) }.map(::read).filter { result ->
            val round = LottoDesignRecordJson.integer(result.getValue("round"))
            round in input.rounds() && result["targetDataHash"] == LottoDesignRecordJson.hash(input.through(round).generationJson()) &&
                recorded(input, round)?.let { result["candidateHash"] == LottoDesignRecordJson.hash(it) } == true
        } + userEvaluations(input)
    }

    fun canFreeze(input: LotteryResearchInput, round: Int): Boolean {
        val directory = File(root, input.product.name)
        if (File(directory, "$round.json.gz").exists()) return recorded(input, round) != null
        return !File(directory, "$round.json.gz.started.gz").exists()
    }

    fun canRegisterTrial(product: LotteryProduct, firstRound: Int): Boolean {
        val folder = File(root, product.name)
        return now().isBefore(lotteryEvaluationDeadline(product, firstRound)) &&
            !File(folder, "$firstRound.json.gz").exists() && !File(folder, "$firstRound.json.gz.started.gz").exists()
    }

    private fun legacyPensionAllGroups(frozen: Map<String, Any?>): Boolean {
        if (frozen["implementation"] != LEGACY_IMPLEMENTATION) return false
        val settings = when (val saved = frozen["settings"]) {
            is String -> listOf(saved)
            is List<*> -> saved.filterIsInstance<String>()
            else -> emptyList()
        }
        return settings.isNotEmpty() && settings.all { config ->
            val groups = org.json.JSONObject(config).optJSONArray("purchaseGroups")
            groups != null && (0 until groups.length()).map { groups.getInt(it) }.toSet() == (1..5).toSet()
        }
    }

    private fun write(file: File, body: Map<String, Any?>) {
        val parent = requireNotNull(file.parentFile)
        require(parent.isDirectory || parent.mkdirs()) { "후보 기록 폴더 생성 실패" }
        require(parent.canonicalFile == parent.absoluteFile) { "후보 기록 저장 경로가 실제 경로와 다릅니다: ${file.name}" }
        val record = body + ("recordHash" to LottoDesignRecordJson.hash(body))
        val bytes = ByteArrayOutputStream().use { buffer ->
            GZIPOutputStream(buffer).use { it.write(LottoDesignRecordJson.encode(record).toByteArray(Charsets.UTF_8)) }; buffer.toByteArray()
        }
        try {
            LottoDesignRunStore.writeImmutable(file, bytes)
        } finally {
            archiveWrites.incrementAndGet()
        }
    }

    private fun read(file: File): Map<String, Any?> {
        require(file.isFile && file.canonicalFile == file.absoluteFile) { "후보 기록 파일이 없거나 경로가 유효하지 않습니다: ${file.name}" }
        val value = GZIPInputStream(file.inputStream()).use { LottoDesignRecordJson.decode(it.readBytes()) }
        require(value["recordHash"] == LottoDesignRecordJson.hash(value - "recordHash")) { "후보 기록 무결성 오류: ${file.name}" }
        return value - "recordHash"
    }

    companion object {
        const val PENSION_ROUND_POOL = "pension-round-pool-v1"
        const val PENSION_UNIFORM_SHUFFLE = "UNIFORM_SHUFFLE"
        const val PENSION_LAST_DIGIT_PREFIX_EXTREMES = "LAST_DIGIT_PREFIX_EXTREMES"
        const val PENSION_LAST_DIGIT_PREFIX_SPREAD = "LAST_DIGIT_PREFIX_SPREAD"
        internal fun isPensionCompressionOrder(basis: Any?): Boolean =
            basis == PENSION_UNIFORM_SHUFFLE || basis == PENSION_LAST_DIGIT_PREFIX_EXTREMES ||
                basis == PENSION_LAST_DIGIT_PREFIX_SPREAD
        private val archiveWrites = java.util.concurrent.atomic.AtomicLong()
        const val IMPLEMENTATION = "exact-batch-coverage-v6"
        private const val PREVIOUS_IMPLEMENTATION = "prize-stage-batch-selection-v5"
        private const val LEGACY_IMPLEMENTATION = "final-selection-pattern-diagnostics-v4"
        private val readableImplementations = listOf(IMPLEMENTATION, PREVIOUS_IMPLEMENTATION, LEGACY_IMPLEMENTATION)
        private const val EVALUATION_SUFFIX = "-coverage-v6.evaluation.gz"
        private val userRecordsGate = Any()
        private val USER_RECORD_NAME = Regex("[0-9]+-[0-9a-f-]{36}\\.json\\.gz")
    }
}
