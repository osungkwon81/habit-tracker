package com.habittracker.data.lotto

import android.content.Context
import com.habittracker.ui.lotto.PENSION_CASE36_PIPELINE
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

    fun summary(product: LotteryProduct): String? {
        val directory = File(root, product.name)
        if (!directory.exists()) return null
        val automatic = requireNotNull(directory.listFiles()).filter { it.name.endsWith(".evaluation.gz") }.maxByOrNull { it.lastModified() }
        val userSummary = synchronized(userRecordsGate) {
            val folder = File(directory, "user")
            folder.listFiles()?.filter { it.name.endsWith(".evaluation.gz") }?.maxByOrNull { it.lastModified() }
                ?.let { summarize(read(it), product, "직접 생성 후보") }
        }
        return listOfNotNull(automatic?.let { summarize(read(it), product, "자동 비교 후보") }, userSummary)
            .takeIf { it.isNotEmpty() }?.joinToString("\n\n")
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
        val uniform = stages.singleOrNull()?.get("prizes")?.let(LottoDesignRecordJson::objectValue)
            ?.get("rankingBasis") == PENSION_UNIFORM_SHUFFLE
        val lost = diagnostics.sumOf { LottoDesignRecordJson.integer(it.getValue("rankingLostHits")) }
        val examples = diagnostics.flatMap { LottoDesignRecordJson.list(it.getValue("examples")) }
            .take(3).joinToString("\n") { raw ->
                val row = LottoDesignRecordJson.objectValue(raw)
                val columns = diagnostics.firstNotNullOfOrNull { it["scoreColumns"] }?.let(LottoDesignRecordJson::list).orEmpty()
                val scores = LottoDesignRecordJson.list(row.getValue("scores"))
                val details = columns.zip(scores).joinToString { (name, score) -> "$name=$score" }
                val position = if (uniform) "추첨 순번 ${row["rank"]}" else "${row["rank"]}위"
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
        val userDetails = if (result["observationSource"] == "user") "\n${result["source"]} · ${result["generatedAt"]} · 생성 번호 " +
            stages.flatMap { LottoDesignRecordJson.list(it.getValue("selectedNumbers")) }.joinToString(" / ") else ""
        return "${result["round"]}회 $label · $eligibility · 기준 이상 일치: 전체 ${hits("generated")} → 압축 ${hits("ranked")} → 최종 ${hits("selected")}개$userDetails$coverageText" +
            if (diagnostics.isEmpty()) "\n과거 기록에는 항목별 탈락 점수가 없습니다." else "\n${if (uniform) "균등 압축" else "순위"} 탈락 ${lost}개\n$examples"
    }

    suspend fun recordUserGeneration(input: LotteryResearchInput, generationInputHash: String, configJson: String,
        source: String, seed: Long, startedAt: LocalDateTime, stages: List<Map<String, Any?>>, resultAlreadyKnown: Boolean): String =
        withContext(Dispatchers.IO) {
            val coroutine = currentCoroutineContext()
            synchronized(userRecordsGate) {
                require(stages.isNotEmpty()) { "직접 생성 후보 기록이 없습니다: ${input.product}" }
                val target = requireNotNull(input.rounds().maxOrNull()) + 1
                val recordedAt = now()
                val pensionPool = input.product == LotteryProduct.PENSION_720 &&
                    org.json.JSONObject(configJson).optString("roundPool") == PENSION_ROUND_POOL
                val id = if (pensionPool) pensionPoolId(target, source, generationInputHash) else "$target-${UUID.randomUUID()}"
                if (pensionPool) {
                    val stage = stages.single()
                    val uniform = stage["rankingBasis"] == PENSION_UNIFORM_SHUFFLE
                    require(uniform == (org.json.JSONObject(configJson).optString("candidatePipelineId") == PENSION_CASE36_PIPELINE)) {
                        "${target}회 $source 압축 방식이 생성 설정과 다릅니다."
                    }
                    if (uniform) {
                        val pool = LottoDesignRecordJson.list(stage.getValue("pool"))
                        fun indices(key: String) = LottoDesignRecordJson.list(stage.getValue(key)).map(LottoDesignRecordJson::integer)
                        val order = indices("order")
                        val ranked = indices("ranked")
                        require(pool.size == 250 && pool.toSet().size == pool.size && order.size == pool.size &&
                            order.toSet() == pool.indices.toSet() && ranked == order.take(50) && indices("selected").single() in ranked &&
                            LottoDesignRecordJson.list(stage.getValue("rankedColdPriorities")).size == ranked.size) {
                            "${target}회 $source 균등 추첨 순서와 압축·최종 후보가 일치하지 않습니다."
                        }
                    }
                }
                val deadline = lotteryEvaluationDeadline(input.product, target)
                val body = mapOf("implementation" to IMPLEMENTATION, "userFormatVersion" to 1,
                    "product" to input.product.name, "target" to target, "userRunId" to id,
                    "source" to source, "seed" to seed.toString(), "startedAt" to startedAt.toString(),
                    "createdAt" to recordedAt.toString(), "generationInputHash" to generationInputHash,
                    "preDraw" to (!resultAlreadyKnown && !recordedAt.isBefore(startedAt) && startedAt.isBefore(deadline) && recordedAt.isBefore(deadline)),
                    "input" to input.generationJson(), "inputHash" to LottoDesignRecordJson.hash(input.generationJson()),
                    "settings" to configJson, "historyPresenceGuaranteed" to false,
                    "models" to mapOf("user" to mapOf("seed" to seed.toString(), "stages" to stages)))
                coroutine.ensureActive()
                write(File(userFolder(input.product), "$id.json.gz"), body)
                coroutine.ensureActive()
                val completedAt = now()
                write(File(userFolder(input.product), "$id.committed.gz"), mapOf("candidateHash" to LottoDesignRecordJson.hash(body),
                    "completedAt" to completedAt.toString(),
                    "preDraw" to (body["preDraw"] == true && !completedAt.isBefore(recordedAt) && completedAt.isBefore(deadline))))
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
            val firstIssue = stage["rankingBasis"] == PENSION_UNIFORM_SHUFFLE && (newPool || shown.isEmpty() || with(LottoDesignRecordJson) {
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
            number
        }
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
                if (trial != null && trial["scoreStrategy"] != "DIVERSIFIED") addAll(listOf("patternBaseline", "patternCandidate"))
                if (trial != null && input.product == LotteryProduct.LOTTO_645 && trial["scoreStrategy"] != "BALANCED")
                    addAll(listOf("patternDiversifiedBaseline", "patternDiversifiedCandidate"))
            }
            roles.associateWith { role ->
                context.ensureActive()
                val stages = mutableListOf<Map<String, Any?>>()
                val modelSeed = if (role == "control") -seed else seed
                val patternModel = if (role.startsWith("pattern")) LotteryPatternModel.from(trial?.get(
                    if (role.endsWith("Candidate")) "after" else "before")) else operatingModel
                val operatingValue = trial?.get("operatingValue")?.let(LottoDesignRecordJson::decimal)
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
                } else if (role.startsWith("patternDiversified")) {
                    LottoNumberGenerator.generateDiversified(input.lotto.sortedByDescending { it.roundNo }.map { it.numbers() },
                        mode = LottoGenerationMode.PRECISE, seed = modelSeed, historyThroughRound = target - 1,
                        patternModel = patternModel, recordStages = { stages += it })
                } else if (input.product == LotteryProduct.LOTTO_645) {
                    LottoNumberGenerator.generateTracked(input.lotto.sortedByDescending { it.roundNo }.map { it.numbers() },
                        modelSeed, target - 1, if (role.startsWith("pattern")) requireNotNull(operatingValue)
                        else if (role == "baseline") 32.0 else 64.0, patternModel) { stages += it }
                } else {
                    generateTrackedPension(input.pension.sortedByDescending { it.roundNo }, modelSeed,
                        if (role.startsWith("pattern")) requireNotNull(operatingValue) else if (role == "baseline") 1.0 else 0.5,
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
        val body = mapOf("implementation" to IMPLEMENTATION, "product" to input.product.name, "target" to target,
            "createdAt" to Instant.now().toString(), "preDraw" to future,
            "patternTrialId" to trial?.get("trialId"), "patternTrial" to trial, "operatingModel" to operatingModel.json(),
            "input" to input.generationJson(), "inputHash" to LottoDesignRecordJson.hash(input.generationJson()),
            "apkHash" to LottoDesignRecordJson.hash(File(app.applicationInfo.sourceDir).readBytes()),
            "splitApkHashes" to app.applicationInfo.splitSourceDirs.orEmpty().map { LottoDesignRecordJson.hash(File(it).readBytes()) },
            "settings" to listOf(if (input.product == LotteryProduct.LOTTO_645) 32.0 else 1.0,
                if (input.product == LotteryProduct.LOTTO_645) 64.0 else 0.5).map { LotteryAdaptiveSettings.configurationFor(input.product, it) },
            "historyPresenceGuaranteed" to false, "pools" to sharedPools, "models" to compactModels)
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
        val legacyAllGroups = if (legacy && pensionDraw != null) {
            val settings = when (val saved = frozen["settings"]) {
                is String -> listOf(saved)
                is List<*> -> saved.filterIsInstance<String>()
                else -> emptyList()
            }
            settings.isNotEmpty() && settings.all { config ->
                val groups = org.json.JSONObject(config).optJSONArray("purchaseGroups")
                groups != null && (0 until groups.length()).map { groups.getInt(it) }.toSet() == (1..5).toSet()
            }
        } else false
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
                require(selected.all { it in ranked })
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
                val lostHits = pool.indices.filter { matchValues[it] >= threshold && it !in selectedSet }
                val patternGroups = pool.indices.flatMap { index ->
                    LotteryPatternModel.keys(pool[index], input.product == LotteryProduct.LOTTO_645).map { it to index }
                }.groupBy({ it.first }, { it.second })
                val patternOutcomes = patternGroups.mapValues { (_, indices) ->
                    val hitIndices = indices.filter { matchValues[it] >= threshold }
                    mapOf("count" to indices.size, "hits" to hitIndices.size,
                        "rankingLostHits" to hitIndices.count { it !in rankedSet },
                        "selectionLostHits" to hitIndices.count { it in rankedSet && it !in selectedSet })
                }
                val uniform = stage["rankingBasis"] == PENSION_UNIFORM_SHUFFLE
                val cutoff = if (uniform) null else ranked.lastOrNull()?.let { index -> allScores?.get(index)?.let(LottoDesignRecordJson::list)?.firstOrNull() }
                val diagnostics = if (allScores == null) null else mapOf(
                    "scoreColumns" to stage["scoreColumns"], "cutoffScore" to cutoff,
                    "rankingLostHits" to lostHits.count { it !in rankedSet },
                    "selectionLostHits" to lostHits.count { it in rankedSet },
                    "randomWithinPool" to metric(pool.indices.shuffled(Random(round.toLong())).take(ranked.size).map { pool[it] }),
                    "examples" to lostHits.sortedByDescending { matchValues[it] }.take(10).map { index -> mapOf(
                        "number" to pool[index], "rank" to positions[index], "matches" to matchValues[index],
                        "scores" to allScores[index], "cutoffScore" to cutoff,
                        "reason" to if (index !in rankedSet) stage["rankingReason"] ?: "종합 점수 상위 260개에서 제외" else when (reasons[index.toString()]) {
                            "PAIR_OVERLAP" -> "최종 게임과 번호 중복 한도 초과"
                            "NUMBER_REUSE" -> "번호 재사용 한도 초과"
                            "DIVERSITY_ADJUSTED_SCORE" -> "분산 보정 후 선택 점수에서 밀림"
                            "EXACT_BATCH_COVERAGE" -> "당첨 확률로 고른 최종 5게임 묶음에 포함되지 않음"
                            "DUPLICATE_TWO_DIGIT_SUFFIX" -> "같은 묶음의 다른 번호와 끝 두 자리가 겹침"
                            "LAST_DIGIT_REUSE" -> "끝자리 재사용이 더 많음"
                            "LAST_DIGIT_WEIGHTED_DRAW" -> "끝자리 가중 추첨에서 제외"
                            "WITHIN_LAST_DIGIT_DRAW" -> "같은 끝자리 후보 내 추첨에서 제외"
                            "UNIFORM_FINAL_DRAW" -> "최종 후보 간 균등 추첨에서 뽑히지 않음"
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
                    "exactLoss" to when { target !in pool -> "NOT_IN_POOL"; target !in ranked.map { pool[it] } -> "RANKING"; target !in selected.map { pool[it] } -> "SELECTION"; else -> "RETAINED" })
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
        metrics.forEach { (role, metric) ->
            result[role + "Rate"] = metric.getValue("rate")
            result[role + "Secondary"] = metric.getValue("secondary")
            result[role + "BatchHit"] = metric.getValue("batchHit")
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

    private fun write(file: File, body: Map<String, Any?>) {
        val parent = requireNotNull(file.parentFile)
        require(parent.isDirectory || parent.mkdirs()) { "후보 기록 폴더 생성 실패" }
        require(parent.canonicalFile == parent.absoluteFile) { "후보 기록 저장 경로가 실제 경로와 다릅니다: ${file.name}" }
        val record = body + ("recordHash" to LottoDesignRecordJson.hash(body))
        val bytes = ByteArrayOutputStream().use { buffer ->
            GZIPOutputStream(buffer).use { it.write(LottoDesignRecordJson.encode(record).toByteArray(Charsets.UTF_8)) }; buffer.toByteArray()
        }
        LottoDesignRunStore.writeImmutable(file, bytes)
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
        const val IMPLEMENTATION = "exact-batch-coverage-v6"
        private const val PREVIOUS_IMPLEMENTATION = "prize-stage-batch-selection-v5"
        private const val LEGACY_IMPLEMENTATION = "final-selection-pattern-diagnostics-v4"
        private val readableImplementations = listOf(IMPLEMENTATION, PREVIOUS_IMPLEMENTATION, LEGACY_IMPLEMENTATION)
        private const val EVALUATION_SUFFIX = "-coverage-v6.evaluation.gz"
        private val userRecordsGate = Any()
        private val USER_RECORD_NAME = Regex("[0-9]+-[0-9a-f-]{36}\\.json\\.gz")
    }
}
