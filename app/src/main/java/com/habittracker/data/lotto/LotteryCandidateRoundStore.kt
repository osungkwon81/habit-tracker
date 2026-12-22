package com.habittracker.data.lotto

import android.util.Log
import androidx.room.withTransaction
import com.habittracker.data.local.HabitTrackerDatabase
import com.habittracker.data.local.PensionNumberDrawRow
import com.habittracker.data.local.LottoRecommendationGameRow
import com.habittracker.data.local.entity.LottoDrawEntity
import com.habittracker.data.local.entity.LotteryCandidateRoundSummaryEntity
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

internal class LotteryCandidateRoundStore(
    private val product: LotteryProduct,
    private val database: HabitTrackerDatabase,
    private val archive: LotteryCandidateArchive,
    private val requestBackup: () -> Unit,
) {
    private val dao = database.habitDao()
    private val gate = Mutex()

    suspend fun migrateLatestPools() = withContext(Dispatchers.IO) {
        gate.withLock {
            val index = archive.historyIndex(product)
            val policyField = if (product == LotteryProduct.LOTTO_645) "\"poolPolicy\":\"$LOTTO_POOL_POLICY_PREFIX"
                else "\"poolPolicy\":\"${latestPoolPolicy(product)}\""
            val migrated = dao.getMigratedCandidateRounds(product.name, policyField).toSet()
            for (batch in index.rounds.filterNot(migrated::contains).chunked(PAGE_SIZE)) {
                val rows = load(batch, index, strict = false)
                for (row in rows) {
                    if (CANDIDATE_RECORD_READ_ERROR in row.notes) continue
                    Log.i("LotteryCandidates", "phase=latest-pool-migration product=$product round=${row.round} pools=${row.totals?.poolCount} strategies=${row.lottoPools.keys}")
                }
            }
        }
    }

    suspend fun page(before: Int?): CandidateHistoryPage = withContext(Dispatchers.IO) {
        gate.withLock {
            if (product == LotteryProduct.PENSION_720) return@withLock pensionPage(before)
            val index = archive.historyIndex(product)
            val first = listOfNotNull(index.rounds.lastOrNull(), dao.getFirstCandidateSummaryRound(product.name)).minOrNull()
                ?: return@withLock CandidateHistoryPage(emptyList(), false)
            val upper = before?.toLong() ?: Long.MAX_VALUE
            val draws = dao.getCandidatePageRounds(product.name, first, upper, PAGE_SIZE + 1)
            val recorded = index.rounds.asSequence().filter { it < upper }.take(PAGE_SIZE + 1).toList()
            val rounds = (draws + recorded).distinct().sortedDescending()
            val pageRounds = rounds.take(PAGE_SIZE)
            val rows = load(pageRounds, index, strict = false)
            if (rows.isEmpty()) return@withLock CandidateHistoryPage(emptyList(), false)
            // 저장 추천은 후보 파일과 별도로 바뀌므로 조회 시점의 기록을 결합한다.
            val rowsWithRecommendations = database.withTransaction {
                val drawsByRound = dao.getLottoDrawsByRoundNos(pageRounds).associateBy { it.roundNo }
                val byRound = dao.getSavedLottoRecommendationGames(pageRounds).groupBy { it.roundNo }
                rows.map { row ->
                    val results = byRound[row.round].orEmpty().groupBy { it.strategy }.mapValues { (_, tickets) ->
                        lottoResult(tickets, drawsByRound[row.round])
                    }
                    row.copy(lottoRecommendations = results)
                }
            }
            val studyRounds = index.slotStudies.keys + dao.getMigratedCandidateRounds(product.name, "\"slotStudies\":{")
            val masks = mutableMapOf<LastSlotStudy, MutableMap<Int, Int>>()
            fun countResults(batch: List<CandidateRoundResult>) {
                for (row in batch) for ((kind, observation) in row.slotStudies) {
                    val mask = observation.hitMask(product == LotteryProduct.PENSION_720) ?: continue
                    val counts = masks.getOrPut(kind) { mutableMapOf() }
                    counts[mask] = counts.getOrDefault(mask, 0) + 1
                }
            }
            countResults(rows)
            for (batch in (studyRounds - pageRounds.toSet()).chunked(PAGE_SIZE)) countResults(load(batch, index, strict = false))
            CandidateHistoryPage(rowsWithRecommendations, rounds.size > PAGE_SIZE, masks)
        }
    }

    private fun lottoResult(tickets: List<LottoRecommendationGameRow>, draw: LottoDrawEntity?): CandidateTicketResult {
        val wins = sortedMapOf<String, Int>()
        if (draw != null) {
            val winning = draw.numbers().toSet()
            for (ticket in tickets) {
                val numbers = ticket.numbers()
                val matches = numbers.count(winning::contains)
                if (matches < 3) continue
                val grade = regularCandidateGrades(matches, numbers.joinToString(","), draw, null, false, null).single()
                wins[grade] = wins.getOrDefault(grade, 0) + 1
            }
        }
        return CandidateTicketResult(tickets.size, wins, awaitingDraw = draw == null)
    }

    // 개인 기록만 있는 회차도 후보 파일 유무와 관계없이 표시한다.
    private suspend fun pensionPage(before: Int?): CandidateHistoryPage = database.withTransaction {
        val rounds = dao.getPensionResultRounds(before?.toLong() ?: Long.MAX_VALUE, PAGE_SIZE + 1)
        if (rounds.isEmpty()) return@withTransaction CandidateHistoryPage(emptyList(), false)
        val page = rounds.take(PAGE_SIZE)
        val saved = pensionResults(dao.getVisiblePensionResultNumbers(page))
        val purchases = pensionResults(dao.getNumberedPensionPurchases(page))
        val rows = page.map { round ->
            val result = saved[round] ?: purchases.getValue(round)
            CandidateRoundResult(
                round = round, totals = null, notes = emptyList(),
                bonusKnown = !result.awaitingDraw && !result.awaitingBonus,
                recommendation = saved[round], pensionPurchases = purchases[round],
            )
        }
        CandidateHistoryPage(rows, rounds.size > PAGE_SIZE)
    }

    private fun pensionResults(rows: List<PensionNumberDrawRow>): Map<Int, CandidateTicketResult> =
        rows.groupBy { it.roundNo }.mapValues { (_, entries) ->
            val draw = entries.first()
            val numbers = entries.mapNotNull { it.number }
            val wins = sortedMapOf<PensionLotteryPrizeRank, Int>()
            for (number in numbers) {
                val hits = calculatePensionLotteryPrizeHits(number, draw.winningNumber, draw.bonusNumber)
                val setRanks = hits.map { if (it.rank == PensionLotteryPrizeRank.SECOND) PensionLotteryPrizeRank.FIRST else it.rank }.distinct()
                for (rank in setRanks) wins[rank] = wins.getOrDefault(rank, 0) + 1
            }
            val grades = wins.mapKeys { (rank, _) -> when (rank) {
                PensionLotteryPrizeRank.FIRST -> "1_AND_2"
                PensionLotteryPrizeRank.BONUS -> "BONUS"
                else -> rank.label.removeSuffix("등")
            } }
            CandidateTicketResult(numbers.size, grades, awaitingDraw = draw.winningNumber == null,
                awaitingBonus = draw.winningNumber != null && draw.bonusNumber == null, pensionNumbers = numbers.toSet(),
                hiddenCount = entries.count { it.hiddenOnly })
        }

    suspend fun prepareForNotification(round: Int) = withContext(Dispatchers.IO) {
        gate.withLock {
            load(listOf(round), archive.historyIndex(product), strict = true)
        }
        Unit
    }

    private suspend fun inputThrough(last: Int) = when (product) {
        LotteryProduct.LOTTO_645 -> LotteryResearchInput(product, lotto = dao.getLottoDrawsThrough(last))
        LotteryProduct.PENSION_720 -> LotteryResearchInput(product, pension = dao.getPensionDrawsThrough(last))
    }

    private suspend fun load(rounds: List<Int>, index: LotteryCandidateArchive.HistoryIndex, strict: Boolean): List<CandidateRoundResult> {
        if (rounds.isEmpty()) return emptyList()
        val saved = dao.getCandidateSummaries(product.name, rounds).associateBy { it.roundNo }
        val rows = mutableMapOf<Int, CandidateRoundResult>()
        val keys = rounds.associateWith(index::sourceKey)
        for (round in rounds) {
            val entry = saved[round] ?: continue
            val currentKey = keys.getValue(round)
            val sourceMissing = entry.sourceKey.isNotEmpty() && (currentKey.isEmpty() ||
                entry.sourceKey != currentKey && index.sources[round].orEmpty().none { it.isFile })
            if (!sourceMissing && entry.sourceKey != currentKey) continue
            try {
                val row = decodeSummary(product, round, entry.summaryJson, sourceMissing) ?: continue
                rows[round] = if (sourceMissing) row.copy(notes = row.notes + "후보 원본 파일 없음 · 저장된 집계") else row
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                Log.w("LotteryCandidates", "product=$product round=$round phase=read-summary", error)
                if (sourceMissing) throw error
            }
        }
        val missing = rounds.filterNot(rows::containsKey)
        if (missing.isNotEmpty()) {
            val last = missing.max()
            val input = inputThrough(last)
            val updates = mutableListOf<LotteryCandidateRoundSummaryEntity>()
            for (round in missing) {
                val row = archive.historyRound(input, round, index, strict)
                rows[round] = row
                if (CANDIDATE_RECORD_READ_ERROR !in row.notes) {
                    updates += LotteryCandidateRoundSummaryEntity(product.name, round, keys.getValue(round), encodeSummary(product, row))
                }
            }
            if (updates.isNotEmpty()) {
                val current = archive.historyIndex(product)
                check(updates.all { current.sourceKey(it.roundNo) == it.sourceKey }) { "${last}회까지의 후보 기록이 변경되었습니다. 다시 조회해 주세요." }
                database.withTransaction {
                    // 파일을 읽는 동안 정정된 당첨번호로 이전 집계가 다시 저장되는 것을 막는다.
                    check(inputThrough(last) == input) { "${last}회까지의 당첨번호가 변경되었습니다. 다시 조회해 주세요." }
                    dao.saveCandidateSummaries(updates)
                }
                requestBackup()
            }
        }
        return rounds.map(rows::getValue)
    }

    private companion object {
        const val PAGE_SIZE = 20
    }
}

private fun gradeCountsKey(product: LotteryProduct) = if (product == LotteryProduct.PENSION_720) "sixDigitSetGrades" else "grades"
private const val LATEST_POOL_POLICY = "last-completed-pool-v1"
private const val LOTTO_POOL_POLICY_PREFIX = "last-completed-pool-per-strategy-"
private const val PREVIOUS_LOTTO_POOL_POLICY = "${LOTTO_POOL_POLICY_PREFIX}v1"
private fun latestPoolPolicy(product: LotteryProduct) =
    if (product == LotteryProduct.LOTTO_645) "${LOTTO_POOL_POLICY_PREFIX}v2" else LATEST_POOL_POLICY

private fun encodeSummary(product: LotteryProduct, row: CandidateRoundResult): String {
    fun arm(value: LottoGapBatchArm) = mapOf("wins" to value.wins, "grades" to value.grades)
    fun totals(value: CandidateRoundTotals) = mapOf(
        "poolCount" to value.poolCount, "direct" to value.direct,
        "generated" to value.generatedHits, "ranked" to value.rankedHits,
        gradeCountsKey(product) to requireNotNull(value.grades).mapValues { (_, count) -> listOf(count.generated, count.ranked) },
    )
    val strategyFields = if (product == LotteryProduct.LOTTO_645) mapOf(
        "lottoPools" to row.lottoPools.mapValues { (_, value) -> value?.let(::totals) },
        "selectionRangeStudies" to row.lottoRangeStudies.mapValues { it.value.json() },
        "frequencyPoolStudies" to row.lottoFrequencyPools.mapValues { it.value.json() },
    ) else mapOf("pensionPools" to row.pensionPools.map { pool ->
        mapOf("label" to pool.label, "completedAt" to pool.completedAt,
            "grades" to pool.grades?.mapValues { (_, count) -> listOf(count.generated, count.ranked) },
            "issuedCount" to pool.issuedCount, "issuedGrades" to pool.issuedGrades)
    })
    return LottoDesignRecordJson.encode(strategyFields + mapOf(
        "poolPolicy" to latestPoolPolicy(product),
        "totals" to row.totals?.let(::totals),
        "notes" to row.notes, "report" to row.middleGapReport, "bonusKnown" to row.bonusKnown,
        "pensionRankedWinners" to row.pensionRankedWinners,
        "slotStudies" to row.slotStudies.takeIf { it.isNotEmpty() }?.entries?.associate { it.key.policy to it.value.json() },
        "batches" to row.lottoBatches.map { batch -> mapOf(
            "strategy" to batch.strategy, "time" to batch.generatedAt, "planned" to batch.plannedFirstFive,
            "before" to arm(batch.before), "after" to arm(batch.after),
        ) },
    ))
}

private fun decodeSummary(product: LotteryProduct, round: Int, json: String, sourceMissing: Boolean): CandidateRoundResult? = with(LottoDesignRecordJson) {
    val value = decode(json.toByteArray(Charsets.UTF_8))
    val oldSummary = value["poolPolicy"] != latestPoolPolicy(product)
    if (oldSummary && !sourceMissing) return@with null
    if (product == LotteryProduct.PENSION_720 && "pensionPools" !in value && !sourceMissing) return@with null
    val hasLottoStrategyPools = product == LotteryProduct.LOTTO_645 &&
        (!oldSummary || value["poolPolicy"] == PREVIOUS_LOTTO_POOL_POLICY)
    fun arm(raw: Any?): LottoGapBatchArm {
        val fields = objectValue(raw)
        return LottoGapBatchArm(integer(fields.getValue("wins")), fields.getValue("grades")?.let {
            list(it).map { grade -> grade?.let(::string) }
        })
    }
    fun gradeCountsFrom(raw: Any?): Map<String, CandidateGradeCount> = objectValue(raw).mapValues { (_, pair) ->
        val counts = list(pair)
        CandidateGradeCount(integer(counts[0]), integer(counts[1]))
    }
    fun totalsFrom(raw: Any?): CandidateRoundTotals {
        val fields = objectValue(raw)
        val key = gradeCountsKey(product)
        val oldPensionCounts = product == LotteryProduct.PENSION_720 && key !in fields && "grades" in fields
        val grades = if (oldPensionCounts) null else gradeCountsFrom(fields.getValue(key))
        return CandidateRoundTotals(integer(fields.getValue("poolCount")), fields.getValue("direct") as Boolean, grades,
            integer(fields.getValue("generated")), integer(fields.getValue("ranked")))
    }
    val unknownPoolPolicy = oldSummary && !hasLottoStrategyPools && value["poolPolicy"] != LATEST_POOL_POLICY
    val totals = value.getValue("totals")?.takeUnless { unknownPoolPolicy }?.let(::totalsFrom)
    if (totals != null && totals.grades == null && !sourceMissing) return@with null
    val lottoPools = if (hasLottoStrategyPools)
        objectValue(value.getValue("lottoPools")).mapValues { (_, raw) -> raw?.let(::totalsFrom) } else emptyMap()
    val rangeStudies = value["selectionRangeStudies"]?.let { objectValue(it).mapValues { entry -> LottoSelectionRangeStudy.from(entry.value) } }.orEmpty()
    val frequencyPools = value["frequencyPoolStudies"]?.let { objectValue(it).mapValues { entry -> LottoFrequencyPoolResult.from(entry.value) } }.orEmpty()
    val batches = list(value.getValue("batches")).map { raw ->
        val fields = objectValue(raw)
        LottoGapBatchComparison(string(fields.getValue("strategy")), fields.getValue("time") as String?,
            arm(fields.getValue("before")), arm(fields.getValue("after")), fields.getValue("planned") as Boolean)
    }
    val bonusKnown = product == LotteryProduct.LOTTO_645 || value.getValue("bonusKnown") as Boolean
    val notes = list(value.getValue("notes")).map(::string) + when {
        unknownPoolPolicy -> listOf("마지막 후보 묶음 확인 불가")
        oldSummary && !hasLottoStrategyPools -> listOf("이전 집계 · 전략별 후보 확인 불가")
        else -> emptyList()
    }
    if (product == LotteryProduct.PENSION_720 && totals != null && "pensionRankedWinners" !in value && !sourceMissing) return@with null
    val winners = value["pensionRankedWinners"]?.let { raw -> objectValue(raw).mapValues { (_, numbers) -> list(numbers).map(::string) } }
    val pensionPools = value["pensionPools"]?.let { raw ->
        list(raw).map { item ->
            val fields = objectValue(item)
            PensionPoolStages(string(fields.getValue("label")), fields["completedAt"] as? String,
                fields["grades"]?.let(::gradeCountsFrom), fields["issuedCount"]?.let(::integer),
                fields["issuedGrades"]?.let { objectValue(it).mapValues { (_, count) -> integer(count) } })
        }
    }.orEmpty()
    CandidateRoundResult(round, totals, notes, bonusKnown, value.getValue("report") as String?, batches, pensionRankedWinners = winners,
        slotStudies = value["slotStudies"]?.let { raw -> objectValue(raw).map { (policy, study) ->
            LastSlotStudy.entries.single { it.policy == policy } to LastSlotComparison.from(objectValue(study))
        }.toMap() }.orEmpty(), lottoPools = lottoPools, lottoRangeStudies = rangeStudies, lottoFrequencyPools = frequencyPools,
        pensionPools = pensionPools)
}
