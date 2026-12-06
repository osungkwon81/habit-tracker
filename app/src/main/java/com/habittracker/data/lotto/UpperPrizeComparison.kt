package com.habittracker.data.lotto

import kotlin.random.Random

internal object UpperPrizeComparison {
    const val LOTTO_POLICY = "balanced-four-rank-bands-65-each-v1"
    private const val RANK_BAND_SIZE = 3000
    private const val SEATS_PER_BAND = 65
    val arms = mapOf("existing" to "기존", "variant" to "비교안", "control" to "균등 무작위")

    private fun stages(model: Map<String, Any?>) =
        LottoDesignRecordJson.list(model.getValue("stages")).map(LottoDesignRecordJson::objectValue)

    private fun indices(stage: Map<String, Any?>, key: String) =
        LottoDesignRecordJson.list(stage.getValue(key)).map(LottoDesignRecordJson::integer)

    private fun pool(stage: Map<String, Any?>, pools: Map<String, Any?>): List<String> {
        val raw = stage["pool"] ?: pools.getValue(LottoDesignRecordJson.string(stage.getValue("poolRef")))
        return LottoDesignRecordJson.list(raw).map(LottoDesignRecordJson::string)
    }

    fun freeze(frozen: Map<String, Any?>, input: LotteryResearchInput, round: Int, role: String,
        checkActive: () -> Unit): Map<String, Any?> {
        require(role in setOf("baseline", "candidate") && input.rounds().maxOrNull() == round - 1)
        val models = LottoDesignRecordJson.objectValue(frozen.getValue("models"))
        val model = LottoDesignRecordJson.objectValue(models.getValue(role))
        val seed = LottoDesignRecordJson.string(model.getValue("seed")).toLong()
        val samplingSeed = seed xor 0x53545241L
        require(input.product == LotteryProduct.LOTTO_645)
        checkActive()
        val variant = run {
            val stage = stages(model).single()
            val numbers = pool(stage, LottoDesignRecordJson.objectValue(frozen.getValue("pools")))
            val order = indices(stage, "order")
            require(stage["strategy"] == "BALANCED" && stage["mode"] == "PRECISE" && numbers.size == 12_000 &&
                order.toSet() == numbers.indices.toSet() && order.size == numbers.size && order.take(260) == indices(stage, "ranked"))
            val random = Random(samplingSeed)
            val chosen = order.chunked(RANK_BAND_SIZE).flatMap { band -> band.shuffled(random).take(SEATS_PER_BAND) }.toHashSet()
            val ranked = order.filter(chosen::contains)
            val rows = LottoDesignRecordJson.list(stage.getValue("allScores")).map(LottoDesignRecordJson::list)
            require(rows.size == numbers.size && ranked.size == 260)
            val scores = DoubleArray(rows.size) { LottoDesignRecordJson.decimal(rows[it].first()) }
            val selected = LottoNumberGenerator.selectTrackedFinalists(stage, numbers, rows, ranked, scores)
            listOf(mapOf("poolRef" to stage.getValue("poolRef"), "ranked" to ranked, "selected" to selected))
        }
        val settings = mapOf("rankBandSize" to RANK_BAND_SIZE, "seatsPerBand" to SEATS_PER_BAND,
            "samplingSeed" to samplingSeed.toString())
        return mapOf("round" to round, "inputHash" to frozen.getValue("inputHash"), "settings" to settings,
            "policy" to LOTTO_POLICY, "referenceRole" to role,
            "seed" to seed.toString(), "sourceHash" to sourceHash(frozen, role), "stages" to variant)
    }

    fun sourceHash(frozen: Map<String, Any?>, role: String): String {
        val models = LottoDesignRecordJson.objectValue(frozen.getValue("models"))
        val source = listOf(role, "control").map { arm ->
            val model = LottoDesignRecordJson.objectValue(models.getValue(arm))
            mapOf("seed" to model.getValue("seed"), "stages" to stages(model).map {
                it.filterKeys { key -> key in setOf("type", "strategy", "poolRef", "ranked", "selected", "narrowingStrength") }
            })
        }
        return LottoDesignRecordJson.hash(listOf(frozen.getValue("inputHash"), frozen["operatingModel"], source))
    }

    fun assess(registration: Map<String, Any?>, frozen: Map<String, Any?>, matches: (String) -> Int): Map<String, Any?> {
        require(registration["policy"] == LOTTO_POLICY)
        val threshold = 4
        val models = LottoDesignRecordJson.objectValue(frozen.getValue("models"))
        val pools = LottoDesignRecordJson.objectValue(frozen.getValue("pools"))
        val results = arms.keys.associateWith { arm ->
            val model = when (arm) {
                "variant" -> registration
                "existing" -> LottoDesignRecordJson.objectValue(models.getValue(LottoDesignRecordJson.string(registration.getValue("referenceRole"))))
                else -> LottoDesignRecordJson.objectValue(models.getValue("control"))
            }
            val stages = stages(model)
            require(stages.size == 1)
            val games = mutableSetOf<String>()
            val counts = stages.map { stage ->
                val numbers = pool(stage, pools)
                val ranked = indices(stage, "ranked")
                val selected = indices(stage, "selected")
                require(numbers.size == 12_000 && ranked.size == 260 &&
                    ranked.all { it in numbers.indices } && ranked.distinct().size == ranked.size &&
                    selected.size == 5 &&
                    selected.all { it in ranked && games.add(numbers[it]) })
                val hit = BooleanArray(numbers.size) { matches(numbers[it]) >= threshold }
                mapOf("type" to stage["type"], "generated" to hit.count { it }, "ranked" to ranked.count { hit[it] },
                    "selected" to selected.count { hit[it] })
            }
            counts
        }
        return mapOf("policy" to registration.getValue("policy"), "registrationHash" to LottoDesignRecordJson.hash(registration),
            "counts" to results, "hits" to results.mapValues { (_, stages) ->
                stages.any { LottoDesignRecordJson.integer(it.getValue("selected")) > 0 }
            })
    }

    fun description(result: Map<String, Any?>): String? {
        result["upperPrizeError"]?.let { return "상위 등수 비교 보류 · $it" }
        val comparison = result["upperPrizeResult"]?.let(LottoDesignRecordJson::objectValue) ?: return null
        val counts = LottoDesignRecordJson.objectValue(comparison.getValue("counts"))
        if (comparison["policy"] != LOTTO_POLICY) return null
        return buildString {
            append("사전 비교 · 균형형 점수 구간별 압축 · 4등 이상")
            append(" (원본 → 압축 → 최종)")
            for ((arm, label) in arms) {
                val stages = LottoDesignRecordJson.list(counts.getValue(arm)).map(LottoDesignRecordJson::objectValue)
                append("\n$label " + listOf("generated", "ranked", "selected").joinToString(" → ") { key ->
                    stages.sumOf { LottoDesignRecordJson.integer(it.getValue(key)) }.toString()
                })
            }
        }
    }
}
