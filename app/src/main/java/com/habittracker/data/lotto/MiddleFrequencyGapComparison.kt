package com.habittracker.data.lotto

/** 추첨 전에 고정한 이력에서 가점 대상을 구하고 같은 후보 풀끼리 비교한다. */
internal class MiddleFrequencyGapComparison private constructor(
    private val lotto: Boolean,
    val eligible: List<Set<Int>>,
) {
    companion object {
        const val POLICY = "middle-frequency-gap10-plus1-v1"
        const val LOTTO_BATCH_POLICY = "middle-gap-paired-five-v1"
        const val DISJOINT_POLICY = "diversified-scoreless-shuffle-five-v1"
        val comparisonArms = mapOf("after" to "가점 사용", "before" to "가점 미사용",
            "control" to "기존 무작위", "disjoint" to "비중복 무작위")

        fun freezeFourBatches(frozen: Map<String, Any?>, round: Int): Map<String, Any?>? {
            val study = frozen["middleGapStudy"]?.let(LottoDesignRecordJson::objectValue) ?: return null
            if (study["error"] != null || study["batchRegistrationHash"] == null) return null
            require(study["policy"] == POLICY && frozen["preDraw"] == true &&
                LottoDesignRecordJson.integer(frozen["target"]) == round)
            val pair = LottoDesignRecordJson.list(study.getValue("pairs")).map(LottoDesignRecordJson::objectValue)
                .single { it["group"] == "DIVERSIFIED" }
            val paired = LottoDesignRecordJson.objectValue(pair.getValue("gapBatch"))
            require(paired["policy"] == LOTTO_BATCH_POLICY)
            val pools = LottoDesignRecordJson.objectValue(frozen.getValue("pools"))
            fun pool(ref: Any?): List<String> {
                val raw = LottoDesignRecordJson.list(pools.getValue(LottoDesignRecordJson.string(ref)))
                require(raw.size == 12_000 && LottoDesignRecordJson.hash(raw) == ref)
                return raw.map(LottoDesignRecordJson::string)
            }
            val source = pool(pair.getValue("poolRef"))
            val seed = LottoDesignRecordJson.string(study.getValue("seed")).toLong().inv()
            // 원본 인덱스를 섞어 이미 사용한 번호가 없는 조합만 채택한다. 순위와 점수는 읽지 않는다.
            val order = source.indices.toMutableList().apply { shuffle(kotlin.random.Random(seed)) }
            val disjoint = ArrayList<String>(5)
            var used = 0L
            for (index in order) {
                val game = source[index]
                val mask = LottoBatchCoverage.mask(game.split(',').map(String::toInt))
                if ((used and mask) != 0L) continue
                disjoint += game
                used = used or mask
                if (disjoint.size == 5) break
            }
            require(disjoint.size == 5) { "${round}회 분산형 후보에서 번호가 겹치지 않는 5게임을 확보하지 못했습니다." }
            val models = LottoDesignRecordJson.objectValue(frozen.getValue("models"))
            val control = LottoDesignRecordJson.objectValue(models.getValue("control"))
            val stage = LottoDesignRecordJson.objectValue(LottoDesignRecordJson.list(control.getValue("stages")).single())
            val controlPool = pool(stage.getValue("poolRef"))
            fun games(key: String) = LottoDesignRecordJson.list(LottoDesignRecordJson.objectValue(paired.getValue(key))
                .getValue("games")).map(LottoDesignRecordJson::string).also { require(source.containsAll(it)) }
            val batches = mapOf("before" to games("before"), "after" to games("after"), "disjoint" to disjoint,
                "control" to LottoDesignRecordJson.list(stage.getValue("selected")).map { controlPool[LottoDesignRecordJson.integer(it)] })
            require(batches.values.all { it.size == 5 && it.distinct().size == 5 })
            return mapOf("policy" to DISJOINT_POLICY, "round" to round, "inputHash" to frozen.getValue("inputHash"),
                "pairedRegistrationHash" to study.getValue("batchRegistrationHash"), "poolRef" to pair.getValue("poolRef"),
                "seed" to seed.toString(), "controlPoolRef" to stage.getValue("poolRef"), "games" to batches)
        }

        fun fourBatchHits(registration: Map<String, Any?>, draw: com.habittracker.data.local.entity.LottoDrawEntity): Map<String, Boolean> {
            require(registration["policy"] == DISJOINT_POLICY && LottoDesignRecordJson.integer(registration["round"]) == draw.roundNo)
            val games = LottoDesignRecordJson.objectValue(registration.getValue("games"))
            val target = LottoBatchCoverage.mask(draw.numbers())
            return comparisonArms.keys.associateWith { key ->
                val masks = LottoDesignRecordJson.list(games.getValue(key)).map {
                    LottoBatchCoverage.mask(LottoDesignRecordJson.string(it).split(',').map(String::toInt))
                }
                require(masks.size == 5 && masks.distinct().size == 5)
                if (key == "disjoint") require(masks.reduce { a, b -> a or b }.countOneBits() == 30)
                masks.any { (it and target).countOneBits() >= 3 }
            }
        }

        private fun middle(range: IntRange, counts: IntArray, recent: Set<Int>, ranks: IntRange): Set<Int> =
            range.filterTo(sortedSetOf()) { digit ->
                val frequency = counts[digit]
                val higher = range.count { counts[it] > frequency }
                val tied = range.count { counts[it] == frequency }
                val twiceAverageRank = 2 * higher + tied + 1
                frequency > 0 && digit !in recent && twiceAverageRank in (2 * ranks.first)..(2 * ranks.last)
            }

        fun lottoNumbers(historyNewestFirst: List<List<Int>>, through: Int): Set<Int>? {
            if (historyNewestFirst.size != through || through < 10) return null
            val counts = IntArray(46)
            for (draw in historyNewestFirst) for (number in draw) counts[number]++
            return middle(1..45, counts, historyNewestFirst.take(10).flatten().toSet(), 16..30)
        }

        fun lottoScore(base: Double, numbers: List<Int>, eligible: Set<Int>) =
            (base + numbers.count(eligible::contains)).coerceAtMost(100.0)

        fun freezeBatch(before: List<List<Int>>, after: List<List<Int>>): Map<String, Any?> {
            fun arm(games: List<List<Int>>): Map<String, Any?> {
                require(games.size == 5 && games.distinct().size == 5)
                return mapOf("games" to games.map { it.joinToString(",") },
                    "wins" to LottoBatchCoverage.wins(games.map(LottoBatchCoverage::mask)))
            }
            return mapOf("policy" to LOTTO_BATCH_POLICY, "total" to LottoBatchCoverage.TOTAL,
                "before" to arm(before), "after" to arm(after))
        }

        fun assessBatch(raw: Any?, draw: com.habittracker.data.local.entity.LottoDrawEntity): Map<String, Any?> {
            val batch = LottoDesignRecordJson.objectValue(raw)
            require(batch["policy"] == LOTTO_BATCH_POLICY)
            val mainNumbers = draw.numbers().map(Int::toString).toSet()
            return batch + listOf("before", "after").associateWith { key ->
                val arm = LottoDesignRecordJson.objectValue(batch.getValue(key))
                val games = LottoDesignRecordJson.list(arm.getValue("games")).map(LottoDesignRecordJson::string)
                require(games.size == 5 && games.distinct().size == 5)
                val grades = games.map { number ->
                    val matches = number.split(',').count(mainNumbers::contains)
                    regularCandidateGrades(matches, number, draw, null, false, null).singleOrNull()
                }
                arm + mapOf("grades" to grades, "batchHit" to grades.any { it != null })
            }
        }

        fun prepare(input: LotteryResearchInput): MiddleFrequencyGapComparison {
            val rounds = input.rounds().sorted()
            require(rounds.size >= 10 && rounds.indices.all { rounds[it] == it + 1 }) {
                "중간 빈도와 미출현 기간을 비교하려면 1회부터 직전 회차까지 연속된 이력과 최근 10회가 필요합니다."
            }
            if (input.product == LotteryProduct.LOTTO_645) {
                val history = input.lotto.sortedByDescending { it.roundNo }
                return MiddleFrequencyGapComparison(true, listOf(requireNotNull(lottoNumbers(history.map { it.numbers() }, rounds.last()))))
            }
            val history = input.pension.sortedByDescending { it.roundNo }
            val recent = history.take(10)
            return MiddleFrequencyGapComparison(false, (0..5).map { position ->
                val counts = IntArray(10)
                for (draw in history) counts[draw.winningNumber[position].digitToInt()]++
                middle(0..9, counts, recent.map { it.winningNumber[position].digitToInt() }.toSet(), 4..7)
            })
        }

        fun outcome(pair: Map<String, Any?>, pool: List<*>, input: LotteryResearchInput, round: Int): Map<String, Any?> {
            val lotto = input.product == LotteryProduct.LOTTO_645
            val target = if (lotto) input.lotto.single { it.roundNo == round }.numbers().map(Int::toString).toSet() else emptySet()
            val suffix = if (lotto) null else input.pension.single { it.roundNo == round }.winningNumber.takeLast(2)
            val size = if (lotto) 260 else 50
            require(pool.size == if (lotto) 12000 else 250)
            fun selected(key: String): Set<Int> {
                val indices = LottoDesignRecordJson.list(pair.getValue(key)).map(LottoDesignRecordJson::integer)
                val unique = indices.toSet()
                require(indices.size == size && unique.size == size && unique.all { it in pool.indices }) {
                    "${round}회 가점 비교의 압축 후보 참조가 올바르지 않습니다."
                }
                return unique
            }
            fun hits(indices: Set<Int>) = indices.count { i ->
                val number = LottoDesignRecordJson.string(pool[i])
                if (lotto) number.split(',').count(target::contains) >= 3 else number.endsWith(requireNotNull(suffix))
            }
            val before = selected("before")
            val after = selected("after")
            return mapOf("group" to pair.getValue("group"), "before" to hits(before), "after" to hits(after),
                "replaced" to (after - before).size, "poolRef" to pair.getValue("poolRef")) +
                (pair["gapBatch"]?.let { mapOf("gapBatch" to assessBatch(it, input.lotto.single { draw -> draw.roundNo == round })) } ?: emptyMap())
        }
    }

    fun freezeStage(stage: Map<String, Any?>, model: LotteryPatternModel, poolRef: String): Map<String, Any?> {
        val pool = LottoDesignRecordJson.list(stage.getValue("pool")).map(LottoDesignRecordJson::string)
        val rows = LottoDesignRecordJson.list(stage.getValue("allScores")).map(LottoDesignRecordJson::list)
        require(pool.size == (if (lotto) 12000 else 250) && rows.size == pool.size)
        val scores = DoubleArray(pool.size) { LottoDesignRecordJson.decimal(rows[it][0]) }
        // 빈 패턴 모델의 연금 점수는 원래 단위다. 기준 정렬을 그대로 두고 가점만 100점 척도에서 환산한다.
        val point = if (lotto || model.weights.isNotEmpty()) 1.0 else rows.maxOf { LottoDesignRecordJson.decimal(it[1]) }.coerceAtLeast(1.0) / 100.0
        val usedSuffixes = if (lotto) emptySet() else {
            val comparison = LottoDesignRecordJson.objectValue(stage.getValue("suffixComparison"))
            LottoDesignRecordJson.list(comparison.getValue("priorSuffixes")).map(LottoDesignRecordJson::string).toSet()
        }
        fun shortlist(values: DoubleArray): List<Int> = if (lotto) pool.indices.sortedByDescending { values[it] }.take(260)
            else PensionShortlistComparison.shortlist(pool, values, usedSuffixes)
        val before = LottoDesignRecordJson.list(stage.getValue("ranked")).map(LottoDesignRecordJson::integer)
        require(shortlist(scores) == before) { "가점 시험의 기준 압축 순위가 생성 기록과 일치하지 않습니다." }
        for ((index, number) in pool.withIndex()) {
            scores[index] = if (lotto) lottoScore(scores[index], number.split(',').map(String::toInt), eligible.single())
                else scores[index] + point * number.indices.count { number[it].digitToInt() in eligible[it] }
        }
        val after = shortlist(scores)
        val batch = if (lotto) LottoNumberGenerator.freezeGapBatchFromStage(stage, pool, rows, after, scores) else null
        return mapOf("group" to stage.getValue(if (lotto) "strategy" else "type"), "poolRef" to poolRef,
            "nativePoint" to point, "before" to before, "after" to after) +
            (batch?.let { mapOf("gapBatch" to it) } ?: emptyMap())
    }
}
