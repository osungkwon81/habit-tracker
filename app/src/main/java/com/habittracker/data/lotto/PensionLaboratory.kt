package com.habittracker.data.lotto

import android.content.Context
import android.system.Os
import android.util.Log
import androidx.room.withTransaction
import com.habittracker.data.local.HabitTrackerDatabase
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import java.io.File
import java.time.LocalDateTime

internal data class PensionLabSet(
    val number: String,
    val rank: PensionLotteryPrizeRank?,
    val positions: Int?,
)

internal data class PensionLabRound(
    val round: Int,
    val fixedAt: LocalDateTime,
    val draw: PensionLotteryDrawEntity?,
    val version: PensionLabVersion,
    val sets: Map<PensionLabMethod, List<PensionLabSet>>,
    val purchases: List<PensionLabSet>,
)

internal class PensionLabTotals(batches: List<List<PensionLabSet>>) {
    private val sets = batches.flatten()
    val roundCount = batches.count { it.isNotEmpty() }
    val setCount = sets.size
    val winningRounds = batches.count { batch -> batch.any { it.rank != null } }
    val byRank = sets.mapNotNull { it.rank }.groupingBy { it }.eachCount()
    val exactFive = sets.count { it.positions == 5 }
    val exactFour = sets.count { it.positions == 4 }
}

internal class PensionLabReport(
    val rounds: List<PensionLabRound> = emptyList(),
    val issue: String? = null,
) {
    val comparisons = rounds.groupBy { it.version }.map { (version, rows) -> PensionLabComparison(version, rows) }
}

internal class PensionLabComparison(val version: PensionLabVersion, val rounds: List<PensionLabRound>) {
    private val evaluated = rounds.filter { it.draw != null }
    val count = evaluated.size
    val bonusPending = evaluated.count { it.draw?.bonusNumber == null }
    val purchases = PensionLabTotals(evaluated.map { it.purchases })
    val totals = version.methods.associateWith { method ->
        PensionLabTotals(evaluated.map { it.sets.getValue(method) })
    }
}

/** 세 방식의 추첨 전 번호만 한 파일로 확정한다. 결과는 해당 회차 당첨 이력과 결합해 표시한다. */
internal class PensionLaboratory(
    context: Context,
    private val database: HabitTrackerDatabase,
    private val requestBackup: () -> Unit,
    private val now: () -> LocalDateTime = ::lotteryEvaluationNow,
) {
    private val dao = database.habitDao()
    private val folder = File(context.filesDir.canonicalFile, "lottery-candidates/pension-laboratory")
    private val cache = context.cacheDir
    private val gate = Mutex()

    private fun deadline(round: Int) = lotteryEvaluationDeadline(LotteryProduct.PENSION_720, round)

    suspend fun prepare(): String? = withContext(Dispatchers.IO) {
        gate.withLock {
            var round: Int? = null
            try {
                val draws = dao.getAllPensionLotteryDraws()
                val latest = draws.firstOrNull()?.roundNo ?: return@withLock "당첨 이력을 기다리고 있습니다."
                val target = latest + 1
                round = target
                val time = now()
                if (time.isBefore(deadline(latest))) return@withLock "최근 저장 회차의 추첨 시각을 확인해 주세요."
                if (!time.isBefore(deadline(target))) return@withLock "${target}회 결과가 들어오면 다음 회차를 준비합니다."
                val file = File(folder, "$target.json")
                if (file.exists()) return@withLock null
                if (latest < 17 || draws.size != latest) return@withLock "1~${latest}회 당첨 이력이 모두 필요합니다."

                val inputHash = pensionGenerationInputHash(draws)
                val generator = PensionLaboratoryNumbers(draws)
                val batches = withContext(Dispatchers.Default) { generator.generate() }
                val version = PensionLabVersion.CURRENT
                val numbers = version.methods.associate { method ->
                    method.id to checked(batches.getValue(method))
                }
                val fixedAt = now()
                check(!fixedAt.isBefore(time) && fixedAt.isBefore(deadline(target)))
                val body = mapOf(
                    "version" to version.number, "round" to target, "through" to latest,
                    "inputHash" to inputHash, "settings" to generator.settings(),
                    "fixedAt" to fixedAt.toString(), "numbers" to numbers,
                )
                val bytes = LottoDesignRecordJson.encode(body + ("recordHash" to LottoDesignRecordJson.hash(body)))
                    .toByteArray(Charsets.UTF_8)
                require(folder.isDirectory || folder.mkdirs())
                require(folder.canonicalFile == folder.absoluteFile)
                val staged = File.createTempFile("pension-lab-", ".pending", cache)
                try {
                    staged.outputStream().use { stream ->
                        stream.write(bytes)
                        stream.fd.sync()
                    }
                    // 12세트가 완성된 뒤에만 공개한다. 결과 저장과 같은 DB 쓰기 경계에서 마지막으로 확인한다.
                    database.withTransaction {
                        val current = dao.getAllPensionLotteryDraws()
                        check(current.firstOrNull()?.roundNo == latest && pensionGenerationInputHash(current) == inputHash)
                        check(dao.getPensionLotteryDraw(target) == null && !file.exists())
                        val commitTime = now()
                        check(!commitTime.isBefore(fixedAt) && commitTime.isBefore(deadline(target)))
                        Os.rename(staged.path, file.path)
                    }
                    LottoDesignRunStore.syncDirectory(folder)
                    requestBackup()
                } finally {
                    if (staged.exists() && !staged.delete()) Log.w(TAG, "round=$target phase=staging-cleanup")
                }
                null
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                Log.e(TAG, "round=$round phase=prepare", error)
                "실험 번호 준비 실패 · 당첨 이력과 저장 공간을 확인해 주세요."
            }
        }
    }

    fun observe() = dao.observeAllPensionLotteryDraws().distinctUntilChanged().map { draws ->
        val status = prepare()
        val byRound = draws.associateBy { it.roundNo }
        val files = if (!folder.exists()) emptyList() else requireNotNull(folder.listFiles())
            .filter { it.name.matches(RECORD) }.sortedByDescending { it.nameWithoutExtension.toInt() }
        val ids = files.map { it.nameWithoutExtension.toInt() }
        val issues = mutableListOf<String>()
        if (status != null) issues += status
        val time = now()
        val rows = files.mapNotNull { file ->
            val round = file.nameWithoutExtension.toInt()
            try {
                val draw = byRound[round]?.takeUnless { time.isBefore(deadline(round)) }
                read(file, round, draw)
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                Log.e(TAG, "round=$round phase=read", error)
                issues += "${round}회 기록 확인 실패 · 비교에서 제외했습니다."
                null
            }
        }
        val first = ids.minOrNull()
        if (first != null) {
            val recorded = ids.toHashSet()
            val missing = draws.count { it.roundNo > first && it.roundNo !in recorded && !time.isBefore(deadline(it.roundNo)) }
            if (missing > 0) issues += "사전 기록이 없는 ${missing}회는 집계에서 제외했습니다."
        }
        rows to issues.takeIf { it.isNotEmpty() }?.joinToString("\n")
    }.combine(dao.observeNumberedPensionPurchases().distinctUntilChanged()) { (rows, issue), purchases ->
        val byRound = purchases.filter { NUMBER.matches(it.number) }.groupBy({ it.roundNo }, { it.number })
        val compared = rows.map { row ->
            row.copy(purchases = byRound[row.round].orEmpty().map { result(it, row.draw) })
        }
        PensionLabReport(compared, issue)
    }.flowOn(Dispatchers.IO)

    private fun checked(numbers: List<String>): List<String> {
        require(numbers.size == 4 && numbers.distinct().size == 4 && numbers.all { NUMBER.matches(it) })
        return numbers
    }

    private fun read(file: File, round: Int, draw: PensionLotteryDrawEntity?): PensionLabRound {
        require(file.isFile && file.canonicalFile == file.absoluteFile)
        val data = LottoDesignRecordJson.decode(file.readBytes())
        require(data["recordHash"] == LottoDesignRecordJson.hash(data - "recordHash"))
        val version = PensionLabVersion.entries.single { it.number == data["version"] }
        require(data["round"] == round && data["through"] == round - 1)
        val fixedAt = LocalDateTime.parse(LottoDesignRecordJson.string(data["fixedAt"]))
        require(!fixedAt.isBefore(deadline(round - 1)) && fixedAt.isBefore(deadline(round)))
        val batches = LottoDesignRecordJson.objectValue(data["numbers"])
        val sets = version.methods.associateWith { method ->
            checked(LottoDesignRecordJson.list(batches[method.id]).map(LottoDesignRecordJson::string)).map { result(it, draw) }
        }
        return PensionLabRound(round, fixedAt, draw, version, sets, emptyList())
    }

    private fun result(number: String, draw: PensionLotteryDrawEntity?): PensionLabSet {
        // 1등에 동반되는 2등 네 장은 당첨 세트 수에 더하지 않는다.
        val rank = calculatePensionLotteryPrizeHits(number, draw?.winningNumber, draw?.bonusNumber).firstOrNull()?.rank
        val same = draw?.let { result -> number.indices.count { p -> number[p] == result.winningNumber[p] } }
        return PensionLabSet(number, rank, same)
    }

    private companion object {
        const val TAG = "PensionLaboratory"
        val RECORD = Regex("[1-9][0-9]*\\.json")
        val NUMBER = Regex("[0-9]{6}")
    }
}
