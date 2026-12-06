package com.habittracker.data.lotto

import com.habittracker.data.local.entity.LottoDrawEntity
import kotlin.random.Random

internal data class LottoFrequencyPoolResult(val count: Int, val grades: Map<String, Int>?,
    val policy: String = LottoFrequencyPoolStudy.POLICY,
    val uniformFirstGrades: List<String?>? = null, val frequencyFirstGrades: List<String?>? = null) {
    init {
        require(policy == LottoFrequencyPoolStudy.POLICY || LottoFrequencyPoolStudy.comparesWithUniform(policy))
        require(count in 0..LottoGenerationMode.PRECISE.candidatePoolSize)
        require(grades == null || count == LottoGenerationMode.PRECISE.candidatePoolSize &&
            grades.values.all { it >= 0 } && grades.values.sum() <= count)
        val paired = LottoFrequencyPoolStudy.comparesWithUniform(policy) && grades != null
        require(if (paired) uniformFirstGrades?.size == LottoRoundPortfolio.GAMES_PER_SET &&
            frequencyFirstGrades?.size == LottoRoundPortfolio.GAMES_PER_SET else uniformFirstGrades == null && frequencyFirstGrades == null)
    }

    fun json() = mapOf("policy" to policy, "count" to count, "grades" to grades,
        "uniformFirstGrades" to uniformFirstGrades, "frequencyFirstGrades" to frequencyFirstGrades)

    companion object {
        fun from(raw: Any?): LottoFrequencyPoolResult = with(LottoDesignRecordJson) {
            val fields = objectValue(raw)
            fun firstGrades(key: String) = fields[key]?.let { list(it).map { grade -> grade?.let(::string) } }
            LottoFrequencyPoolResult(integer(fields.getValue("count")),
                fields.getValue("grades")?.let { objectValue(it).mapValues { entry -> integer(entry.value) } },
                string(fields.getValue("policy")), firstGrades("uniformFirstGrades"), firstGrades("frequencyFirstGrades"))
        }
    }
}

internal object LottoFrequencyPoolStudy {
    const val POLICY = "raw-pool-smoothed-frequency-16-52-156-all-v1"
    const val DIVERSIFIED_TRIAL = "diversified-frequency-live-neutral-score-uniform-comparison-v1"

    fun comparesWithUniform(policy: String?) = policy == DIVERSIFIED_TRIAL || policy == LottoHedgePool.POLICY

    fun freeze(rates: Map<Int, Double>, seed: Long): Map<String, Any?> {
        val weights = (1..45).map(rates::getValue)
        require(weights.all { it.isFinite() && it > 0.0 })
        val maxWeight = weights.max()
        val random = Random(seed)
        val size = LottoGenerationMode.PRECISE.candidatePoolSize
        val masks = LinkedHashSet<Long>(size)
        var attempts = 0
        while (masks.size < size && attempts < size * 20) {
            var game = 0L
            while (game.countOneBits() < 6) {
                val index = random.nextInt(weights.size)
                if (random.nextDouble(maxWeight) < weights[index]) game = game or (1L shl index)
            }
            masks += game
            attempts++
        }
        return mapOf("policy" to POLICY, "seed" to seed.toString(), "weights" to weights,
            "attempts" to attempts, "masks" to masks.toList())
    }

    fun result(raw: Any?, draw: LottoDrawEntity?): LottoFrequencyPoolResult = with(LottoDesignRecordJson) {
        val frozen = objectValue(raw)
        val policy = string(frozen.getValue("policy"))
        require(policy == POLICY || comparesWithUniform(policy))
        val masks = list(frozen.getValue("masks")).map(::longInteger)
        require(masks.distinct().size == masks.size && masks.all { it ushr 45 == 0L && it.countOneBits() == 6 })
        if (draw == null || masks.size != LottoGenerationMode.PRECISE.candidatePoolSize)
            return@with LottoFrequencyPoolResult(masks.size, null, policy)
        val winning = LottoBatchCoverage.mask(draw.numbers())
        val bonus = draw.bonusNumber?.let { 1L shl (it - 1) }
        val prizes = mutableMapOf<String, Int>()
        fun gradeOf(mask: Long) = lottoCandidateGrade((mask and winning).countOneBits(), bonus?.let { mask and it != 0L })
        for (mask in masks) {
            val grade = gradeOf(mask) ?: continue
            prizes[grade] = prizes.getOrDefault(grade, 0) + 1
        }
        fun firstGrades(key: String) = if (comparesWithUniform(policy))
            list(frozen.getValue(key)).map { gradeOf(longInteger(it)) } else null
        LottoFrequencyPoolResult(masks.size, prizes, policy, firstGrades("uniformFirstFive"),
            firstGrades(if (policy == LottoHedgePool.POLICY) "recommendedFirstFive" else "frequencyFirstFive"))
    }
}

internal data class LottoSelectionRangeStudy(
    val top260: List<Int>,
    val fullPool: List<Int>,
    val eligibleTop: Int,
    val matches: Map<Int, Int>? = null,
    val grades: Map<Int, String> = emptyMap(),
) {
    init {
        val mode = LottoGenerationMode.PRECISE
        val count = LottoBatchCoverage.PORTFOLIO_SIZE
        require(eligibleTop in 0..mode.finalistPoolSize && fullPool.size == count)
        require(top260.size == if (eligibleTop >= count) count else 0)
        require(listOf(top260, fullPool).all { arm ->
            arm.distinct().size == arm.size && arm.all { it in 0 until mode.candidatePoolSize }
        })
        if (matches == null) require(grades.isEmpty()) else {
            require(matches.keys == (top260 + fullPool).toSet() && matches.values.all { it in 0..6 })
            require(grades.keys == matches.filterValues { it >= 3 }.keys)
        }
    }

    fun assess(draw: LottoDrawEntity, numberAt: (Int) -> String): LottoSelectionRangeStudy {
        val winning = draw.numbers().map(Int::toString).toSet()
        val hits = mutableMapOf<Int, Int>()
        val prizes = mutableMapOf<Int, String>()
        for (index in (top260 + fullPool).distinct()) {
            val number = numberAt(index)
            val count = number.split(',').count(winning::contains)
            hits[index] = count
            regularCandidateGrades(count, number, draw, null, false, null).singleOrNull()?.let { prizes[index] = it }
        }
        return copy(matches = hits, grades = prizes)
    }

    fun json() = mapOf("policy" to POLICY, "top260" to top260, "fullPool" to fullPool, "eligibleTop" to eligibleTop,
        "matches" to matches?.mapKeys { it.key.toString() }, "grades" to grades.mapKeys { it.key.toString() })

    companion object {
        const val POLICY = "paired-top260-full-first20-v1"

        fun from(raw: Any?): LottoSelectionRangeStudy = with(LottoDesignRecordJson) {
            val values = objectValue(raw)
            require(values["policy"] == POLICY) { "로또 선택 범위 비교의 기록 방식을 확인할 수 없습니다." }
            LottoSelectionRangeStudy(list(values.getValue("top260")).map(::integer), list(values.getValue("fullPool")).map(::integer),
                integer(values.getValue("eligibleTop")), values["matches"]?.let { hits ->
                    objectValue(hits).entries.associate { (key, count) -> key.toInt() to integer(count) }
                }, objectValue(values.getValue("grades")).entries.associate { (key, grade) -> key.toInt() to string(grade) })
        }
    }
}

/** 큰 후보 기록을 다시 읽지 않고 같은 회차의 다음 묶음을 복원하는 표시용 사본. */
internal object LottoRoundPortfolio {
    const val GAMES_PER_SET = 5
    const val SHORTLIST_POLICY = "paired-component-top260-v1"

    fun assessShortlist(stage: Map<String, Any?>, plan: Map<String, Any?>, matches: List<Int>, ranked: Set<Int>): Map<String, Any?>? {
        val raw = stage["shortlistVariants"] ?: return null
        val poolHits = matches.count { it >= 3 }
        val originalHits = ranked.count { matches[it] >= 3 }
        val variants = LottoDesignRecordJson.objectValue(raw).mapValues { (_, value) ->
            val variant = LottoDesignRecordJson.objectValue(value)
            fun members(key: String) = LottoDesignRecordJson.list(variant.getValue(key)).map(LottoDesignRecordJson::integer)
            val entered = members("entered")
            val removed = members("removed")
            require(entered.size == removed.size && entered.distinct().size == entered.size && removed.distinct().size == removed.size &&
                entered.all { it in matches.indices && it !in ranked } && removed.all(ranked::contains))
            val gained = entered.count { matches[it] >= 3 }
            val lost = removed.count { matches[it] >= 3 }
            mapOf("weights" to variant.getValue("weights"), "exchanged" to entered.size, "gainedHits" to gained,
                "lostHits" to lost, "retainedHits" to originalHits + gained - lost)
        }
        return mapOf("policy" to SHORTLIST_POLICY, "prior" to plan.getValue("prior"),
            "modelHash" to LottoDesignRecordJson.hash(plan.getValue("patternModel")),
            "weights" to stage.getValue("rankingWeights"), "poolHits" to poolHits, "rankedHits" to originalHits,
            "expectedRandomHits" to poolHits.toDouble() * ranked.size / matches.size, "variants" to variants)
    }

    fun firstFour(games: List<List<Int>>, seed: Long): Map<String, Any?> {
        fun arm(numbers: List<List<Int>>): Map<String, Any?> {
            require(numbers.size == 4 && numbers.distinct().size == 4)
            return mapOf("games" to numbers, "wins" to LottoBatchCoverage.wins(numbers.map(LottoBatchCoverage::mask)))
        }
        val controlSeed = seed.inv()
        return mapOf("recommended" to arm(games.take(4)), "control" to arm(
            LottoNumberGenerator.generateRandomControl(4, controlSeed).map { it.numbers }),
            "controlSeed" to controlSeed.toString(), "total" to LottoBatchCoverage.TOTAL)
    }

    fun assessFirstFour(raw: Any?, draw: com.habittracker.data.local.entity.LottoDrawEntity): Map<String, Any?> {
        val study = LottoDesignRecordJson.objectValue(raw)
        val winning = draw.numbers().toSet()
        return study + listOf("recommended", "control").associateWith { key ->
            val arm = LottoDesignRecordJson.objectValue(study.getValue(key))
            val grades = LottoDesignRecordJson.list(arm.getValue("games")).map { row ->
                val number = LottoDesignRecordJson.list(row).map(LottoDesignRecordJson::integer)
                regularCandidateGrades(number.count(winning::contains), number.joinToString(","), draw, null, false, null).singleOrNull()
            }
            arm + mapOf("grades" to grades, "batchHit" to grades.any { it != null })
        }
    }

    fun freeze(snapshot: LottoGenerationSnapshot, source: String, tickets: List<LottoGeneratedTicket>): Map<String, Any?> {
        require(tickets.size in 1..LottoBatchCoverage.PORTFOLIO_SIZE && tickets.distinctBy { it.numbers }.size == tickets.size)
        val seed = requireNotNull(tickets.first().generationSeed)
        require(tickets.all { it.generationSeed == seed && it.generationMode == LottoGenerationMode.PRECISE.name })
        return mapOf("policy" to LottoBatchCoverage.PORTFOLIO_POLICY, "round" to snapshot.targetRoundNo, "source" to source,
            "inputHash" to snapshot.inputDataHash, "config" to snapshot.configJson, "version" to snapshot.generationVersion,
            "prior" to snapshot.balancedRecentPriorDraws, "patternModel" to snapshot.patternModel.json(), "seed" to seed.toString(),
            "tickets" to tickets.map { ticket ->
                val score = requireNotNull(ticket.score)
                mapOf("numbers" to ticket.numbers, "comment" to ticket.comment, "feature" to ticket.featureSnapshotJson,
                    "scores" to listOf(score.totalScore, score.dataScore, score.patternScore, score.distributionScore,
                        score.avoidanceScore, score.validationScore))
            })
    }

    fun numbers(raw: Map<String, Any?>): List<List<Int>> = rows(raw).map { ticket ->
        LottoDesignRecordJson.list(ticket.getValue("numbers")).map(LottoDesignRecordJson::integer)
    }

    private fun rows(raw: Map<String, Any?>) = LottoDesignRecordJson.list(raw.getValue("tickets")).map(LottoDesignRecordJson::objectValue)

    fun snapshot(raw: Map<String, Any?>, snapshot: LottoGenerationSnapshot, source: String): LottoGenerationSnapshot {
        require(raw["policy"] == LottoBatchCoverage.PORTFOLIO_POLICY && raw["source"] == source &&
            LottoDesignRecordJson.integer(raw["round"]) == snapshot.targetRoundNo && raw["inputHash"] == snapshot.inputDataHash)
        val config = LottoDesignRecordJson.string(raw["config"])
        val gap = org.json.JSONObject(config).optJSONArray("middleGapNumbers")
        return snapshot.copy(configJson = config, middleGapNumbers = gap?.let { (0 until it.length()).map(it::getInt).toSet() },
            generationVersion = LottoDesignRecordJson.string(raw["version"]), balancedRecentPriorDraws = LottoDesignRecordJson.decimal(raw["prior"]),
            patternModel = LotteryPatternModel.from(raw["patternModel"]))
    }

    fun tickets(raw: Map<String, Any?>, frozen: LottoGenerationSnapshot, offset: Int, count: Int): List<LottoGeneratedTicket> {
        val games = numbers(raw)
        require(offset + count <= games.size) { "이번 회차 후보에 새 세트를 채울 5게임이 남아 있지 않습니다." }
        val records = rows(raw)
        return (offset until offset + count).map { i ->
            val ticket = records[i]
            val scores = LottoDesignRecordJson.list(ticket.getValue("scores")).map { it?.let(LottoDesignRecordJson::decimal) }
            LottoGeneratedTicket(games[i], ticket["comment"] as String?, LottoAnalysisScore(requireNotNull(scores[0]),
                requireNotNull(scores[1]), requireNotNull(scores[2]), requireNotNull(scores[3]), requireNotNull(scores[4]), scores[5]),
                LottoGenerationMode.PRECISE.name, LottoDesignRecordJson.string(raw["seed"]).toLong(), ticket["feature"] as String?, frozen)
        }
    }
}
