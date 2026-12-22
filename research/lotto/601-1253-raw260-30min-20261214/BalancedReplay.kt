package com.habittracker.data.lotto

import java.io.DataOutputStream
import java.io.File

private val salts = listOf(0L, 0x37e4ac51L) + (1L..128L).map { 0x42414C3230313400L + it }

fun main(args: Array<String>) {
    val dir = File(args[0])
    val rows = File(dir, "draws.tsv").readLines().mapIndexed { index, line ->
        val row = line.split('\t').map(String::toInt)
        require(row.first() == index + 1 && row.size == 8 && row.drop(1).toSet().size == 7 && row.drop(1).all { it in 1..45 })
        row.drop(1)
    }
    val panel = args[1].toInt()
    for (r in args[2].toInt()..args[3].toInt()) {
        val prior = rows.subList(0,r-1).asReversed()
        val history = prior.map { it.take(6) }
        val hash = LottoDesignRecordJson.hash(prior.mapIndexed { i, a ->
            "${r-1-i}:${a.take(6).joinToString(",")}:${a.last()}" }.joinToString("|").toByteArray())
        val seed = (0x145B2L + r*1_000_003L) xor salts[panel]
        val snapshot = LottoGenerationSnapshot(history,r-1,hash,
            """{"frequencyPoolStudy":"${LottoHedgePool.POLICY}","candidateSampling":{"method":"${LottoHedgePool.POLICY}"}}""",
            balancedRecentPriorDraws = 32.0, patternModel = LotteryPatternModel(),
            middleGapNumbers = MiddleFrequencyGapComparison.lottoNumbers(history,r-1))
        var stage: Map<String,Any?>? = null
        val app = LottoNumberGenerator.generateRoundPortfolio(snapshot,true,seed,emptySet()) {
            check(stage == null)
            stage = it
        }.map { LottoBatchCoverage.mask(it.numbers) }
        val frozen = requireNotNull(stage)
        val pool = (frozen.getValue("pool") as List<*>).map {
            LottoBatchCoverage.mask((it as String).split(',').map(String::toInt))
        }
        val order = (frozen.getValue("order") as List<*>).map { it as Int }
        val scores = frozen.getValue("allScores") as List<*>
        val control = LottoNumberGenerator.generateRandomControl(10,seed xor 0x65bc218faL).map { LottoBatchCoverage.mask(it.numbers) }
        val study = LottoDesignRecordJson.objectValue(frozen.getValue("frequencyPoolStudy"))
        val uniform = (study.getValue("masks") as List<*>).map { it as Long }
        require(pool.toSet().size == 12000 && pool.size == 12000 && uniform.size == 12000 && uniform.toSet().size == 12000)
        require(order.size == 12000 && order.toSet().size == 12000 && app.size == 20 && app.distinct().size == 20)
        require(study["policy"] == LottoHedgePool.POLICY && frozen["strategy"] == "BALANCED")
        val top = order.take(260).map(pool::get)
        check(LottoBatchCoverage.selectByOverlap(top,20,emptySet()).map(top::get) == app)
        val file = File(dir,"$panel-$r.bin")
        check(!file.exists())
        val tmp = File(dir,"$panel-$r.part")
        DataOutputStream(tmp.outputStream().buffered(262144)).use { out ->
            out.writeLong(seed)
            out.writeBytes(hash)
            app.forEach(out::writeLong)
            control.forEach(out::writeLong)
            out.writeLong(LottoHedgePool.jointFocus(history.take(156)))
            for (id in order) {
                out.writeLong(pool[id])
                val row = scores[id] as List<*>
                for (i in 0..3) out.writeDouble((row[i] as Number).toDouble())
                out.writeDouble((row.getOrNull(7) as? Number)?.toDouble() ?: 0.0)
            }
            uniform.forEach(out::writeLong)
        }
        check(tmp.renameTo(file))
    }
}
