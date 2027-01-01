package com.habittracker.data.lotto

import android.content.Context
import android.content.ContextWrapper
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import com.habittracker.ui.lotto.PensionPairMethod
import com.habittracker.ui.lotto.PensionLotteryGenerationSnapshot
import com.habittracker.ui.lotto.forFourDigits
import com.habittracker.ui.lotto.pairMethod
import com.habittracker.ui.lotto.isFourDigitsReplacement
import com.habittracker.ui.lotto.PensionGenerationTrace
import com.habittracker.ui.lotto.PensionLotteryGeneratedNumber
import com.habittracker.ui.lotto.PensionLotteryGenerationType
import com.habittracker.ui.lotto.generatePensionExperimentBatch
import com.habittracker.ui.lotto.generatePensionOperatingBatch
import com.habittracker.ui.lotto.buildPensionLotteryPerformance
import com.habittracker.data.local.entity.PensionLotteryGeneratedNumberEntity
import java.io.File
import java.io.IOException
import java.lang.reflect.InvocationTargetException
import java.time.Instant
import java.util.UUID
import kotlin.random.Random
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.flow.first
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class PensionExperimentFlowTest {
    private fun draws(last: Int = 60) = (last downTo 1).map { PensionLotteryDrawEntity(it, it % 5 + 1, (it * 7919 % 1_000_000).toString().padStart(6, '0')) }
    private val target get() = draws(61).first()

    @Test fun laboratoryReplaysFrozenNumbersAndKeepsEachMethodSeparate() {
        val history = pensionHistoryThrough345()
        // 939와 T04의 시드 순번 0 발급표. 앞자리 0, 재정렬, 동점과 기존 1등을 대조한다.
        val examples = listOf(
            Triple(18, "786300 519323 106744 716309", "786300 519303 106744 716359"),
            Triple(19, "909701 099394 429395 889819", "919701 099394 429395 889359"),
            Triple(150, "365343 957324 355335 227327", "365363 957324 355385 227327"),
            Triple(283, "653503 763577 653508 763519", "653583 763527 653508 763519"),
            Triple(284, "172356 012387 172358 012309", "172356 012327 172358 012309"),
            Triple(304, "281920 234931 584934 274949", "281920 234931 584964 274949"),
            Triple(328, "409021 329022 599013 329018", "709021 329022 599053 329044"),
            Triple(337, "842812 852636 512887 142898", "842892 852636 512887 142818"),
            Triple(346, "599840 219836 189877 229829", "219836 189817 599848 229829"),
        )
        for ((round, one, two) in examples) {
            val prior = history.filter { it.roundNo < round }
            val numbers = PensionLaboratoryNumbers(prior).generate()
            assertEquals("${round}회 실험 1", one.split(' '), numbers.getValue(PensionLabMethod.MOVEMENT))
            assertEquals("${round}회 실험 2", two.split(' '), numbers.getValue(PensionLabMethod.UNUSED_TEN))
            val random = numbers.getValue(PensionLabMethod.UNIFORM)
            assertEquals(4, random.distinct().size)
            assertTrue(random.all { it.matches(Regex("[0-9]{6}")) })
            if (round == 19) assertEquals(numbers, PensionLaboratoryNumbers(prior).generate())
        }
    }

    @Test fun laboratoryFreezesBeforeDeadlineAndNeverRegistersPurchasesOrBackfills() = runBlocking {
        val fixture = PensionRecordFixture()
        val database = androidx.room.Room.inMemoryDatabaseBuilder(
            fixture.context, com.habittracker.data.local.HabitTrackerDatabase::class.java,
        ).build()
        try {
            val dao = database.habitDao()
            val history = PensionLotterySeedData.draws.associateBy { it.roundNo }
            for (r in 1..18) dao.upsertPensionLotteryDraw(history.getValue(r))
            var clock = lotteryEvaluationDeadline(LotteryProduct.PENSION_720, 19).minusDays(1)
            var backups = 0
            val lab = PensionLaboratory(fixture.context, database, { backups++ }) { clock }
            assertNull(lab.prepare())
            val pending = lab.observe().first()
            assertEquals(0, pending.comparisons.single().count)
            val frozen = pending.rounds.single()
            assertEquals(19, frozen.round)
            assertEquals(PensionLabVersion.CURRENT, frozen.version)
            assertEquals(setOf("9390000818969", "T04", "uniform"), frozen.sets.keys.map { it.id }.toSet())
            assertEquals(12, frozen.sets.values.sumOf { it.size })
            assertTrue(frozen.sets.values.flatten().all { it.positions == null && it.rank == null })
            clock = clock.plusHours(1)
            assertNull(lab.prepare())
            assertEquals(frozen, lab.observe().first().rounds.single())
            assertEquals(1, backups)
            clock = lotteryEvaluationDeadline(LotteryProduct.PENSION_720, 20)
            dao.upsertPensionLotteryDraw(history.getValue(19).copy(winningNumber = "919701", bonusNumber = "099394"))
            val report = lab.observe().first()
            assertEquals(19, report.rounds.single().round)
            assertEquals(1, report.comparisons.single().count)
            val totals = report.comparisons.single().totals.getValue(PensionLabMethod.UNUSED_TEN)
            assertEquals(1, totals.winningRounds)
            assertEquals(1, totals.byRank[PensionLotteryPrizeRank.FIRST])
            assertEquals(1, totals.byRank[PensionLotteryPrizeRank.BONUS])
            assertFalse(totals.byRank.containsKey(PensionLotteryPrizeRank.SECOND))
            assertEquals(0, totals.exactFive)
            assertTrue(dao.getPensionLotteryPurchasesByRound(19).isEmpty())
            assertTrue(dao.observePensionLotteryGeneratedNumbers().first().isEmpty())
            dao.upsertPensionLotteryDraw(history.getValue(20))
            assertEquals(listOf(21, 19), lab.observe().first().rounds.map { it.round })
            assertEquals(2, backups)
        } finally {
            database.close()
        }
    }

    @Test fun laboratoryKeepsFrozenLegacyRoundAndSeparatesNewTotals() = runBlocking {
        val fixture = PensionRecordFixture()
        val database = androidx.room.Room.inMemoryDatabaseBuilder(
            fixture.context, com.habittracker.data.local.HabitTrackerDatabase::class.java,
        ).build()
        try {
            val dao = database.habitDao()
            val history = PensionLotterySeedData.draws.associateBy { it.roundNo }
            for (r in 1..18) dao.upsertPensionLotteryDraw(history.getValue(r))
            var clock = lotteryEvaluationDeadline(LotteryProduct.PENSION_720, 19).minusDays(1)
            val lab = PensionLaboratory(fixture.context, database, {}) { clock }
            val original = mapOf(
                "version" to 1, "round" to 19, "through" to 18, "fixedAt" to clock.toString(),
                "inputHash" to pensionGenerationInputHash(dao.getAllPensionLotteryDraws()),
                "settings" to mapOf("implementation" to "pension-laboratory-v1"),
                "numbers" to mapOf(
                    "310138435241" to listOf("919701", "099394", "834187", "889309"),
                    "820004447280" to listOf("859219", "859819", "859216", "879219"),
                    "uniform" to listOf("000001", "000002", "000003", "000004"),
                ),
            )
            val file = File(fixture.root, "lottery-candidates/pension-laboratory/19.json")
            check(file.parentFile!!.mkdirs())
            fixture.write(file, original + ("recordHash" to LottoDesignRecordJson.hash(original)))
            val bytes = file.readBytes()
            assertEquals(PensionLabVersion.PREVIOUS, lab.observe().first().rounds.single().version)
            assertArrayEquals(bytes, file.readBytes())
            clock = lotteryEvaluationDeadline(LotteryProduct.PENSION_720, 20).minusDays(1)
            dao.upsertPensionLotteryDraw(history.getValue(19).copy(bonusNumber = "859819"))
            assertNull(lab.prepare())
            clock = lotteryEvaluationDeadline(LotteryProduct.PENSION_720, 21)
            dao.upsertPensionLotteryDraw(history.getValue(20))
            val groups = lab.observe().first().comparisons.associateBy { it.version }
            val legacy = groups.getValue(PensionLabVersion.PREVIOUS)
            val current = groups.getValue(PensionLabVersion.CURRENT)
            assertEquals(1, legacy.count)
            assertEquals(1, current.count)
            assertEquals(3, legacy.totals.getValue(PensionLabMethod.RANK).exactFive)
            assertEquals(4, current.totals.getValue(PensionLabMethod.MOVEMENT).setCount)
            assertFalse(current.totals.containsKey(PensionLabMethod.RANK))
            assertArrayEquals(bytes, file.readBytes())
        } finally {
            database.close()
        }
    }

    private fun pensionHistoryThrough345(): List<PensionLotteryDrawEntity> {
        // 두 방식 모두 회차와 여섯 자리만 쓰므로 보충한 테스트 행의 조는 임의의 값이다.
        val supplement = listOf(
            "642752", "125905", "439582", "698740", "008973", "956029", "259311", "791034",
            "668912", "354154", "136515", "194892", "194929", "051131", "574169", "980317",
            "408182",
        ).mapIndexed { i, n -> PensionLotteryDrawEntity(329 + i, 1, n) }
        return (PensionLotterySeedData.draws.filter { it.roundNo <= 328 } + supplement)
            .sortedByDescending { it.roundNo }
    }

    @Test fun case18487575MatchesBothPairsOfTheFrozenExperiment() {
        val history = pensionHistoryThrough345()
        val digest = java.security.MessageDigest.getInstance("SHA-256")
        for (round in 2..345) {
            val prior = history.filter { it.roundNo < round }
            val first = PensionCase18487575(prior).pair(1, null, emptySet())
            val last = PensionCase18487575(prior).pair(3, first.last(), first.toSet())
            val issued = first + last
            assertTrue("${round}회", issued.zipWithNext().all { (a, b) ->
                a.last() < b.last() && a.indices.count { a[it] != b[it] } >= 3
            })
            assertTrue("${round}회", prior.none { it.winningNumber in issued })
            if (round == 302) assertEquals(listOf("979920", "639927", "009988", "639929"), issued)
            digest.update(("$round " + issued.joinToString(" ") + "\n").toByteArray())
        }
        // research/pension/pair-18296151-345/issued-H4.dat
        assertEquals("286946349043d6e56d9f8b11c0da0dcb1cb2f30e28ad1241b6e34cc111e642ba",
            digest.digest().joinToString("") { "%02x".format(it) })
    }

    @Test fun case6170005370782ReplaysTheFrozenSelectionAndOnlyAdjustsOneTen() {
        val history = pensionHistoryThrough345()
        val digest = java.security.MessageDigest.getInstance("SHA-256")
        val examples = mapOf(
            32 to "835392 595345 268376 898339",
            54 to "675354 071375 091336 461377",
            283 to "653503 763527 653508 763519",
            284 to "172356 012357 172358 012309",
            302 to "979920 639927 009988 639929",
            346 to "219836 189877 599848 229829",
        )
        var changed = 0
        for (round in 18..346) {
            val prior = history.filter { it.roundNo < round }
            val generator = PensionCase18487575(prior)
            fun issue(adjust: Boolean): List<String> {
                val first = generator.pair(1, null, emptySet(), useCase6170005370782 = adjust)
                return first + generator.pair(3, first.last(), first.toSet(), useCase6170005370782 = adjust)
            }
            val original = issue(false)
            val issued = issue(true)
            examples[round]?.let { assertEquals(it, issued.joinToString(" ")) }
            if (round <= 282) digest.update(issued.joinToString("").toByteArray())
            if (original != issued) changed++
            assertTrue(issued.indices.count { issued[it] != original[it] } <= 1)
            issued.forEachIndexed { i, number ->
                assertEquals(original[i].removeRange(4, 5), number.removeRange(4, 5))
            }
            assertTrue(prior.none { it.winningNumber in issued })
            assertTrue(issued.zipWithNext().all { (a, b) ->
                a.last() < b.last() && a.indices.count { a[it] != b[it] } >= 3
            })
        }
        // 실험에서 283회 이후를 열기 전 고정한 18~282회 네 세트의 순서 포함 해시.
        assertEquals("37ac2f711c84826ebeabd4e4a88173a4b786633e7fbdba75490d88625a280a10",
            digest.digest().joinToString("") { "%02x".format(it) })
        assertEquals(68, changed)
    }

    @Test fun case6170005370782SoldOutKeepsTheAdjustedSuffixAndOriginalReplacementRule() {
        val prior = pensionHistoryThrough345().filter { it.roundNo < 283 }
        val generator = PensionCase18487575(prior)
        val first = generator.pair(1, null, emptySet(), useCase6170005370782 = true)
        val last = generator.pair(3, first.last(), first.toSet(), useCase6170005370782 = true)
        val fixed = mapOf(1 to first[0], 3 to last[0], 4 to last[1])
        val blocked = (first + last).toSet()
        assertEquals("763527", first[1])
        val replaced = generator.replacement(2, first[1], fixed, blocked)
        assertEquals("133527", replaced)
        assertEquals(first[1].takeLast(4), replaced.takeLast(4))
        assertNotEquals(replaced, generator.replacement(2, replaced, fixed, blocked + replaced))
    }

    @Test fun case18487575KeepsTheSuffixAndBothNeighborsOnReplacement() {
        val prior = PensionLotterySeedData.draws.filter { it.roundNo < 302 }.sortedByDescending { it.roundNo }
        val generator = PensionCase18487575(prior)
        val first = generator.pair(1, null, emptySet())
        val last = generator.pair(3, first.last(), first.toSet())
        val fixed = mapOf(1 to first[0], 3 to last[0], 4 to last[1])
        val blocked = (first + last).toSet()
        val changed = generator.replacement(2, first[1], fixed, blocked)
        assertTrue(changed !in blocked)
        assertEquals(first[1].takeLast(4), changed.takeLast(4))
        assertTrue(listOf(first[0], last[0]).all { other -> other.indices.count { other[it] != changed[it] } >= 3 })
        val alternative = generator.pair(1, null, setOf(first[1]))
        assertEquals(first[0], alternative[0])
        assertNotEquals(first[1], alternative[1])
        assertEquals(first[1].takeLast(4), alternative[1].takeLast(4))
        val following = generator.pair(3, alternative[1], alternative.toSet())
        assertTrue(alternative[1].indices.count { alternative[1][it] != following[0][it] } >= 3)
        assertNotEquals(changed, generator.replacement(2, changed, fixed, blocked + changed))
    }

    @Test fun pairedGenerationKeepsOriginalMethodOnReplacements() {
        val input = PensionLotteryGenerationSnapshot(301, "input", "{}")
        for (method in PensionPairMethod.entries) {
            val original = input.forFourDigits(method)
            val replacement = original.forFourDigits(method, replacement = true)
            assertEquals(method, original.pairMethod)
            assertEquals(method, replacement.pairMethod)
            assertTrue(replacement.isFourDigitsReplacement)
            assertEquals(original, replacement.forFourDigits(method))
        }
    }

    @Test fun frozenFreshAndReusedBatchesReproduceTheFirstHistoricalSeed() {
        val round = 157
        val history = PensionLotterySeedData.draws.filter { it.roundNo < round }.sortedByDescending { it.roundNo }
        val model = LotteryPatternModel()
        val seed = 0x145B2L + round * 1_000_003L
        val pools = mutableMapOf<String, Any?>()
        val stages = mutableListOf<Map<String, Any?>>()
        com.habittracker.ui.lotto.generateTrackedPension(history, seed, 1.0, patternModel = model) { stage ->
            val pool = stage.getValue("pool")
            val ref = LottoDesignRecordJson.hash(pool)
            pools[ref] = pool
            stages += (stage - "pool") + ("poolRef" to ref)
        }
        val input = LotteryResearchInput(LotteryProduct.PENSION_720, pension = history)
        val frozen = mapOf("preDraw" to true, "inputHash" to LottoDesignRecordJson.hash(input.generationJson()),
            "operatingModel" to model.json(), "pools" to pools, "models" to mapOf("baseline" to
                mapOf("seed" to seed.toString(), "stages" to stages)))
        val proposal = PensionShortlistComparison.freezeBatches(frozen, input, round, "baseline") {}
        val saved = LottoDesignRecordJson.decode(LottoDesignRecordJson.encode(proposal).toByteArray())
        val games = LottoDesignRecordJson.objectValue(saved.getValue("games"))
        assertEquals(listOf("459973", "341748", "431215", "198780"), games["fresh"])
        assertEquals(listOf("459973", "637062", "348995", "267347"), games["reuse"])
        val spread = PensionShortlistComparison.freezeSpread(frozen, input, round, "baseline") {}
        val registered = LottoDesignRecordJson.decode(LottoDesignRecordJson.encode(spread).toByteArray())
        PensionShortlistComparison.checkBatchSource(registered, frozen)
        val spreadGames = LottoDesignRecordJson.objectValue(registered.getValue("games"))
        assertEquals(games["fresh"], spreadGames["existing"])
        assertEquals(listOf("637203", "969758", "758135", "543930"), spreadGames["spread"])
        val spreadResult = PensionShortlistComparison.evaluateSpread(registered, "000030")
        assertEquals(mapOf("existing50" to false, "fixedSpread50" to true, "spread50" to true,
            "existing4" to false, "spread4" to true), spreadResult["hits"])
        val pairHits = LottoDesignRecordJson.list(spreadResult.getValue("byType")).map(LottoDesignRecordJson::objectValue)
        assertEquals(listOf(false, true, true, true), pairHits.map { it["fixedSpread"] })
        val shortlists = LottoDesignRecordJson.list(registered.getValue("pairs")).map(LottoDesignRecordJson::objectValue)
        fun suffixes(key: String) = shortlists.flatMap { pair ->
            LottoDesignRecordJson.list(pair.getValue(key)).map { LottoDesignRecordJson.string(it).takeLast(2) }
        }.toSet()
        assertEquals(listOf(47, 82, 82), listOf("existing", "fixedSpread", "spread").map { suffixes(it).size })
        fun hits(target: String) = PensionShortlistComparison.batchHits(saved, target)
        assertEquals(mapOf("fresh" to true, "reuse" to false), hits("000048"))
        assertEquals(mapOf("fresh" to false, "reuse" to true), hits("000062"))
        assertEquals(mapOf("fresh" to true, "reuse" to true), hits("000073"))
        assertEquals(mapOf("fresh" to false, "reuse" to false), hits("000003"))
        assertNull(PensionShortlistComparison.assessCoverage(saved - "suffixCoverage", "000073"))
        val cases = (0..99).map { suffix ->
            val number = suffix.toString().padStart(6, '0')
            val outcome = requireNotNull(PensionShortlistComparison.assessCoverage(saved, number))
            for ((arm, hit) in hits(number)) {
                assertEquals(hit, LottoDesignRecordJson.objectValue(outcome.getValue(arm))["outcome"] == "HIT")
            }
            outcome
        }
        for (arm in listOf("fresh", "reuse")) {
            val values = cases.map { LottoDesignRecordJson.objectValue(it.getValue(arm)) }
            val frozenCoverage = LottoDesignRecordJson.objectValue(LottoDesignRecordJson.objectValue(saved.getValue("suffixCoverage")).getValue(arm))
            val generated = LottoDesignRecordJson.list(frozenCoverage.getValue("generated")).size
            val ranked = LottoDesignRecordJson.list(frozenCoverage.getValue("ranked")).size
            assertEquals(100 - generated, values.count { it["outcome"] == "ABSENT" })
            assertEquals(generated - ranked, values.count { it["outcome"] == "SHORTLIST_LOSS" })
            assertEquals(ranked - 4, values.count { it["outcome"] == "FINAL_LOSS" })
            assertEquals(4, values.count { it["outcome"] == "HIT" })
        }
    }

    @Test fun uniformCoverageCountsRepeatedSuffixesOnceAcrossIndependentShortlists() {
        val pool = (0 until 250).map { it.toString().padStart(4, '0') + if (it == 249) "07" else "05" }
        val coverage = PensionShortlistComparison.SuffixCoverage()
        coverage.observe(pool, pool.take(50))
        val first = coverage.snapshot(1)
        assertEquals(listOf("05", "07"), first["generated"])
        assertEquals(listOf("05"), first["ranked"])
        assertEquals(1.2, LottoDesignRecordJson.decimal(first["uniformExpectedRanked"]), 1e-12)
        coverage.observe(pool, pool.takeLast(50))
        val second = coverage.snapshot(2)
        assertEquals(listOf("05", "07"), second["ranked"])
        assertEquals(1.36, LottoDesignRecordJson.decimal(second["uniformExpectedRanked"]), 1e-12)
    }

    @Test fun frozenShortlistsUseTheSamePoolAndCountOnlyExactRegularGradesThreeToFive() {
        val pool = listOf("012345", "912345", "082345", "099345", "017745") +
            (0 until 245).map { it.toString().padStart(6, '0') }
        val ref = LottoDesignRecordJson.hash(pool)
        val scores = DoubleArray(250) { pool[it].last().digitToInt().toDouble() }
        val ranked = PensionShortlistComparison.shortlist(pool, scores, emptySet())
        val stages = PensionLotteryGenerationType.entries.map { type -> mapOf("type" to type.name, "poolRef" to ref,
            "rankingBasis" to "LAST_DIGIT", "ranked" to ranked, "suffixComparison" to mapOf("priorSuffixes" to emptyList<String>()),
            "allScores" to scores.map { listOf(it, it, 0.0, 0.0) }) }
        val frozen = mapOf("inputHash" to "fixture", "operatingModel" to LotteryPatternModel().json(),
            "models" to mapOf("baseline" to mapOf("stages" to stages)), "pools" to mapOf(ref to pool))
        val input = LotteryResearchInput(LotteryProduct.PENSION_720, pension = draws())
        val registration = PensionShortlistComparison.freeze(frozen, input, 61, "baseline")
        val loaded = LottoDesignRecordJson.decode(LottoDesignRecordJson.encode(registration).toByteArray())
        val result = PensionShortlistComparison.evaluate(loaded, frozen, "012345")
        val groups = LottoDesignRecordJson.list(loaded.getValue("pairs")).map(LottoDesignRecordJson::objectValue)
        val results = LottoDesignRecordJson.list(result.getValue("pairs")).map(LottoDesignRecordJson::objectValue)
        for ((group, evaluated) in groups.zip(results)) {
            assertEquals(ref, group["poolRef"])
            assertEquals(ranked, group["frequency"])
            assertEquals(mapOf("3" to 1, "4" to 1, "5" to 1), evaluated["pool"])
            assertEquals(evaluated["pool"], evaluated["withoutFrequency"])
            val uniform = LottoDesignRecordJson.list(group.getValue("uniform")).map(LottoDesignRecordJson::integer)
            assertEquals(50, uniform.distinct().size)
            assertEquals((3..5).associate { it.toString() to if (it - 2 in uniform) 1 else 0 }, evaluated["uniform"])
        }
    }

    @Test fun regenerationClosesAtDeadlineWithoutWaitingForResultSync() {
        val owner = Class.forName("com.habittracker.ui.lotto.PensionLotteryGeneratorViewModelKt")
        val check = owner.declaredMethods.single { it.name == "canRegeneratePensionRound" }.apply { isAccessible = true }
        val deadline = lotteryEvaluationDeadline(LotteryProduct.PENSION_720, 340)
        assertEquals(true, check.invoke(null, 340, 339, deadline.minusNanos(1)))
        assertEquals(false, check.invoke(null, 340, 339, deadline))
        assertEquals(false, check.invoke(null, 340, 339, deadline.plusDays(1)))
        assertEquals(false, check.invoke(null, 340, 340, deadline.minusHours(1)))
        assertEquals(false, check.invoke(null, null, 339, deadline.minusHours(1)))
    }

    @Test fun operatingAndUninstrumentedGeneratorMatchBaseline() = runBlocking {
        val fixture = PensionRecordFixture()
        val history = draws(); val excluded = setOf("123456")
        val operating = generatePensionOperatingBatch(fixture.store, history, excluded, Random(42L))
        val baseline = generatePensionExperimentBatch(history, 3, 42L, excluded, PensionGenerationTrace())
        assertEquals(operating.map { it.groupNo to it.winningNumber }, baseline.map { it.groupNo to it.winningNumber })
        val owner = Class.forName("com.habittracker.ui.lotto.PensionLotteryGeneratorViewModelKt")
        val analysisMethod = owner.declaredMethods.single { it.name == "buildGeneratorAnalysis" }.apply { isAccessible = true }
        val analysis = analysisMethod.invoke(null, history, 3, null, true, false, 1.0)
        val generate = owner.declaredMethods.single { it.name == "generateCandidateSet" }.apply { isAccessible = true }
        @Suppress("UNCHECKED_CAST")
        val original = generate.invoke(null, analysis, excluded, Random(42L), null) as List<com.habittracker.ui.lotto.PensionLotteryGeneratedNumber>
        assertEquals(original.map { it.groupNo to it.winningNumber }, baseline.map { it.groupNo to it.winningNumber })
        assertEquals(4, baseline.size)
        assertEquals(PensionExperimentComparison.configuration(3), LottoDesignRecordJson.decode(requireNotNull(baseline.first().generationSnapshot).configJson.toByteArray(), false))
    }

    @Test fun onlyLastDigitCountChangesAndControlIsReproducible() {
        val baseline = PensionExperimentComparison.configuration(3); val candidate = PensionExperimentComparison.configuration(4)
        assertEquals(baseline - "appearedLastDigitCandidateCount", candidate - "appearedLastDigitCandidateCount")
        assertEquals(3, baseline["appearedLastDigitCandidateCount"]); assertEquals(4, candidate["appearedLastDigitCandidateCount"])
        val numbers = PensionExperimentComparison.uniform(43L)
        assertEquals(numbers, PensionExperimentComparison.uniform(43L)); assertEquals(4, numbers.size)
        assertEquals(4, numbers.map { it["number"] }.distinct().size)
        assertTrue(numbers.all { it["number"].toString().matches(Regex("[0-9]{6}")) && (it["groupNo"] as Int) in 1..5 })
    }

    @Test fun reusedLastDigitsRemainAllowedWhenEveryCandidateDigitIsAlreadyUsed() {
        val history = draws()
        val numbers = generatePensionExperimentBatch(history, 3, 42L, emptySet(), PensionGenerationTrace())
        val first = numbers.single { it.type == PensionLotteryGenerationType.APPEARED }
        val owner = Class.forName("com.habittracker.ui.lotto.PensionLotteryGeneratorViewModelKt")
        val analysis = owner.declaredMethods.single { it.name == "buildGeneratorAnalysis" }
            .apply { isAccessible = true }.invoke(null, history, 3, null, true, false, 1.0)
        @Suppress("UNCHECKED_CAST")
        val allowedDigits = requireNotNull(analysis).javaClass.getDeclaredField("topAppearedLastDigits")
            .apply { isAccessible = true }.get(analysis) as List<Int>
        val otherTypes = PensionLotteryGenerationType.entries.filterNot { it == first.type }
        val otherNumbers = allowedDigits.mapIndexed { index, digit ->
            first.copy(type = otherTypes[index], winningNumber = first.winningNumber.dropLast(1) + digit)
        }
        val trace = PensionGenerationTrace()
        val candidate = owner.declaredMethods.single { it.name == "generateCandidate" }
            .apply { isAccessible = true }
            .invoke(null, analysis, first.type, null, null, emptySet<String>(), otherNumbers, 2_000, first.generationSeed, trace, null, false, null, null, false) as PensionLotteryGeneratedNumber?
        assertNotNull(candidate)
        assertEquals(first.winningNumber, candidate?.winningNumber)
        assertEquals(first.groupNo, candidate?.groupNo)
        assertTrue(trace.attempts in 1L..2_000L)
    }

    @Test fun diversityPreservesRequiredConditionsAndRestoresLegacySnapshots() {
        val history = draws()
        val owner = Class.forName("com.habittracker.ui.lotto.PensionLotteryGeneratorViewModelKt")
        val analyze = owner.declaredMethods.single { it.name == "buildGeneratorAnalysis" }.apply { isAccessible = true }
        val generate = owner.declaredMethods.single { it.name == "generateCandidateSet" }.apply { isAccessible = true }
        val validate = owner.declaredMethods.single { it.name == "matchesCurrentGenerationConditions" }.apply { isAccessible = true }
        val restore = owner.declaredMethods.single { it.name == "restoreGenerationAnalysis" }.apply { isAccessible = true }
        val batches = listOf(false, true).map { preferDistinct ->
            val analysis = analyze.invoke(null, history, 3, null, preferDistinct, false, 1.0)
            @Suppress("UNCHECKED_CAST")
            val numbers = generate.invoke(null, analysis, emptySet<String>(), Random(42L), null) as List<PensionLotteryGeneratedNumber>
            assertEquals(4, numbers.size)
            assertEquals(4, numbers.map { it.winningNumber }.distinct().size)
            assertEquals(true, validate.invoke(null, numbers, analysis))
            val restored = restore.invoke(null, numbers, history)
            assertNotNull(restored)
            assertEquals(true, validate.invoke(null, numbers, restored))
            numbers
        }
        assertTrue(batches[1].map { it.winningNumber.last() }.distinct().size >= batches[0].map { it.winningNumber.last() }.distinct().size)
        assertNotEquals(batches[0].first().generationSnapshot?.configJson, batches[1].first().generationSnapshot?.configJson)
    }

    @Test fun softLastDigitBatchRestoresItsOriginalGroupConditions() {
        val history = draws()
        val numbers = generatePensionExperimentBatch(history, 3, 42L, emptySet(), PensionGenerationTrace(),
            softLastDigit = true)
        assertEquals(4, numbers.size)
        val snapshot = requireNotNull(numbers.first().generationSnapshot)
        assertFalse(snapshot.isIndividual)
        assertTrue(org.json.JSONObject(snapshot.configJson).getBoolean("pairDifferentGroup"))
        val owner = Class.forName("com.habittracker.ui.lotto.PensionLotteryGeneratorViewModelKt")
        val restore = owner.declaredMethods.single { it.name == "restoreGenerationAnalysis" }.apply { isAccessible = true }
        val restored = restore.invoke(null, numbers, history)
        assertNotNull(restored)
        val validate = owner.declaredMethods.single { it.name == "matchesCurrentGenerationConditions" }.apply { isAccessible = true }
        assertEquals(true, validate.invoke(null, numbers, restored))
    }

    @Test fun frozenInputPreventsFutureLeakAndModelExclusionsAreIndependent() = runBlocking {
        val frozen = PensionExperimentComparison.input(draws(), setOf("123456", "987654"))
        val altered = draws(62).map { if (it.roundNo >= 61) it.copy(winningNumber = "999999") else it }
        assertEquals(frozen, PensionExperimentComparison.input(altered.filter { it.roundNo < 61 }, setOf("123456", "987654")))
        val models = mutableListOf<Map<String, Any?>>()
        val result = PensionExperimentComparison.compare(target, frozen, listOf(42L), listOf(43L)) { models += it }
        val candidate = generatePensionExperimentBatch(draws(), 4, 42L, setOf("123456", "987654"), PensionGenerationTrace())
        val recorded = LottoDesignRecordJson.objectValue(models.single { it["model"] == "CANDIDATE" }.getValue("batch"))
        assertEquals(candidate.map { it.winningNumber }, LottoDesignRecordJson.list(recorded.getValue("numbers")).map { LottoDesignRecordJson.objectValue(it)["number"] })
        assertEquals(3, models.size); assertEquals(61, result["targetRound"])
        assertEquals(frozen, PensionExperimentComparison.input(draws(), setOf("123456", "987654")))
    }

    @Test fun individualGenerationAllowsRepeatedTypesAndPreservesConditionsAndDrafts() {
        val history = draws()
        val owner = Class.forName("com.habittracker.ui.lotto.PensionLotteryGeneratorViewModelKt")
        val base = owner.declaredMethods.single { it.name == "buildGeneratorAnalysis" }
            .apply { isAccessible = true }.invoke(null, history, 3, null, true, false, 1.0)
        val analysis = owner.declaredMethods.single { it.name == "forIndividualGeneration" }
            .apply { isAccessible = true }.invoke(null, base)
        val generate = owner.declaredMethods.single { it.name == "generateCandidate" }.apply { isAccessible = true }
        val validate = owner.declaredMethods.single { it.name == "matchesNumberConditions" }.apply { isAccessible = true }
        val restore = owner.declaredMethods.single { it.name == "restoreGenerationAnalysis" }.apply { isAccessible = true }
        val generated = mutableListOf<PensionLotteryGeneratedNumber>()
        val types = listOf(PensionLotteryGenerationType.APPEARED, PensionLotteryGenerationType.COLD_MIX,
            PensionLotteryGenerationType.APPEARED, PensionLotteryGenerationType.APPEARED,
            PensionLotteryGenerationType.COLD_MIX, PensionLotteryGenerationType.APPEARED)
        types.forEachIndexed { index, type ->
            val opposite = generated.lastOrNull { it.type.pattern != type.pattern }
            val number = requireNotNull(generate.invoke(null, analysis, type, opposite?.winningNumber, opposite?.groupNo,
                generated.map { it.winningNumber }.toSet(), generated.toList(), 20_000, 42L + index, null, null, false, null, null, false) as PensionLotteryGeneratedNumber?)
            assertEquals(true, validate.invoke(null, number, analysis))
            assertEquals(type, number.type)
            if (opposite != null) {
                assertNotEquals(opposite.winningNumber.last(), number.winningNumber.last())
                assertTrue(opposite.winningNumber.zip(number.winningNumber).count { it.first != it.second } >= 3)
            }
            assertNotNull(restore.invoke(null, listOf(number), history))
            assertEquals(1, number.groupNo)
            assertTrue(requireNotNull(number.generationSnapshot).usesAllGroups)
            val config = org.json.JSONObject(requireNotNull(number.generationSnapshot).configJson)
            assertFalse(config.getBoolean("pairDifferentGroup"))
            assertFalse(config.has("groupWeights"))
            assertEquals(5, config.getJSONArray("purchaseGroups").length())
            generated += number
        }
        assertEquals(6, generated.map { it.winningNumber }.distinct().size)
        assertEquals(4, generated.count { it.type == PensionLotteryGenerationType.APPEARED })
        val oldConfig = owner.declaredMethods.single { it.name == "pensionLegacyIndividualConfiguration" }
            .apply { isAccessible = true }.invoke(null, com.habittracker.ui.lotto.pensionExperimentConfiguration(3)) as String
        val oldNumber = generated.first().let { it.copy(groupNo = 5,
            generationSnapshot = requireNotNull(it.generationSnapshot).copy(configJson = oldConfig)) }
        assertNotNull(restore.invoke(null, listOf(oldNumber), history))
        val bytes = java.io.ByteArrayOutputStream().also { output ->
            java.io.ObjectOutputStream(output).use { it.writeObject(ArrayList(generated)) }
        }.toByteArray()
        val restored = java.io.ObjectInputStream(java.io.ByteArrayInputStream(bytes)).use { it.readObject() }
        assertEquals(generated, restored)
    }

    @Test fun individualPerformanceUsesOneMatchedControlAndCountsRoundsOnce() {
        val owner = Class.forName("com.habittracker.ui.lotto.PensionLotteryGeneratorViewModelKt")
        val config = owner.declaredMethods.single { it.name == "pensionIndividualConfiguration" }
            .apply { isAccessible = true }.invoke(null, com.habittracker.ui.lotto.pensionExperimentConfiguration(3)) as String
        val hash = java.security.MessageDigest.getInstance("SHA-256").digest(config.toByteArray(Charsets.UTF_8))
            .joinToString("") { "%02x".format(it) }
        val deadline = lotteryEvaluationDeadline(LotteryProduct.PENSION_720, 61)
        fun row(batch: String, number: String, control: Boolean, suffix: Int, positions: Int) = PensionLotteryGeneratedNumberEntity(
            generationId = "single:$batch", generationType = if (control) "CONTROL_1" else "APPEARED",
            groupNo = 1, winningNumber = number, digitScores = "0,0,0,0,0,0", totalScore = 0,
            scoreBand = "0~50", duplicateLabel = "none", coldPositions = "", coldPriorityScores = "",
            generatedAt = deadline.minusDays(1), savedAt = deadline.minusDays(1), targetRoundNo = 61,
            analysisThroughRound = 60, generationVersion = "pension-collection-v1", generationConfigJson = config,
            generationConfigHash = hash, inputDataHash = "fixture", generationSeed = 42L, isControl = control,
            isEvaluationTarget = true, evaluatedAt = deadline.plusHours(1), matchedSuffixLength = suffix,
            positionMatchCount = positions, isBonusMatch = false,
        )
        val history = listOf(PensionLotteryDrawEntity(61, 1, "123456", bonusNumber = "222222"))
        val rows = listOf(row("a", "000056", false, 2, 2), row("a", "987651", true, 0, 1),
            row("b", "777777", false, 0, 0), row("b", "999956", true, 2, 2))
        val result = buildPensionLotteryPerformance(history, rows)
        assertEquals(1, result.pairedRoundCount)
        assertEquals(2, result.recommendationCount)
        assertTrue(result.issues.isEmpty())
        val setting = result.settings.single()
        assertEquals(1, setting.recommendationsPerBatch)
        assertEquals(2, setting.batchCount)
        assertEquals(0.5, setting.recommendation.suffix2Rate, 0.0)
        assertEquals(0.5, setting.control.suffix2Rate, 0.0)
        val incomplete = buildPensionLotteryPerformance(history, rows.dropLast(1))
        assertEquals(1, incomplete.settings.single().batchCount)
        assertEquals(1, incomplete.issues["추천 1개·대조군 1개 구성 불완전"])
    }

    @Test fun invalidHistoryAndNumbersAreRejectedBeforeGeneration() {
        expect { PensionExperimentComparison.input(draws().filter { it.roundNo != 30 }, emptySet()) }
        expect { PensionExperimentComparison.input(draws() + draws().last(), emptySet()) }
        expect { PensionExperimentComparison.input(draws(), setOf("１２３４５６")) }
    }

    @Test fun recordFailureAndCancellationPreserveContextAndNeverReturnPartialSuccess() = runBlocking {
        val input = PensionExperimentComparison.input(draws(), emptySet())
        val writeError = IOException("fixture recording failure")
        try { PensionExperimentComparison.compare(target, input, listOf(42L), listOf(43L)) { throw writeError }; fail("부분 성공 금지") }
        catch (error: PensionComparisonFailure) { assertSame(writeError, error.cause); assertEquals(61, error.round); assertEquals("BASELINE", error.model); assertEquals(42L, error.seed); assertEquals("model_record", error.stage); assertTrue(error.diagnostics.isNotEmpty()) }
        val cancelled = CancellationException("fixture cancellation")
        try { PensionExperimentComparison.compare(target, input, listOf(42L), listOf(43L)) { throw cancelled }; fail("취소를 성공으로 반환하면 안 됩니다.") }
        catch (error: CancellationException) { assertSame(cancelled, error); assertTrue(error.suppressed.any { it is PensionComparisonFailure && it.stage == "model_record" && it.round == 61 }) }
    }

    @Test fun generationFailureIsNotReducedBatchAndIncludesAttempts() = runBlocking {
        val impossible = (20 downTo 1).map { PensionLotteryDrawEntity(it, 1, "111111") }
        try { PensionExperimentComparison.compare(PensionLotteryDrawEntity(21, 2, "222222"), PensionExperimentComparison.input(impossible, emptySet()), listOf(42L), listOf(43L)) { fail("실패한 배치를 완료 기록하면 안 됩니다.") }; fail("부분 추천 금지") }
        catch (error: PensionComparisonFailure) { assertEquals("generate", error.stage); assertEquals("BASELINE", error.model); assertEquals(21, error.round); assertTrue(error.diagnostics.containsKey("attempts")); assertNotNull(error.cause) }
    }

    @Test fun threeOrFewerLastDigitsAreRetainedEvenWhenSettingsCoincide() = runBlocking {
        val fixture = PensionRecordFixture()
        val history = draws().map { it.copy(winningNumber = it.winningNumber.dropLast(1) + (it.roundNo % 3).toString()) }
        val id = fixture.register("DESIGN", listOf(61), history)
        assertEquals(listOf(61), fixture.store.list().single().capturedRounds)
        val inputFile = File(fixture.root, "pension-experiments/$id/inputs/61.json")
        assertEquals(history.map { it.winningNumber }, PensionExperimentComparison.draws(LottoDesignRecordJson.objectValue(LottoDesignRecordJson.decode(inputFile.readBytes()).getValue("input"))).map { it.winningNumber })
        val owner = Class.forName("com.habittracker.ui.lotto.PensionLotteryGeneratorViewModelKt")
        val method = owner.declaredMethods.single { it.name == "buildGeneratorAnalysis" }.apply { isAccessible = true }
        val a = method.invoke(null, history, 3, null, true); val b = method.invoke(null, history, 4, null, true)
        val field = requireNotNull(a).javaClass.getDeclaredField("topAppearedLastDigits").apply { isAccessible = true }
        assertEquals(field.get(a), field.get(b))
    }

    @Test fun unknownPolicyAndDesignResultsBlockApproval() = runBlocking {
        val fixture = PensionRecordFixture()
        val id = fixture.register("DESIGN", listOf(61), draws())
        assertEquals(LottoExperimentDecision.POLICY_UNCONFIRMED, fixture.store.list().single().judgment.decision)
        try { fixture.store.approve(id, PensionExperimentInput(draws(61), emptyList()), "fixture"); fail("미확정 정책 적용 금지") } catch (_: IllegalArgumentException) { }
        val design = PensionRecordFixture()
        design.register("DESIGN", listOf(61), draws(), policy = design.policy(1))
        assertEquals(LottoExperimentDecision.DESIGN_ONLY, design.store.list().single().judgment.decision)
        assertEquals(3, fixture.store.setting().count)
        val zero = LottoExperimentPolicy.interval(List(20) { 0.0 }, 0.025)
        assertTrue(zero.lower < 0 && zero.upper > 0)
    }

    @Test fun approvalAffectsOperatingGeneratorAndRollbackPreservesLottoAndFiles() = runBlocking {
        val fixture = PensionRecordFixture()
        val lotto = LottoExperimentStore(fixture.context)
        assertEquals(32.0, lotto.approvedSetting().priorDraws, 0.0)
        assertEquals(3, fixture.store.setting().count)
        fixture.invoke(lotto, "appendSetting", 64.0, "APPLY", "isolated fixture", mapOf("fixtureOnly" to true))
        val lottoFile = File(fixture.root, "lotto-experiments/operating-settings/00000001.json"); val lottoBytes = lottoFile.readBytes()
        fixture.invoke(fixture.store, "appendSetting", 4, "APPLY", "isolated fixture", mapOf("fixtureOnly" to true))
        val first = File(fixture.root, "pension-experiments/operating-settings/00000001.json"); val bytes = first.readBytes()
        val applied = generatePensionOperatingBatch(fixture.store, draws(), emptySet(), Random(42L))
        val config = LottoDesignRecordJson.decode(requireNotNull(applied.first().generationSnapshot).configJson.toByteArray(), false)
        assertEquals(4, config["appearedLastDigitCandidateCount"]); assertEquals(fixture.store.setting().approvalHash, config["operatingApprovalHash"])
        fixture.store.rollback("fixture rollback")
        val restored = generatePensionOperatingBatch(fixture.store, draws(), emptySet(), Random(42L))
        assertEquals(3, LottoDesignRecordJson.decode(requireNotNull(restored.first().generationSnapshot).configJson.toByteArray(), false)["appearedLastDigitCandidateCount"])
        assertArrayEquals(bytes, first.readBytes()); assertArrayEquals(lottoBytes, lottoFile.readBytes()); assertEquals(64.0, lotto.approvedSetting().priorDraws, 0.0)
        first.writeText("damaged fixture")
        try { fixture.store.setting(); fail("손상된 승인 이력 기본값 대체 금지") } catch (_: IllegalArgumentException) { }
    }

    @Test fun fileExperimentsDoNotMutateExistingPurchasesOrGenerationHistory() = runBlocking {
        val fixture = PensionRecordFixture()
        val database = androidx.room.Room.inMemoryDatabaseBuilder(fixture.context, com.habittracker.data.local.HabitTrackerDatabase::class.java).build()
        val protector = com.habittracker.data.local.HabitTrackerDatabaseProtector(fixture.context)
        try {
            val dao = database.habitDao()
            val repository = com.habittracker.data.repository.HabitRepository(fixture.context, database, protector, dao)
            val row = com.habittracker.data.local.entity.PensionLotteryGeneratedNumberEntity(generationId = "existing fixture", generationType = "APPEARED", groupNo = 1,
                winningNumber = "123456", digitScores = "", totalScore = 0, scoreBand = "fixture", duplicateLabel = "fixture", coldPositions = "", coldPriorityScores = "",
                generatedAt = java.time.LocalDateTime.of(2021, 1, 1, 0, 0), isHidden = true)
            dao.insertPensionLotteryGeneratedNumbers(listOf(row))
            dao.insertLottoPurchase(com.habittracker.data.local.entity.LottoPurchaseEntity(purchaseDate = java.time.LocalDate.of(2021, 1, 1), lottoType = "연금", roundNo = 61, pensionNumber = "123456", amount = 5000))
            val oldRows = dao.observePensionLotteryGeneratedNumbers().first(); val oldPurchases = dao.getPensionLotteryPurchasesByRound(61)
            val oldLotto = repository.lottoExperiments.approvedSetting()
            fixture.register("DESIGN", listOf(61), draws(), oldRows)
            fixture.invoke(repository.pensionExperiments, "appendSetting", 4, "APPLY", "isolated fixture", mapOf("fixtureOnly" to true))
            repository.pensionExperiments.rollback("isolated fixture")
            assertEquals(oldRows, dao.observePensionLotteryGeneratedNumbers().first())
            assertEquals(oldPurchases, dao.getPensionLotteryPurchasesByRound(61))
            assertEquals(oldLotto, repository.lottoExperiments.approvedSetting())
        } finally { protector.shutdown(); database.close() }
    }

    private fun expect(block: () -> Unit) { try { block(); fail("오류 입력 거절 필요") } catch (_: IllegalArgumentException) { } }
}

internal class PensionRecordFixture {
    private val base = InstrumentationRegistry.getInstrumentation().targetContext
    val root = File(base.cacheDir, "pension-experiment-fixture-${UUID.randomUUID()}").canonicalFile.apply { check(mkdir()) }
    val context = object : ContextWrapper(base) {
        override fun getApplicationContext(): Context = this
        override fun getFilesDir(): File = root
        override fun getDatabasePath(name: String): File = File(root, name)
    }
    var clock: Instant = Instant.parse("2021-06-30T00:00:00Z")
    val store = PensionExperimentStore(context) { clock }
    fun policy(count: Int) = mapOf("confirmedByUser" to true, "confirmedAt" to clock.minusSeconds(60).toString(),
        "primaryMetric" to "normal-suffix-two-plus-proportion", "confidenceLevel" to 0.95, "minimumEffect" to 0.002,
        "finalRoundCount" to count, "familyComparisonCount" to 2, "intervalMethod" to LottoExperimentPolicy.METHOD,
        "assumptions" to "synthetic fixture only", "sampleSizeRationale" to "not a real sample-size decision",
        "rejectWhenUpperNonPositive" to true, "singleFinalLook" to true, "noEarlyAdoption" to true)
    suspend fun register(purpose: String, targets: List<Int>, history: List<PensionLotteryDrawEntity>,
                         recommendations: List<com.habittracker.data.local.entity.PensionLotteryGeneratedNumberEntity> = emptyList(), policy: Map<String, Any?>? = null): String {
        val files = PensionExperimentStore.SOURCE_FILES.map { mapOf("path" to it, "content" to "synthetic fixture source", "sha256" to LottoDesignRecordJson.hash("synthetic fixture source".toByteArray())) }
        val source = mapOf("files" to files, "buildSourceHash" to LottoDesignRecordJson.hash(files.map { it - "content" }),
            "apkHash" to LottoDesignRecordJson.hash(File(base.applicationInfo.sourceDir).readBytes()),
            "splitApkHashes" to base.applicationInfo.splitSourceDirs.orEmpty().associate { File(it).name to LottoDesignRecordJson.hash(File(it).readBytes()) },
            "buildReference" to "synthetic isolated fixture", "hasUncommittedChanges" to true, "gitHead" to null,
            "dependencyVersions" to mapOf("kotlin" to KotlinVersion.CURRENT.toString(), "kotlinStdlib" to KotlinVersion.CURRENT.toString(), "coroutines" to "fixture"))
        val spec = mapOf("purpose" to purpose, "targetRounds" to targets, "historyStartRound" to history.minOf { it.roundNo },
            "selectionRounds" to emptyList<Int>(), "commonSeeds" to listOf("42"), "controlSeeds" to listOf("43"),
            "hypothesis" to "fixture only", "comparisonFamilyId" to "fixture-only", "historyCompletenessConfirmation" to "isolated synthetic history", "policy" to policy)
        return store.register(LottoDesignRecordJson.encode(mapOf("formatVersion" to 1, "sourceEvidence" to source, "experiment" to spec)).toByteArray(), PensionExperimentInput(history.filter { it.roundNo < targets.first() }, recommendations))
    }
    fun invoke(receiver: Any, name: String, vararg args: Any?): Any? {
        val method = receiver.javaClass.declaredMethods.single { it.name.substringBefore('$') == name && it.parameterCount == args.size }.apply { isAccessible = true }
        return try { method.invoke(receiver, *args) } catch (error: InvocationTargetException) { throw error.targetException }
    }
    fun seal(value: Map<String, Any?>): Map<String, Any?> {
        val versioned = value + ("formatVersion" to LottoDesignRecordJson.VERSION)
        return versioned + ("recordHash" to LottoDesignRecordJson.hash(versioned))
    }
    fun write(file: File, value: Map<String, Any?>) = LottoDesignRunStore.writeImmutable(file, LottoDesignRecordJson.encode(value).toByteArray())
    fun journal(directory: File, registrationHash: String): Any {
        val type = store.javaClass.declaredClasses.single { it.simpleName == "Journal" }
        return type.declaredConstructors.single().apply { isAccessible = true }.newInstance(store, directory, registrationHash)
    }
}
