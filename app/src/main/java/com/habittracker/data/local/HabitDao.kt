package com.habittracker.data.local

import androidx.room.Dao
import androidx.room.Delete
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import androidx.room.Transaction
import androidx.room.Update
import com.habittracker.data.local.entity.ExchangeRateEntity
import com.habittracker.data.local.entity.ExchangeRecordEntity
import com.habittracker.data.local.entity.ExchangeExpenseEntity
import com.habittracker.data.local.entity.DailyDiaryEntity
import com.habittracker.data.local.entity.DailyRecordEntity
import com.habittracker.data.local.entity.DailyRecordItemEntity
import com.habittracker.data.local.entity.CardHistoryEntity
import com.habittracker.data.local.entity.LottoDrawEntity
import com.habittracker.data.local.entity.LotteryCandidateRoundSummaryEntity
import com.habittracker.data.local.entity.LottoGenerationConfigEntity
import com.habittracker.data.local.entity.LottoPurchaseEntity
import com.habittracker.data.local.entity.LottoTicketEntity
import com.habittracker.data.local.entity.LottoWinningEntity
import com.habittracker.data.local.entity.LottoWinningStatEntity
import com.habittracker.data.local.entity.LottoWinningStatRoundEntity
import com.habittracker.data.lotto.LOTTO_LABORATORY_HISTORY_KEY
import com.habittracker.data.lotto.LOTTO_SECOND_LABORATORY_HISTORY_KEY
import com.habittracker.data.lotto.LOTTO_THIRD_LABORATORY_HISTORY_KEY
import com.habittracker.data.lotto.LottoLaboratoryPool
import com.habittracker.data.local.entity.KisApiConfigEntity
import com.habittracker.data.local.entity.MemoNoteEntity
import com.habittracker.data.local.entity.NotificationAssistantItemEntity
import com.habittracker.data.local.entity.PlantEntity
import com.habittracker.data.local.entity.PensionLotteryDrawEntity
import com.habittracker.data.local.entity.PensionLotteryGeneratedNumberEntity
import com.habittracker.data.local.entity.ReminderEntity
import com.habittracker.data.local.entity.StockAutomationEventEntity
import com.habittracker.data.local.entity.StockAssetSnapshotEntity
import com.habittracker.data.local.entity.StockExitRuleEntity
import com.habittracker.data.local.entity.StockOrderEntity
import com.habittracker.data.local.entity.StockSafetyConfigEntity
import com.habittracker.data.local.entity.StockSellAllocationEntity
import com.habittracker.data.local.entity.StockTargetAllocationEntity
import com.habittracker.data.local.entity.TaskItemMasterEntity
import com.habittracker.data.local.entity.VocabularyWordEntity
import com.habittracker.data.local.model.DiarySearchRow
import com.habittracker.data.local.model.DiarySummaryRow
import com.habittracker.data.local.model.DailyTaskStatRow
import com.habittracker.data.local.model.LottoPeriodStatRow
import com.habittracker.data.local.model.MonthlyStatRow
import com.habittracker.data.local.model.RecordDetailRow
import com.habittracker.data.local.model.RecordSummaryRow
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import java.time.LocalDate
import java.time.LocalDateTime

data class LottoRecommendationGameRow(
    val roundNo: Int, val number1: Int, val number2: Int, val number3: Int,
    val number4: Int, val number5: Int, val number6: Int, val strategy: String,
) {
    fun numbers() = listOf(number1, number2, number3, number4, number5, number6)
}

data class PensionNumberDrawRow(
    val roundNo: Int, val number: String?, val winningNumber: String?, val bonusNumber: String?, val hiddenOnly: Boolean,
)

data class PensionPurchaseNumberRow(val roundNo: Int, val number: String)

/**
 * Room이 구현체를 자동 생성하는 데이터 접근 인터페이스다.
 * `Flow` 반환 조회는 테이블이 바뀌면 새 결과를 방출하고, `suspend` 함수는 코루틴에서 실행한다.
 */
@Dao
interface HabitDao {
    @Query("SELECT * FROM exchange_rate WHERE currency = :currency ORDER BY quoted_at ASC, quote_round ASC")
    fun observeExchangeRates(currency: String): Flow<List<ExchangeRateEntity>>

    @Query("SELECT * FROM exchange_rate WHERE currency = :currency ORDER BY quoted_at DESC, quote_round DESC LIMIT 1")
    fun observeLatestExchangeRate(currency: String): Flow<ExchangeRateEntity?>

    @Query("SELECT * FROM exchange_rate WHERE currency = :currency ORDER BY quoted_at ASC, quote_round ASC")
    suspend fun getExchangeRates(currency: String): List<ExchangeRateEntity>

    @Query("DELETE FROM exchange_rate")
    suspend fun deleteAllExchangeRates(): Int

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertExchangeRates(rates: List<ExchangeRateEntity>): List<Long>

    @Query("SELECT * FROM exchange_rate WHERE currency = :currency AND quoted_at = :quotedAt AND quote_round = :quoteRound")
    suspend fun getExchangeRate(currency: String, quotedAt: LocalDateTime, quoteRound: Int): ExchangeRateEntity?

    @Query("SELECT * FROM exchange_record WHERE currency = :currency ORDER BY id DESC")
    fun observeExchangeRecords(currency: String): Flow<List<ExchangeRecordEntity>>

    @Insert
    suspend fun insertExchangeRecord(record: ExchangeRecordEntity): Long

    @Update
    suspend fun updateExchangeRecord(record: ExchangeRecordEntity): Int

    @Query("DELETE FROM exchange_record WHERE id = :id")
    suspend fun deleteExchangeRecord(id: Long): Int

    @Query("SELECT * FROM exchange_record ORDER BY id DESC")
    fun observeAllExchangeRecords(): Flow<List<ExchangeRecordEntity>>

    @Query("SELECT * FROM exchange_expense ORDER BY id DESC")
    fun observeAllExchangeExpenses(): Flow<List<ExchangeExpenseEntity>>

    @Insert
    suspend fun insertExchangeExpense(expense: ExchangeExpenseEntity): Long

    @Update
    suspend fun updateExchangeExpense(expense: ExchangeExpenseEntity): Int

    @Query("DELETE FROM exchange_expense WHERE id = :id")
    suspend fun deleteExchangeExpense(id: Long): Int

    @Query(
        """
        SELECT * FROM pension_lottery_draw
        ORDER BY round_no DESC
        LIMIT :limit
        """,
    )
    fun observePensionLotteryDraws(limit: Int): Flow<List<PensionLotteryDrawEntity>>

    @Query("SELECT * FROM pension_lottery_draw ORDER BY round_no DESC")
    fun observeAllPensionLotteryDraws(): Flow<List<PensionLotteryDrawEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertPensionLotteryDraw(draw: PensionLotteryDrawEntity)

    @Query("SELECT * FROM pension_lottery_draw WHERE round_no = :roundNo LIMIT 1")
    suspend fun getPensionLotteryDraw(roundNo: Int): PensionLotteryDrawEntity?

    @Query("SELECT * FROM pension_lottery_draw ORDER BY round_no DESC")
    suspend fun getAllPensionLotteryDraws(): List<PensionLotteryDrawEntity>

    @Query(
        """
        SELECT * FROM pension_lottery_generated_number
        ORDER BY generated_at DESC, id ASC
        """,
    )
    fun observePensionLotteryGeneratedNumbers(): Flow<List<PensionLotteryGeneratedNumberEntity>>

    @Query("SELECT * FROM pension_lottery_generated_number WHERE generation_id = :generationId")
    suspend fun getPensionLotteryGeneration(generationId: String): List<PensionLotteryGeneratedNumberEntity>

    @Query("SELECT * FROM pension_lottery_generated_number WHERE id = :id")
    suspend fun getPensionLotteryGeneratedNumber(id: Long): PensionLotteryGeneratedNumberEntity?

    @Query("UPDATE pension_lottery_generated_number SET is_hidden = 1 WHERE id = :id AND is_control = 0 AND is_hidden = 0")
    suspend fun hidePensionLotteryRecommendation(id: Long): Int

    @Query("SELECT EXISTS(SELECT 1 FROM pension_lottery_generated_number WHERE winning_number = :winningNumber AND is_control = 0)")
    suspend fun hasPensionLotteryRecommendation(winningNumber: String): Boolean

    @Query("""SELECT winning_number FROM pension_lottery_generated_number
        WHERE target_round_no = :round AND is_hidden = 0 AND is_control = 0
          AND (:replacing IS NULL OR id != :replacing)
        ORDER BY generated_at DESC, id ASC LIMIT 3""")
    suspend fun getRecentPensionRecommendations(round: Int, replacing: Long?): List<String>

    @Query("SELECT * FROM pension_lottery_generated_number WHERE substr(generation_id, 1, length(:prefix)) = :prefix AND is_hidden = 0")
    suspend fun getVisiblePensionLotteryBackups(prefix: String): List<PensionLotteryGeneratedNumberEntity>

    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertPensionLotteryGeneratedNumbers(numbers: List<PensionLotteryGeneratedNumberEntity>)

    @Query("UPDATE pension_lottery_generated_number SET is_hidden = 1 WHERE generation_id = :generationId")
    suspend fun deletePensionLotteryGeneration(generationId: String)

    @Query(
        """
        SELECT * FROM pension_lottery_generated_number
        WHERE target_round_no = :roundNo
          AND is_evaluation_target = 1
          AND evaluated_at IS NULL
        ORDER BY id ASC
        """,
    )
    suspend fun getUnevaluatedPensionLotteryNumbers(roundNo: Int): List<PensionLotteryGeneratedNumberEntity>

    @Query(
        """
        UPDATE pension_lottery_generated_number
        SET evaluated_at = :evaluatedAt,
            matched_suffix_length = :matchedSuffixLength,
            position_match_count = :positionMatchCount,
            is_bonus_match = :isBonusMatch
        WHERE id = :id
        """,
    )
    suspend fun updatePensionLotteryEvaluation(
        id: Long,
        evaluatedAt: LocalDateTime,
        matchedSuffixLength: Int,
        positionMatchCount: Int,
        isBonusMatch: Boolean,
    )

    @Query(
        """
        SELECT id FROM pension_lottery_generated_number
        WHERE target_round_no = :roundNo
          AND winning_number = :winningNumber
          AND is_control = 0
        ORDER BY saved_at DESC, id DESC
        LIMIT 1
        """,
    )
    suspend fun findPensionLotteryGeneratedNumberId(roundNo: Int, winningNumber: String): Long?

    @Query(
        """
        SELECT * FROM card_history
        ORDER BY use_date DESC, id DESC
        """,
    )
    fun observeCardHistories(): Flow<List<CardHistoryEntity>>

    @Query("SELECT * FROM card_history WHERE use_date BETWEEN :start AND :end ORDER BY use_date DESC, id DESC LIMIT 1")
    fun observeLatestCardHistory(start: LocalDate, end: LocalDate): Flow<CardHistoryEntity?>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertCardHistory(history: CardHistoryEntity): Long

    @Query("SELECT id FROM card_history WHERE use_date = :useDate AND (:excludeId IS NULL OR id != :excludeId) LIMIT 1")
    suspend fun findCardHistoryIdByDate(useDate: LocalDate, excludeId: Long? = null): Long?

    @Query("SELECT * FROM card_history WHERE id = :historyId LIMIT 1")
    suspend fun getCardHistoryById(historyId: Long): CardHistoryEntity?

    @Update
    suspend fun updateCardHistory(history: CardHistoryEntity): Int

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertCardHistories(histories: List<CardHistoryEntity>): List<Long>

    @Query("DELETE FROM card_history WHERE id = :historyId")
    suspend fun deleteCardHistoryById(historyId: Long)

    @Query("SELECT COUNT(*) FROM card_history")
    suspend fun getCardHistoryCount(): Int

    @Query(
        """
        SELECT * FROM lotto_draw
        WHERE (:roundNo IS NULL OR round_no = :roundNo)
        ORDER BY round_no DESC
        LIMIT :limit
        """,
    )
    fun observeLottoDraws(roundNo: Int?, limit: Int): Flow<List<LottoDrawEntity>>

    @Query(
        """
        SELECT * FROM lotto_ticket
        WHERE is_hidden = 0
        ORDER BY created_at DESC, id DESC
        LIMIT :limit
        """,
    )
    fun observeSavedLottoTickets(limit: Int): Flow<List<LottoTicketEntity>>

    @Query(
        """
        SELECT * FROM lotto_ticket
        WHERE is_hidden = 0
        ORDER BY created_at DESC, id DESC
        """,
    )
    fun observeAllSavedLottoTickets(): Flow<List<LottoTicketEntity>>

    @Query(
        """
        SELECT * FROM lotto_ticket
        WHERE source_label = :sourceLabel
          AND is_hidden = 0
        ORDER BY round_no DESC, set_no DESC, recommendation_rank ASC, id ASC
        """,
    )
    fun observeLottoTicketsBySource(sourceLabel: String): Flow<List<LottoTicketEntity>>

    @Query(
        """
        SELECT * FROM lotto_ticket
        WHERE is_evaluation_target = 1
          AND analysis_score IS NOT NULL
        ORDER BY created_at DESC, id DESC
        """,
    )
    fun observeScoredPurchasedLottoTickets(): Flow<List<LottoTicketEntity>>

    @Query("SELECT * FROM lotto_ticket WHERE is_evaluation_target = 1 ORDER BY round_no DESC, id ASC")
    fun observeLottoEvaluationTickets(): Flow<List<LottoTicketEntity>>

    @Query("SELECT * FROM lotto_draw ORDER BY round_no DESC")
    fun observeAllLottoDraws(): Flow<List<LottoDrawEntity>>

    @Query(
        """
        SELECT * FROM lotto_ticket
        WHERE round_no = :roundNo
          AND is_hidden = 0
        ORDER BY created_at DESC, id DESC
        """,
    )
    fun observeSavedLottoTicketsByRound(roundNo: Int): Flow<List<LottoTicketEntity>>

    @Query(
        """
        SELECT * FROM lotto_purchase
        WHERE lotto_type = :lottoType
        ORDER BY purchase_date DESC, id DESC
        LIMIT :limit
        """,
    )
    fun observeLottoPurchases(lottoType: String, limit: Int): Flow<List<LottoPurchaseEntity>>

    @Query(
        """
        SELECT * FROM lotto_purchase
        WHERE lotto_type = '연금'
          AND round_no = :roundNo
          AND pension_number IS NOT NULL
        ORDER BY purchase_date DESC, id DESC
        """,
    )
    suspend fun getPensionLotteryPurchasesByRound(roundNo: Int): List<LottoPurchaseEntity>

    @Query("""SELECT DISTINCT pension_number FROM lotto_purchase
        WHERE lotto_type = '연금' AND round_no = :roundNo AND pension_number IS NOT NULL""")
    fun observePurchasedPensionNumbers(roundNo: Int): Flow<List<String>>

    @Query("""SELECT round_no AS roundNo, pension_number AS number FROM lotto_purchase
        WHERE lotto_type = '연금' AND round_no IS NOT NULL AND pension_number IS NOT NULL
        ORDER BY id""")
    fun observeNumberedPensionPurchases(): Flow<List<PensionPurchaseNumberRow>>

    @Query("""SELECT target_round_no AS round_no FROM pension_lottery_generated_number
        WHERE target_round_no < :before AND is_control = 0 AND is_hidden = 0 AND generation_id NOT LIKE 'backup:%'
        UNION SELECT round_no FROM lotto_purchase
        WHERE lotto_type = '연금' AND pension_number IS NOT NULL AND round_no < :before
        ORDER BY round_no DESC LIMIT :limit""")
    suspend fun getPensionResultRounds(before: Long, limit: Int): List<Int>

    @Query("""SELECT DISTINCT g.target_round_no AS roundNo, g.winning_number AS number,
            d.winning_number AS winningNumber, d.bonus_number AS bonusNumber, 0 AS hiddenOnly
        FROM pension_lottery_generated_number g LEFT JOIN pension_lottery_draw d ON d.round_no = g.target_round_no
        WHERE g.target_round_no IN (:rounds) AND g.is_control = 0 AND g.is_hidden = 0 AND g.generation_id NOT LIKE 'backup:%'""")
    suspend fun getVisiblePensionResultNumbers(rounds: List<Int>): List<PensionNumberDrawRow>

    @Query("""SELECT g.target_round_no AS roundNo, g.winning_number AS number,
            d.winning_number AS winningNumber, d.bonus_number AS bonusNumber, MIN(g.is_hidden) AS hiddenOnly
        FROM pension_lottery_generated_number g LEFT JOIN pension_lottery_draw d ON d.round_no = g.target_round_no
        WHERE g.is_evaluation_target = 1 AND g.is_control = 0 AND g.target_round_no IN (:rounds)
        GROUP BY g.target_round_no, g.winning_number, d.winning_number, d.bonus_number""")
    suspend fun getSavedPensionRecommendationRows(rounds: List<Int>): List<PensionNumberDrawRow>

    @Query("""SELECT p.round_no AS roundNo, p.pension_number AS number, d.winning_number AS winningNumber,
            d.bonus_number AS bonusNumber, 0 AS hiddenOnly
        FROM lotto_purchase p LEFT JOIN pension_lottery_draw d ON d.round_no = p.round_no
        WHERE p.lotto_type = '연금' AND p.pension_number IS NOT NULL AND p.round_no IN (:rounds)""")
    suspend fun getNumberedPensionPurchases(rounds: List<Int>): List<PensionNumberDrawRow>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertLottoPurchase(purchase: LottoPurchaseEntity): Long

    @Query("DELETE FROM lotto_purchase WHERE id = :purchaseId AND lotto_type = :lottoType")
    suspend fun deleteLottoPurchaseById(purchaseId: Long, lottoType: String)

    @Query(
        """
        SELECT * FROM lotto_winning
        WHERE lotto_type = :lottoType
        ORDER BY round_no DESC, id DESC
        LIMIT :limit
        """,
    )
    fun observeLottoWinnings(lottoType: String, limit: Int): Flow<List<LottoWinningEntity>>

    @Query("SELECT * FROM lotto_winning WHERE lotto_type = :lottoType AND round_no = :roundNo ORDER BY id ASC")
    suspend fun getLottoWinningsByRound(roundNo: Int, lottoType: String = "로또"): List<LottoWinningEntity>

    @Query(
        """
        SELECT * FROM lotto_winning_stat
        ORDER BY CASE WHEN generation_version = 'legacy' THEN 1 ELSE 0 END,
        generation_version DESC, CASE source_label
            WHEN '균형형' THEN 0
            WHEN '분산형' THEN 1
            ELSE 2
        END
        """,
    )
    fun observeLottoWinningStats(): Flow<List<LottoWinningStatEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertLottoWinningStats(stats: List<LottoWinningStatEntity>)

    @Query("DELETE FROM lotto_winning_stat")
    suspend fun deleteAllLottoWinningStats()

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertLottoWinningStatRounds(stats: List<LottoWinningStatRoundEntity>)

    @Query("DELETE FROM lotto_winning_stat_round")
    suspend fun deleteAllLottoWinningStatRounds()

    @Query("DELETE FROM lotto_winning_stat_round WHERE round_no = :roundNo")
    suspend fun deleteLottoWinningStatRoundsByRound(roundNo: Int)

    @Query("SELECT * FROM lotto_winning_stat_round")
    suspend fun getAllLottoWinningStatRounds(): List<LottoWinningStatRoundEntity>

    @Query("SELECT * FROM lotto_winning_stat_round ORDER BY round_no DESC")
    fun observeAllLottoWinningStatRounds(): Flow<List<LottoWinningStatRoundEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertLottoWinning(winning: LottoWinningEntity): Long

    @Query("DELETE FROM lotto_winning WHERE id = :winningId AND lotto_type = :lottoType")
    suspend fun deleteLottoWinningById(winningId: Long, lottoType: String)

    @Query("SELECT COALESCE(SUM(amount), 0) FROM lotto_purchase WHERE lotto_type = :lottoType")
    fun observeTotalLottoPurchaseAmount(lottoType: String): Flow<Long>

    @Query("SELECT COALESCE(SUM(amount), 0) FROM lotto_winning WHERE lotto_type = :lottoType")
    fun observeTotalLottoWinningAmount(lottoType: String): Flow<Long>

    @Query(
        """
        WITH purchases AS (
            SELECT CASE
                       WHEN :lottoType = '연금' THEN date(
                           purchase_date,
                           printf(
                               '+%d days',
                               ((4 - CAST(strftime('%w', purchase_date) AS INTEGER) + 6) % 7) + 1
                           )
                       )
                       ELSE date(
                           purchase_date,
                           printf('+%d days', (6 - CAST(strftime('%w', purchase_date) AS INTEGER) + 7) % 7)
                       )
                   END AS period,
                   SUM(amount) AS amount
            FROM lotto_purchase
            WHERE lotto_type = :lottoType
            GROUP BY period
        ),
        winning_dates AS (
            SELECT CASE lotto_type
                       WHEN '연금' THEN date('2020-05-07', printf('+%d days', (round_no - 1) * 7))
                       ELSE date('2002-12-07', printf('+%d days', (round_no - 1) * 7))
                   END AS winning_date,
                   amount
            FROM lotto_winning
            WHERE lotto_type = :lottoType
        ),
        winnings AS (
            SELECT CASE
                       WHEN :lottoType = '연금' THEN winning_date
                       ELSE date(
                           winning_date,
                           printf('+%d days', (6 - CAST(strftime('%w', winning_date) AS INTEGER) + 7) % 7)
                       )
                   END AS period,
                   SUM(amount) AS amount
            FROM winning_dates
            GROUP BY period
        ),
        periods AS (
            SELECT period FROM purchases
            UNION
            SELECT period FROM winnings
        )
        SELECT periods.period AS period,
               COALESCE(purchases.amount, 0) AS purchase_amount,
               COALESCE(winnings.amount, 0) AS winning_amount
        FROM periods
        LEFT JOIN purchases ON purchases.period = periods.period
        LEFT JOIN winnings ON winnings.period = periods.period
        ORDER BY periods.period DESC
        LIMIT :limit
        """,
    )
    fun observeLottoWeeklyStats(lottoType: String, limit: Int): Flow<List<LottoPeriodStatRow>>

    @Query(
        """
        WITH purchases AS (
            SELECT substr(purchase_date, 1, 7) AS period,
                   SUM(amount) AS amount
            FROM lotto_purchase
            WHERE lotto_type = :lottoType
            GROUP BY period
        ),
        winning_dates AS (
            SELECT CASE lotto_type
                       WHEN '연금' THEN date('2020-05-07', printf('+%d days', (round_no - 1) * 7))
                       ELSE date('2002-12-07', printf('+%d days', (round_no - 1) * 7))
                   END AS winning_date,
                   amount
            FROM lotto_winning
            WHERE lotto_type = :lottoType
        ),
        winnings AS (
            SELECT substr(winning_date, 1, 7) AS period,
                   SUM(amount) AS amount
            FROM winning_dates
            GROUP BY period
        ),
        periods AS (
            SELECT period FROM purchases
            UNION
            SELECT period FROM winnings
        )
        SELECT periods.period AS period,
               COALESCE(purchases.amount, 0) AS purchase_amount,
               COALESCE(winnings.amount, 0) AS winning_amount
        FROM periods
        LEFT JOIN purchases ON purchases.period = periods.period
        LEFT JOIN winnings ON winnings.period = periods.period
        ORDER BY periods.period DESC
        LIMIT :limit
        """,
    )
    fun observeLottoMonthlyStats(lottoType: String, limit: Int): Flow<List<LottoPeriodStatRow>>

    @Query(
        """
        WITH purchases AS (
            SELECT substr(purchase_date, 1, 4) AS period,
                   SUM(amount) AS amount
            FROM lotto_purchase
            WHERE lotto_type = :lottoType
            GROUP BY period
        ),
        winning_dates AS (
            SELECT CASE lotto_type
                       WHEN '연금' THEN date('2020-05-07', printf('+%d days', (round_no - 1) * 7))
                       ELSE date('2002-12-07', printf('+%d days', (round_no - 1) * 7))
                   END AS winning_date,
                   amount
            FROM lotto_winning
            WHERE lotto_type = :lottoType
        ),
        winnings AS (
            SELECT substr(winning_date, 1, 4) AS period,
                   SUM(amount) AS amount
            FROM winning_dates
            GROUP BY period
        ),
        periods AS (
            SELECT period FROM purchases
            UNION
            SELECT period FROM winnings
        )
        SELECT periods.period AS period,
               COALESCE(purchases.amount, 0) AS purchase_amount,
               COALESCE(winnings.amount, 0) AS winning_amount
        FROM periods
        LEFT JOIN purchases ON purchases.period = periods.period
        LEFT JOIN winnings ON winnings.period = periods.period
        ORDER BY periods.period DESC
        LIMIT :limit
        """,
    )
    fun observeLottoYearlyStats(lottoType: String, limit: Int): Flow<List<LottoPeriodStatRow>>

    @Query("SELECT * FROM lotto_draw ORDER BY round_no DESC")
    suspend fun getAllLottoDrawsDesc(): List<LottoDrawEntity>

    @Query("""SELECT round_no FROM lotto_draw WHERE :product = 'LOTTO_645' AND round_no >= :first AND round_no < :before
        UNION SELECT round_no FROM pension_lottery_draw WHERE :product = 'PENSION_720' AND round_no >= :first AND round_no < :before
        UNION SELECT round_no FROM lottery_candidate_round_summary WHERE product = :product AND round_no >= :first AND round_no < :before
        ORDER BY round_no DESC LIMIT :limit""")
    suspend fun getCandidatePageRounds(product: String, first: Int, before: Long, limit: Int): List<Int>

    @Query("SELECT MIN(round_no) FROM lottery_candidate_round_summary WHERE product = :product")
    suspend fun getFirstCandidateSummaryRound(product: String): Int?

    @Query("SELECT * FROM lotto_draw WHERE round_no <= :round ORDER BY round_no DESC")
    suspend fun getLottoDrawsThrough(round: Int): List<LottoDrawEntity>

    @Query("SELECT * FROM pension_lottery_draw WHERE round_no <= :round ORDER BY round_no DESC")
    suspend fun getPensionDrawsThrough(round: Int): List<PensionLotteryDrawEntity>

    @Query("SELECT * FROM lottery_candidate_round_summary WHERE product = :product AND round_no IN (:rounds)")
    suspend fun getCandidateSummaries(product: String, rounds: List<Int>): List<LotteryCandidateRoundSummaryEntity>

    @Query("SELECT round_no FROM lottery_candidate_round_summary WHERE product = :product AND instr(summary_json, :policyField) > 0")
    suspend fun getMigratedCandidateRounds(product: String, policyField: String): List<Int>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun saveCandidateSummaries(rows: List<LotteryCandidateRoundSummaryEntity>)

    @Query("SELECT * FROM lotto_draw WHERE round_no = :roundNo LIMIT 1")
    suspend fun getLottoDrawByRoundNo(roundNo: Int): LottoDrawEntity?

    @Query("SELECT MAX(round_no) FROM lotto_draw")
    suspend fun getLatestLottoRoundNo(): Int?

    @Query("SELECT * FROM lotto_draw WHERE round_no IN (:roundNos)")
    suspend fun getLottoDrawsByRoundNos(roundNos: List<Int>): List<LottoDrawEntity>

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertLottoDraws(draws: List<LottoDrawEntity>)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertLottoDraw(draw: LottoDrawEntity)

    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertLottoTicket(ticket: LottoTicketEntity): Long

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertLottoGenerationConfig(config: LottoGenerationConfigEntity): Long

    @Query(
        """
        SELECT * FROM lotto_generation_config
        WHERE generation_version = :generationVersion
          AND config_hash = :configHash
        LIMIT 1
        """,
    )
    suspend fun getLottoGenerationConfig(
        generationVersion: String,
        configHash: String,
    ): LottoGenerationConfigEntity?

    @Query(
        """
        SELECT * FROM lotto_ticket
        WHERE source_label = :sourceLabel
          AND round_no = :roundNo
        ORDER BY created_at DESC, id DESC
        """,
    )
    suspend fun getLottoTicketsBySourceAndRound(sourceLabel: String, roundNo: Int): List<LottoTicketEntity>

    @Query("SELECT * FROM lotto_ticket WHERE round_no = :roundNo ORDER BY created_at DESC, id DESC")
    suspend fun getLottoTicketsByRoundIncludingHidden(roundNo: Int): List<LottoTicketEntity>

    @Query("UPDATE lotto_ticket SET is_hidden = 0 WHERE id IN (:ticketIds) AND source_label = :sourceLabel AND round_no = :roundNo AND is_hidden = 1")
    suspend fun restoreHiddenLottoQrTickets(ticketIds: List<Long>, sourceLabel: String, roundNo: Int): Int

    @Query(
        """
        SELECT * FROM lotto_ticket
        WHERE round_no = :roundNo
          AND (is_purchased = 1 OR is_evaluation_target = 1)
        ORDER BY created_at DESC, id DESC
        """,
    )
    suspend fun getPurchasedLottoTicketsByRound(roundNo: Int): List<LottoTicketEntity>

    @Query("""SELECT DISTINCT round_no AS roundNo, number1, number2, number3, number4, number5, number6,
        CASE WHEN source_label = '${LottoLaboratoryPool.SOURCE_LABEL}' THEN '$LOTTO_LABORATORY_HISTORY_KEY'
             WHEN source_label = '${LottoLaboratoryPool.SECOND_SOURCE_LABEL}' THEN '$LOTTO_SECOND_LABORATORY_HISTORY_KEY'
             WHEN source_label = '${LottoLaboratoryPool.THIRD_SOURCE_LABEL}' THEN '$LOTTO_THIRD_LABORATORY_HISTORY_KEY'
             WHEN source_label LIKE '%분산형%' OR lower(source_label) LIKE '%gemini%' OR source_label LIKE '%제미나이%'
             THEN 'DIVERSIFIED' ELSE 'BALANCED' END AS strategy
        FROM lotto_ticket WHERE is_evaluation_target = 1 AND round_no IN (:rounds)
        AND (source_label IN ('${LottoLaboratoryPool.SOURCE_LABEL}', '${LottoLaboratoryPool.SECOND_SOURCE_LABEL}', '${LottoLaboratoryPool.THIRD_SOURCE_LABEL}') OR source_label LIKE '%균형형%' OR source_label LIKE '%분산형%' OR lower(source_label) LIKE '%gpt%'
             OR lower(source_label) LIKE '%gemini%' OR source_label LIKE '%제미나이%')""")
    suspend fun getSavedLottoRecommendationGames(rounds: List<Int>): List<LottoRecommendationGameRow>

    @Query("UPDATE lotto_ticket SET is_hidden = 1 WHERE id = :ticketId")
    suspend fun deleteLottoTicketById(ticketId: Long)

    @Query("SELECT * FROM lotto_ticket WHERE id = :ticketId LIMIT 1")
    suspend fun getLottoTicketById(ticketId: Long): LottoTicketEntity?

    @Query(
        """
        SELECT * FROM lotto_ticket
        WHERE note = :note
          AND (
              source_label = :sourceLabel
              OR (:sourceLabel = '균형형' AND (
                  source_label LIKE '%균형형%'
                  OR lower(source_label) LIKE '%chatgpt%'
                  OR lower(source_label) LIKE '%gpt%'
              ))
              OR (:sourceLabel = '분산형' AND (
                  source_label LIKE '%분산형%'
                  OR lower(source_label) LIKE '%gemini%'
                  OR source_label LIKE '%제미나이%'
              ))
          )
        """,
    )
    suspend fun getLottoTicketsBySourceAndNote(sourceLabel: String, note: String): List<LottoTicketEntity>

    @Query(
        """
        UPDATE lotto_ticket SET is_hidden = 1
        WHERE note = :note
          AND (
              source_label = :sourceLabel
              OR (:sourceLabel = '균형형' AND (
                  source_label LIKE '%균형형%'
                  OR lower(source_label) LIKE '%chatgpt%'
                  OR lower(source_label) LIKE '%gpt%'
              ))
              OR (:sourceLabel = '분산형' AND (
                  source_label LIKE '%분산형%'
                  OR lower(source_label) LIKE '%gemini%'
                  OR source_label LIKE '%제미나이%'
              ))
          )
        """,
    )
    suspend fun deleteLottoTicketsBySourceAndNoteExact(sourceLabel: String, note: String)

    @Query(
        """
        UPDATE lotto_ticket
        SET is_purchased = 1,
            source_label = :sourceLabel,
            purchase_confirmed_at = :confirmedAt
        WHERE note = :note
          AND is_hidden = 0
          AND (
              source_label = :sourceLabel
              OR (:sourceLabel = '균형형' AND (
                  source_label LIKE '%균형형%'
                  OR lower(source_label) LIKE '%chatgpt%'
                  OR lower(source_label) LIKE '%gpt%'
              ))
              OR (:sourceLabel = '분산형' AND (
                  source_label LIKE '%분산형%'
                  OR lower(source_label) LIKE '%gemini%'
                  OR source_label LIKE '%제미나이%'
              ))
          )
        """,
    )
    suspend fun markLottoTicketsPurchasedBySourceAndNote(
        sourceLabel: String,
        note: String,
        confirmedAt: LocalDateTime,
    ): Int

    @Query(
        """
        UPDATE lotto_ticket SET is_hidden = 1
        WHERE round_no = :roundNo
        """,
    )
    suspend fun deleteLottoTicketsByRound(roundNo: Int)

    @Query(
        """
        SELECT * FROM memo_note
        ORDER BY is_pinned DESC, updated_at DESC, id DESC
        LIMIT :limit
        """,
    )
    fun observeMemoNotes(limit: Int): Flow<List<MemoNoteEntity>>

    @Query(
        """
        SELECT * FROM memo_note
        WHERE title LIKE '%' || :query || '%'
           OR content LIKE '%' || :query || '%'
        ORDER BY is_pinned DESC, updated_at DESC, id DESC
        LIMIT :limit
        """,
    )
    fun observeMemoNotesByQuery(query: String, limit: Int): Flow<List<MemoNoteEntity>>

    @Query("SELECT * FROM memo_note WHERE id = :memoId LIMIT 1")
    suspend fun getMemoNoteById(memoId: Long): MemoNoteEntity?

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertMemoNote(memoNote: MemoNoteEntity): Long

    @Update
    suspend fun updateMemoNote(memoNote: MemoNoteEntity)

    @Query("DELETE FROM memo_note WHERE id = :memoId")
    suspend fun deleteMemoNoteById(memoId: Long)

    @Query("UPDATE memo_note SET is_pinned = :isPinned, updated_at = :updatedAt WHERE id = :memoId")
    suspend fun updateMemoPinned(memoId: Long, isPinned: Boolean, updatedAt: java.time.LocalDateTime)

    @Query(
        """
        SELECT * FROM plant
        ORDER BY next_watering_date ASC, id ASC
        """,
    )
    fun observePlants(): Flow<List<PlantEntity>>

    @Query("SELECT * FROM plant WHERE id = :plantId LIMIT 1")
    suspend fun getPlantById(plantId: Long): PlantEntity?

    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertPlant(plant: PlantEntity): Long

    @Update
    suspend fun updatePlant(plant: PlantEntity)

    @Delete
    suspend fun deletePlant(plant: PlantEntity)

    @Query("SELECT * FROM reminder ORDER BY completed_at IS NOT NULL, remind_at ASC, id ASC")
    fun observeReminders(): Flow<List<ReminderEntity>>

    @Query("SELECT * FROM reminder WHERE id = :reminderId LIMIT 1")
    suspend fun getReminderById(reminderId: Long): ReminderEntity?

    @Query("SELECT * FROM reminder WHERE completed_at IS NULL ORDER BY remind_at ASC, id ASC")
    suspend fun getActiveReminders(): List<ReminderEntity>

    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertReminder(reminder: ReminderEntity): Long

    @Query("UPDATE reminder SET completed_at = :completedAt WHERE id = :reminderId AND completed_at IS NULL")
    suspend fun completeReminder(reminderId: Long, completedAt: LocalDateTime): Int

    @Query("DELETE FROM reminder WHERE id = :reminderId")
    suspend fun deleteReminder(reminderId: Long): Int

    @Query("SELECT * FROM notification_assistant_item ORDER BY received_at DESC, id DESC")
    fun observeNotificationAssistantItems(): Flow<List<NotificationAssistantItemEntity>>

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertNotificationAssistantItem(item: NotificationAssistantItemEntity): Long

    @Query("SELECT * FROM notification_assistant_item WHERE source_key = :sourceKey LIMIT 1")
    suspend fun getNotificationAssistantItemBySourceKey(sourceKey: String): NotificationAssistantItemEntity?

    @Update
    suspend fun updateNotificationAssistantItem(item: NotificationAssistantItemEntity)

    @Query("UPDATE notification_assistant_item SET status = :nextStatus WHERE id = :id AND status = :expectedStatus")
    suspend fun transitionNotificationAssistantItem(id: Long, expectedStatus: String, nextStatus: String): Int

    @Query("DELETE FROM notification_assistant_item WHERE id = :id")
    suspend fun deleteNotificationAssistantItem(id: Long): Int

    @Query("UPDATE notification_assistant_item SET event_at = :eventAt WHERE id = :id AND status IN ('PENDING', 'ACCEPTED')")
    suspend fun updateNotificationAssistantDate(id: Long, eventAt: LocalDateTime): Int

    @Query("SELECT * FROM kis_api_config WHERE environment = :environment LIMIT 1")
    suspend fun getKisApiConfig(environment: String): KisApiConfigEntity?

    @Query("SELECT EXISTS(SELECT 1 FROM kis_api_config WHERE environment = :environment)")
    suspend fun hasKisApiConfig(environment: String): Boolean

    @Query("SELECT access_token_expired_at FROM kis_api_config WHERE environment = :environment LIMIT 1")
    suspend fun getKisAccessTokenExpiredAt(environment: String): LocalDateTime?

    @Query("SELECT access_token_expired_at FROM kis_api_config WHERE environment = :environment LIMIT 1")
    fun observeKisAccessTokenExpiredAt(environment: String): Flow<LocalDateTime?>

    @Query(
        """
        UPDATE kis_api_config
        SET access_token_encrypted = :encryptedAccessToken,
            access_token_expired_at = :accessTokenExpiredAt,
            updated_at = :updatedAt
        WHERE environment = :environment
        """,
    )
    suspend fun updateKisAccessToken(
        environment: String,
        encryptedAccessToken: String,
        accessTokenExpiredAt: LocalDateTime,
        updatedAt: LocalDateTime,
    )

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertKisApiConfig(config: KisApiConfigEntity)

    @Query("SELECT * FROM stock_order ORDER BY order_date DESC, order_time DESC, id DESC")
    fun observeStockOrders(): Flow<List<StockOrderEntity>>

    @Query(
        """
        SELECT * FROM (
            SELECT * FROM stock_asset_snapshot
            ORDER BY snapshot_date DESC
            LIMIT :limit
        )
        ORDER BY snapshot_date ASC
        """,
    )
    fun observeStockAssetSnapshots(limit: Int): Flow<List<StockAssetSnapshotEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertStockAssetSnapshot(snapshot: StockAssetSnapshotEntity)

    @Query("SELECT * FROM stock_order ORDER BY order_date DESC, order_time DESC, id DESC")
    suspend fun getStockOrders(): List<StockOrderEntity>

    @Query("SELECT * FROM stock_order WHERE status IN ('SUBMITTED', 'PARTIALLY_FILLED', 'UNKNOWN') ORDER BY order_date ASC, order_time ASC")
    suspend fun getUnfinishedStockOrders(): List<StockOrderEntity>

    @Query("SELECT * FROM stock_order WHERE order_date = :orderDate AND order_number = :orderNumber LIMIT 1")
    suspend fun getStockOrder(orderDate: LocalDate, orderNumber: String): StockOrderEntity?

    @Query("SELECT * FROM stock_order WHERE id = :orderId LIMIT 1")
    suspend fun getStockOrderById(orderId: Long): StockOrderEntity?

    @Query("SELECT * FROM stock_order WHERE side = 'BUY' AND filled_quantity > 0 ORDER BY order_date DESC, order_time DESC, id DESC")
    suspend fun getFilledStockBuyOrders(): List<StockOrderEntity>

    @Query("SELECT * FROM stock_order WHERE side = 'BUY' AND product_code = :productCode AND remaining_quantity > 0 ORDER BY order_date ASC, order_time ASC, id ASC")
    suspend fun getOpenStockBuyLots(productCode: String): List<StockOrderEntity>

    @Query("SELECT MIN(order_date) FROM stock_order WHERE side = 'BUY' AND product_code = :productCode AND remaining_quantity > 0")
    suspend fun getOldestOpenStockBuyDate(productCode: String): LocalDate?

    @Query("SELECT COUNT(*) FROM stock_order WHERE product_code = :productCode AND side = :side AND status IN ('SUBMITTED', 'PARTIALLY_FILLED', 'UNKNOWN')")
    suspend fun countUnfinishedStockOrders(productCode: String, side: String): Int

    @Query(
        """
        SELECT COALESCE(SUM(
            CASE
                WHEN status = 'REJECTED' THEN 0
                WHEN status = 'CANCELED' THEN
                    filled_quantity * COALESCE(
                        filled_average_price,
                        CASE WHEN requested_unit_price > 0 THEN requested_unit_price ELSE reference_price END
                    )
                ELSE requested_quantity *
                    CASE WHEN requested_unit_price > 0 THEN requested_unit_price ELSE reference_price END
            END
        ), 0)
        FROM stock_order
        WHERE side = 'BUY' AND order_date = :orderDate
        """,
    )
    suspend fun getSubmittedBuyAmount(orderDate: LocalDate): Long

    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertStockOrder(order: StockOrderEntity): Long

    @Update
    suspend fun updateStockOrder(order: StockOrderEntity)

    @Query("SELECT * FROM stock_sell_allocation ORDER BY created_at ASC, id ASC")
    fun observeStockSellAllocations(): Flow<List<StockSellAllocationEntity>>

    @Query("SELECT * FROM stock_sell_allocation ORDER BY created_at ASC, id ASC")
    suspend fun getStockSellAllocations(): List<StockSellAllocationEntity>

    @Query(
        """
        SELECT COUNT(*) FROM stock_sell_allocation
        WHERE sell_order_id = :orderId OR buy_order_id = :orderId
        """,
    )
    suspend fun countStockSellAllocations(orderId: Long): Int

    @Query("SELECT * FROM stock_sell_allocation WHERE id = :allocationId LIMIT 1")
    suspend fun getStockSellAllocationById(allocationId: Long): StockSellAllocationEntity?

    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertStockSellAllocation(allocation: StockSellAllocationEntity): Long

    @Query("DELETE FROM stock_sell_allocation WHERE id = :allocationId")
    suspend fun deleteStockSellAllocationById(allocationId: Long): Int

    @Query("SELECT * FROM stock_exit_rule WHERE review_basis IS NULL ORDER BY product_name ASC, product_code ASC, created_at ASC")
    fun observeStockExitRules(): Flow<List<StockExitRuleEntity>>

    @Query("SELECT * FROM stock_exit_rule WHERE review_basis IS NOT NULL ORDER BY product_name ASC, product_code ASC, created_at ASC")
    fun observeStockReviewAlerts(): Flow<List<StockExitRuleEntity>>

    @Query("""SELECT * FROM stock_exit_rule WHERE review_basis IS NOT NULL AND enabled = 1
        AND last_triggered_at IS NULL AND (review_expires_at IS NULL OR review_expires_at > :now)""")
    suspend fun pendingStockReviewAlerts(now: LocalDateTime): List<StockExitRuleEntity>

    @Query("SELECT * FROM stock_exit_rule WHERE review_basis IS NOT NULL AND id = :id")
    suspend fun getStockReviewAlert(id: Long): StockExitRuleEntity?

    @Insert
    suspend fun insertNamuhAttempt(attempt: com.habittracker.data.local.entity.NamuhOrderAttempt)

    @Query("SELECT * FROM namuh_order_attempt WHERE accountKey = :account AND (day = :day OR resolved = 0)")
    suspend fun getNamuhAttempts(account: String, day: String): List<com.habittracker.data.local.entity.NamuhOrderAttempt>

    @Query("UPDATE namuh_order_attempt SET orderNumber = :number WHERE accountKey = :account AND id = :id AND resolved = 0")
    suspend fun setNamuhOrderNumber(account: String, id: String, number: String): Int

    @Query("UPDATE namuh_order_attempt SET resolved = 1 WHERE accountKey = :account AND id = :id")
    suspend fun resolveNamuhAttempt(account: String, id: String): Int

    @Query("SELECT * FROM stock_exit_rule WHERE review_basis IS NULL AND enabled = 1 ORDER BY product_code ASC, created_at ASC")
    suspend fun getEnabledStockExitRules(): List<StockExitRuleEntity>

    @Query("SELECT * FROM stock_exit_rule WHERE buy_order_id = :buyOrderId LIMIT 1")
    suspend fun getStockExitRuleByBuyOrderId(buyOrderId: Long): StockExitRuleEntity?

    @Query(
        """
        SELECT * FROM stock_exit_rule
        WHERE review_basis IS NULL AND enabled = 1 AND product_code = :productCode
        ORDER BY created_at ASC
        """,
    )
    suspend fun getEnabledStockExitRules(productCode: String): List<StockExitRuleEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertStockExitRule(rule: StockExitRuleEntity): Long

    @Update
    suspend fun updateStockExitRule(rule: StockExitRuleEntity)

    @Query("DELETE FROM stock_exit_rule WHERE id = :ruleId")
    suspend fun deleteStockExitRule(ruleId: Long)

    @Query("SELECT * FROM stock_target_allocation ORDER BY product_name ASC, product_code ASC")
    fun observeStockTargetAllocations(): Flow<List<StockTargetAllocationEntity>>

    @Query("SELECT * FROM stock_target_allocation WHERE enabled = 1 ORDER BY product_code ASC")
    suspend fun getEnabledStockTargetAllocations(): List<StockTargetAllocationEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertStockTargetAllocation(allocation: StockTargetAllocationEntity)

    @Query("DELETE FROM stock_target_allocation WHERE product_code = :productCode")
    suspend fun deleteStockTargetAllocation(productCode: String)

    @Query("SELECT * FROM stock_safety_config WHERE id = 1 LIMIT 1")
    fun observeStockSafetyConfig(): Flow<StockSafetyConfigEntity?>

    @Query("SELECT * FROM stock_safety_config WHERE id = 1 LIMIT 1")
    suspend fun getStockSafetyConfig(): StockSafetyConfigEntity?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertStockSafetyConfig(config: StockSafetyConfigEntity)

    @Query("SELECT * FROM stock_automation_event ORDER BY created_at DESC, id DESC LIMIT :limit")
    fun observeStockAutomationEvents(limit: Int): Flow<List<StockAutomationEventEntity>>

    @Insert
    suspend fun insertStockAutomationEvent(event: StockAutomationEventEntity): Long

    @Query("DELETE FROM stock_automation_event")
    suspend fun deleteAllStockAutomationEvents(): Int

    @Query(
        """
        SELECT * FROM vocabulary_word
        ORDER BY updated_at DESC, id DESC
        LIMIT :limit
        """,
    )
    fun observeVocabularyWords(limit: Int): Flow<List<VocabularyWordEntity>>

    @Query(
        """
        SELECT * FROM vocabulary_word
        WHERE word LIKE '%' || :query || '%'
           OR meaning LIKE '%' || :query || '%'
           OR COALESCE(pronunciation, '') LIKE '%' || :query || '%'
        ORDER BY updated_at DESC, id DESC
        LIMIT :limit
        """,
    )
    fun observeVocabularyWordsByQuery(query: String, limit: Int): Flow<List<VocabularyWordEntity>>

    @Query("SELECT * FROM vocabulary_word ORDER BY updated_at DESC, id DESC")
    suspend fun getAllVocabularyWords(): List<VocabularyWordEntity>

    @Query("SELECT * FROM vocabulary_word WHERE id = :wordId LIMIT 1")
    suspend fun getVocabularyWordById(wordId: Long): VocabularyWordEntity?

    @Query("SELECT COUNT(*) FROM vocabulary_word WHERE word = :word AND meaning = :meaning AND (:excludeId IS NULL OR id != :excludeId)")
    suspend fun countDuplicateVocabulary(word: String, meaning: String, excludeId: Long?): Int

    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertVocabularyWord(word: VocabularyWordEntity): Long

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertVocabularyWords(words: List<VocabularyWordEntity>): List<Long>

    @Update
    suspend fun updateVocabularyWord(word: VocabularyWordEntity)

    @Delete
    suspend fun deleteVocabularyWord(word: VocabularyWordEntity)

    @Query(
        """
        SELECT * FROM task_item_master
        WHERE is_active = 1
        ORDER BY sort_order ASC, name ASC
        """,
    )
    fun observeActiveTaskItems(): Flow<List<TaskItemMasterEntity>>

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertTaskItems(taskItems: List<TaskItemMasterEntity>): List<Long>

    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertTaskItem(taskItem: TaskItemMasterEntity): Long

    @Query("SELECT * FROM task_item_master WHERE id = :taskItemId LIMIT 1")
    suspend fun getTaskItemById(taskItemId: Long): TaskItemMasterEntity?

    @Update
    suspend fun updateTaskItem(taskItem: TaskItemMasterEntity)

    @Query("UPDATE task_item_master SET is_active = 0 WHERE id = :taskItemId")
    suspend fun deactivateTaskItem(taskItemId: Long)

    @Query(
        """
        UPDATE task_item_master
        SET is_active = 0
        WHERE is_active = 1
          AND value_type NOT IN (:allowedValueTypes)
        """,
    )
    suspend fun deactivateTaskItemsByUnsupportedValueTypes(allowedValueTypes: List<String>): Int

    @Query("SELECT COALESCE(MAX(sort_order), 0) FROM task_item_master")
    suspend fun getMaxSortOrder(): Int

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertDailyRecord(record: DailyRecordEntity): Long

    @Query("SELECT * FROM daily_record WHERE record_date = :recordDate LIMIT 1")
    suspend fun getDailyRecordByDate(recordDate: LocalDate): DailyRecordEntity?

    @Update
    suspend fun updateDailyRecord(record: DailyRecordEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertDailyRecordItems(items: List<DailyRecordItemEntity>)

    @Query("DELETE FROM daily_record_item WHERE daily_record_id = :dailyRecordId")
    suspend fun deleteItemsByRecordId(dailyRecordId: Long)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertDiary(diary: DailyDiaryEntity)

    @Query("SELECT * FROM daily_diary WHERE diary_date = :diaryDate LIMIT 1")
    suspend fun getDiaryByDate(diaryDate: LocalDate): DailyDiaryEntity?

    @Query(
        """
        SELECT diary_date AS diary_date,
               title AS title,
               weather AS weather,
               SUBSTR(body, 1, 80) AS preview
        FROM daily_diary
        ORDER BY diary_date DESC
        LIMIT :limit
        """,
    )
    fun observeDiaryList(limit: Int): Flow<List<DiarySearchRow>>

    @Query(
        """
        SELECT diary_date AS diary_date,
               title AS title,
               weather AS weather,
               SUBSTR(body, 1, 80) AS preview
        FROM daily_diary
        WHERE title LIKE '%' || :query || '%'
           OR body LIKE '%' || :query || '%'
        ORDER BY diary_date DESC
        LIMIT :limit
        """,
    )
    fun observeDiaryListByQuery(query: String, limit: Int): Flow<List<DiarySearchRow>>

    @Query(
        """
        SELECT diary_date AS diary_date,
               title AS title,
               weather AS weather
        FROM daily_diary
        WHERE diary_date BETWEEN :startDate AND :endDate
        ORDER BY diary_date ASC
        """,
    )
    fun observeMonthlyDiarySummaries(startDate: LocalDate, endDate: LocalDate): Flow<List<DiarySummaryRow>>

    @Query(
        """
        SELECT diary_date AS diary_date,
               title AS title,
               weather AS weather,
               SUBSTR(body, 1, 80) AS preview
        FROM daily_diary
        WHERE title LIKE '%' || :query || '%'
           OR body LIKE '%' || :query || '%'
        ORDER BY diary_date DESC
        LIMIT :limit
        """,
    )
    suspend fun searchDiaries(query: String, limit: Int): List<DiarySearchRow>

    @Transaction
    @Query(
        """
        SELECT dr.record_date,
               COUNT(dri.id) AS item_count,
               SUM(CASE
                       WHEN dri.checked = 1
                           OR dri.boolean_value = 1
                           OR COALESCE(dri.number_value, 0) > 0
                           OR COALESCE(dri.duration_minutes, 0) > 0
                           OR COALESCE(dri.text_value, '') <> ''
                       THEN 1
                       ELSE 0
                   END) AS completed_count,
               dr.is_holiday AS is_holiday
        FROM daily_record dr
        LEFT JOIN daily_record_item dri ON dri.daily_record_id = dr.id
        WHERE dr.record_date BETWEEN :startDate AND :endDate
        GROUP BY dr.record_date, dr.is_holiday
        ORDER BY dr.record_date ASC
        """,
    )
    fun observeMonthlySummaries(startDate: LocalDate, endDate: LocalDate): Flow<List<RecordSummaryRow>>

    @Transaction
    @Query(
        """
        SELECT dri.id AS item_id,
               dr.id AS record_id,
               tim.id AS task_item_master_id,
               tim.name AS task_name,
               tim.category AS category,
               tim.value_type AS value_type,
               tim.unit AS unit,
               dri.number_value AS number_value,
               dri.boolean_value AS boolean_value,
               dri.text_value AS text_value,
               dri.duration_minutes AS duration_minutes,
               dri.checked AS checked,
               dri.note AS note
        FROM daily_record dr
        JOIN daily_record_item dri ON dri.daily_record_id = dr.id
        JOIN task_item_master tim ON tim.id = dri.task_item_master_id
        WHERE dr.record_date = :recordDate
        ORDER BY tim.sort_order ASC, tim.name ASC
        """,
    )
    fun observeRecordDetails(recordDate: LocalDate): Flow<List<RecordDetailRow>>

    suspend fun getRecordDetails(recordDate: LocalDate): List<RecordDetailRow> = observeRecordDetails(recordDate).first()

    @Transaction
    @Query(
        """
        SELECT tim.id AS task_item_master_id,
               tim.name AS task_name,
               tim.value_type AS value_type,
               tim.unit AS unit,
               SUM(dri.number_value) AS total_number,
               SUM(dri.duration_minutes) AS total_duration,
               SUM(CASE
                       WHEN dri.checked = 1 OR dri.boolean_value = 1 THEN 1
                       WHEN COALESCE(dri.number_value, 0) > 0 OR COALESCE(dri.duration_minutes, 0) > 0 THEN 1
                       ELSE 0
                   END) AS completed_count
        FROM daily_record dr
        JOIN daily_record_item dri ON dri.daily_record_id = dr.id
        JOIN task_item_master tim ON tim.id = dri.task_item_master_id
        WHERE dr.record_date BETWEEN :startDate AND :endDate
        GROUP BY tim.id, tim.name, tim.value_type, tim.unit
        ORDER BY tim.name ASC
        """,
    )
    fun observeMonthlyStats(startDate: LocalDate, endDate: LocalDate): Flow<List<MonthlyStatRow>>

    @Transaction
    @Query(
        """
        SELECT tim.id AS task_item_master_id,
               tim.name AS task_name,
               tim.value_type AS value_type,
               tim.unit AS unit,
               dr.record_date AS record_date,
               SUM(dri.number_value) AS total_number,
               SUM(dri.duration_minutes) AS total_duration,
               SUM(CASE
                       WHEN dri.checked = 1 OR dri.boolean_value = 1 THEN 1
                       WHEN COALESCE(dri.number_value, 0) > 0 OR COALESCE(dri.duration_minutes, 0) > 0 THEN 1
                       ELSE 0
                   END) AS completed_count
        FROM daily_record dr
        JOIN daily_record_item dri ON dri.daily_record_id = dr.id
        JOIN task_item_master tim ON tim.id = dri.task_item_master_id
        WHERE dr.record_date BETWEEN :startDate AND :endDate
        GROUP BY tim.id, tim.name, tim.value_type, tim.unit, dr.record_date
        ORDER BY tim.sort_order ASC, tim.name ASC, dr.record_date ASC
        """,
    )
    fun observeDailyTaskStats(startDate: LocalDate, endDate: LocalDate): Flow<List<DailyTaskStatRow>>
}
