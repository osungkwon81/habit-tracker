package com.habittracker.data.lotto

import java.nio.file.Files
import java.nio.file.Path
import java.nio.file.StandardOpenOption

private data class Draw(val round: Int, val numbers: List<Int>, val bonus: Int?)

private fun readDraw(line: String): Draw {
    val fields = line.split('\t')
    require(fields.size == 8) { "회차·본번호 6개·보너스 열이 필요합니다." }
    val numbers = fields.subList(1, 7).map(String::toInt).sorted()
    LottoBatchCoverage.mask(numbers)
    val bonus = fields[7].takeIf(String::isNotEmpty)?.toInt()
    require(bonus == null || (bonus in 1..45 && bonus !in numbers))
    return Draw(fields[0].toInt(), numbers, bonus)
}

private fun gradeCounts(games: List<Long>, draw: Draw): Map<String, Int> {
    val winning = LottoBatchCoverage.mask(draw.numbers)
    val bonus = draw.bonus?.let { 1L shl (it - 1) }
    val counts = mutableMapOf<String, Int>()
    for (game in games) {
        val grade = lottoCandidateGrade((game and winning).countOneBits(), bonus?.let { (game and it) != 0L }) ?: continue
        counts[grade] = counts.getOrDefault(grade, 0) + 1
    }
    return counts
}

private class StageTotals {
    var rounds = 0
    var games = 0
    val grades = mutableMapOf<String, Int>()
    val hitRounds = mutableMapOf<String, Int>()

    fun add(size: Int, counts: Map<String, Int>) {
        rounds++
        games += size
        for ((grade, count) in counts) grades[grade] = grades.getOrDefault(grade, 0) + count
        for (threshold in listOf(3, 4, 5)) {
            val hit = counts.any { (grade, count) -> count > 0 && (grade == "2_OR_3" || grade.toInt() <= threshold) }
            if (hit) hitRounds[threshold.toString()] = hitRounds.getOrDefault(threshold.toString(), 0) + 1
        }
    }

    fun json() = mapOf("rounds" to rounds, "games" to games, "grades" to grades, "roundsAtOrAbovePrize" to hitRounds)
}

fun main(args: Array<String>) {
    require(args.size == 5) { "draws.tsv 시작회차 종료회차 새결과디렉터리 실행증빙ZIP" }
    val input = Path.of(args[0])
    val first = args[1].toInt()
    val last = args[2].toInt()
    val output = Path.of(args[3])
    val evidence = Path.of(args[4])
    require(first in 2..last)
    val lines = Files.readAllLines(input)
    val draws = lines.map(::readDraw)
    require(draws.size >= last && draws.withIndex().all { (i, draw) -> draw.round == i + 1 }) {
        "1회부터 대상 회차까지 연속된 추첨 이력이 필요합니다."
    }
    val targets = first..last
    fun seed(round: Int) = 0x145B2L + round * 1_000_003L
    fun write(name: String, body: Any?) {
        Files.write(output.resolve(name), (LottoDesignRecordJson.encode(body) + "\n").toByteArray(), StandardOpenOption.CREATE_NEW)
    }
    Files.createDirectory(output)
    Files.copy(evidence, output.resolve("implementation.zip"))
    val normalizedInput = lines.take(last).joinToString("\n", postfix = "\n")
    Files.write(output.resolve("draws.tsv"), normalizedInput.toByteArray(), StandardOpenOption.CREATE_NEW)
    val plan = mapOf("purpose" to "RETROSPECTIVE_DESIGN", "policy" to "paired-raw-pools-and-selection-v1",
        "historyStart" to 1, "first" to first, "last" to last, "roundsExcludedFromIndependentFinal" to targets.toList(),
        "seedByRound" to targets.associate { it.toString() to seed(it).toString() },
        "inputSha256" to LottoDesignRecordJson.hash(normalizedInput.toByteArray()),
        "implementationSha256" to LottoDesignRecordJson.hash(Files.readAllBytes(evidence)),
        "frequencyPolicy" to LottoFrequencyPoolStudy.POLICY, "selectionPolicy" to LottoBatchCoverage.PORTFOLIO_POLICY,
        "mode" to "PRECISE", "model" to "default-pattern-model", "recentPriorDraws" to 32.0,
        "exclusions" to "empty for every research arm", "neutralNumberScore" to 50.0,
        "middleGap" to MiddleFrequencyGapComparison.POLICY,
        "poolSize" to 12000, "topSize" to 260, "setSize" to 5, "portfolioSize" to 20)
    write("plan.json", plan)
    val planHash = LottoDesignRecordJson.hash(plan)
    val totals = sortedMapOf<String, StageTotals>()
    val start = System.nanoTime()
    var current = first
    try {
        for (round in targets) {
            current = round
            val history = draws.subList(0, round - 1).asReversed().map(Draw::numbers)
            val pools = LottoNumberGenerator.historicalPools(history, round - 1, seed(round))
            val answer = draws[round - 1]
            val stages = mutableMapOf<String, Any?>()
            fun record(name: String, games: List<Long>) {
                val grades = gradeCounts(games, answer)
                totals.getOrPut(name, ::StageTotals).add(games.size, grades)
                stages[name] = buildMap<String, Any?> {
                    put("count", games.size)
                    put("grades", grades)
                    put("orderedGamesSha256", LottoDesignRecordJson.hash(games))
                    if (games.size <= LottoBatchCoverage.PORTFOLIO_SIZE) put("orderedMasks", games)
                }
            }
            for ((source, pool) in pools) {
                record("$source.raw", pool.masks)
                for ((ranking, selected) in pool.selections) {
                    val key = "$source.$ranking"
                    record("$key.top260", selected.top260)
                    for ((range, portfolio) in listOf("top" to selected.fromTop, "full" to selected.fromFull)) {
                        record("$key.$range.first5", portfolio.take(LottoRoundPortfolio.GAMES_PER_SET))
                        record("$key.$range.first20", portfolio)
                    }
                }
            }
            val prefix = lines.take(round - 1).joinToString("\n", postfix = "\n")
            write("round-$round.json", mapOf("planHash" to planHash, "round" to round, "throughRound" to round - 1,
                "historySha256" to LottoDesignRecordJson.hash(prefix.toByteArray()), "seed" to seed(round).toString(),
                "winning" to answer.numbers, "bonus" to answer.bonus, "stages" to stages))
            println("${round}회 완료")
        }
        write("summary.json", mapOf("planHash" to planHash, "status" to "complete", "roundCount" to targets.count(),
            "elapsedMs" to (System.nanoTime() - start) / 1_000_000, "stages" to totals.mapValues { it.value.json() }))
    } catch (error: Exception) {
        write("failure.json", mapOf("round" to current, "planHash" to planHash, "reason" to error.stackTraceToString()))
        throw error
    }
}
