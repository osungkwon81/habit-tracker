package com.habittracker.data.lotto

import java.io.File
import java.security.MessageDigest

private typealias Stage = Map<String, Any?>
private fun priorOnly(round: Int, seedIndex: Int, history: List<List<Int>>, inputHash: String): Map<String,Any?> {
    require(history.size == round - 1)
    val gap = MiddleFrequencyGapComparison.lottoNumbers(history, round - 1)
    val snapshot = LottoGenerationSnapshot(
        history, round - 1, inputHash,
        """{"frequencyPoolStudy":"${LottoHedgePool.POLICY}","candidateSampling":{"method":"${LottoHedgePool.POLICY}"}}""",
        balancedRecentPriorDraws = 32.0, patternModel = LotteryPatternModel(), middleGapNumbers = gap,
    )
    val seed = (0x145B2L + round * 1_000_003L) xor (if (seedIndex == 0) 0L else 0x37e4ac51L)
    val diversSeed = seed xor 0x5ed1a7c95L
    val autoSeed = seed xor 0x65bc218faL
    fun run(balanced: Boolean, stream: Long, reserved: Set<Long>): Pair<List<Long>,Stage> {
        var stage: Stage? = null
        val games = LottoNumberGenerator.generateRoundPortfolio(snapshot,balanced,stream,reserved) {
            require(stage == null)
            stage = it
        }.map { LottoBatchCoverage.mask(it.numbers) }
        require(games.size == 20 && games.distinct().size == 20 && games.none(reserved::contains))
        return games to requireNotNull(stage)
    }
    val (balanced,b) = run(true,seed,emptySet())
    val (diversified,d) = run(false,diversSeed,balanced.toSet())
    val auto = LottoNumberGenerator.generateRandomControl(10, autoSeed).map { LottoBatchCoverage.mask(it.numbers) }
    val first = balanced.take(5)
    fun indices(s: Stage,k: String) = (s.getValue(k) as List<*>).map { it as Int }
    fun masks(s: Stage) = (s.getValue("pool") as List<*>).map { row ->
        LottoBatchCoverage.mask((row as String).split(',').map(String::toInt))
    }
    val sources = listOf(b,d).map { s ->
        val raw = masks(s)
        val order = indices(s,"order")
        val freq = LottoDesignRecordJson.objectValue(s.getValue("frequencyPoolStudy"))
        require(freq["policy"] == LottoHedgePool.POLICY && s["portfolioPolicy"] == LottoBatchCoverage.PORTFOLIO_POLICY)
        val uniform = (freq.getValue("masks") as List<*>).map { it as Long }
        val ranked = order.map(raw::get)
        require(raw.size == 12000 && raw.toSet().size == 12000 && uniform.toSet().size == 12000 && ranked.toSet()==raw.toSet())
        Triple(raw,ranked,uniform)
    }
    val ranked = sources[1].second
    val joined = LottoBatchCoverage.selectByOverlap(ranked,5,balanced.toSet(),first).map(ranked::get)
    val portfolios = listOf(balanced.take(10),first+diversified.take(5), auto, first+joined)
    require(portfolios.all { games -> games.size==10 && games.distinct().size==10 })
    check(sources[0].let { (raw,order,_) -> indices(b,"selected").map(raw::get) == balanced && balanced.all(order.take(260).toSet()::contains) })
    check(sources[1].let { (raw,_,_) -> indices(d,"selected").map(raw::get) == diversified })
    return mapOf("round" to round,"through" to round-1,"historySha256" to inputHash,"seedIndex" to seedIndex,
        "seeds" to listOf(seed,diversSeed,autoSeed),"portfolios" to portfolios,"diagnosticPools" to sources,
        "gap" to gap?.sorted())
}

fun main(args: Array<String>) {
    val lines = File(args[0]).readLines()
    val history = lines.mapIndexed { i,line ->
        val row = line.split('\t').map(String::toInt)
        require(row.size==8 && row[0]==i+1 && row.drop(1).distinct().size==7 && row.drop(1).all { it in 1..45 })
        row.drop(1)
    }
    File(args[4]).bufferedWriter().use { out ->
        for (round in args[1].toInt()..args[2].toInt()) {
            val through = history.subList(0,round-1).asReversed()
            val inputHash = LottoDesignRecordJson.hash(through.mapIndexed { i, row ->
                "${round-1-i}:${row.take(6).joinToString(",")}:${row[6]}" }.joinToString("|").toByteArray())
            val row = priorOnly(round,args[3].toInt(),through.map { it.take(6) },inputHash).toMutableMap()
            // Compute diagnostics after all four portfolios have been fixed.
            val answer = history[round-1]
            val win = LottoBatchCoverage.mask(answer.take(6))
            @Suppress("UNCHECKED_CAST")
            val pools = row.remove("diagnosticPools") as List<Triple<List<Long>,List<Long>,List<Long>>>
            fun hits(g: List<Long>) = g.count { (it and win).countOneBits()>=3 }
            row["rawTopUniformHits"] = pools.map { (raw,order,uniform) -> listOf(hits(raw),hits(order.take(260)),hits(uniform)) }
            out.write(LottoDesignRecordJson.encode(row))
            out.newLine()
            out.flush()
        }
    }
}
