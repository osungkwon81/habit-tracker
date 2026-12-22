package com.habittracker.data.local

import android.content.Context
import androidx.room.Database
import androidx.room.Room
import androidx.room.RoomDatabase
import androidx.room.TypeConverters
import androidx.sqlite.db.SupportSQLiteDatabase
import com.habittracker.data.local.entity.ExchangeRateEntity
import com.habittracker.data.local.entity.ExchangeRecordEntity
import com.habittracker.data.local.entity.ExchangeExpenseEntity
import com.habittracker.data.lotto.PensionLotterySeedData
import com.habittracker.data.local.entity.DailyDiaryEntity
import com.habittracker.data.local.entity.DailyRecordEntity
import com.habittracker.data.local.entity.DailyRecordItemAttachmentEntity
import com.habittracker.data.local.entity.DailyRecordItemEntity
import com.habittracker.data.local.entity.CardHistoryEntity
import com.habittracker.data.local.entity.LottoDrawEntity
import com.habittracker.data.local.entity.LottoGenerationConfigEntity
import com.habittracker.data.local.entity.LottoPurchaseEntity
import com.habittracker.data.local.entity.LottoTicketEntity
import com.habittracker.data.local.entity.LottoWinningEntity
import com.habittracker.data.local.entity.LottoWinningStatEntity
import com.habittracker.data.local.entity.LottoWinningStatRoundEntity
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
import com.habittracker.data.local.entity.TaskItemAttachmentEntity
import com.habittracker.data.local.entity.TaskItemMasterEntity
import com.habittracker.data.local.entity.VocabularyWordEntity

/** Entity, DAO, 타입 변환기와 스키마 버전을 Room에 등록하는 데이터베이스 진입점이다. */
@Database(
    entities = [
        com.habittracker.data.local.entity.HouseholdProduct::class,
        com.habittracker.data.local.entity.HouseholdPurchase::class,
        TaskItemMasterEntity::class,
        DailyRecordEntity::class,
        DailyRecordItemEntity::class,
        TaskItemAttachmentEntity::class,
        DailyRecordItemAttachmentEntity::class,
        DailyDiaryEntity::class,
        LottoDrawEntity::class,
        com.habittracker.data.local.entity.LotteryCandidateRoundSummaryEntity::class,
        LottoGenerationConfigEntity::class,
        LottoTicketEntity::class,
        LottoPurchaseEntity::class,
        LottoWinningEntity::class,
        LottoWinningStatEntity::class,
        LottoWinningStatRoundEntity::class,
        CardHistoryEntity::class,
        MemoNoteEntity::class,
        VocabularyWordEntity::class,
        PlantEntity::class,
        NotificationAssistantItemEntity::class,
        KisApiConfigEntity::class,
        StockOrderEntity::class,
        StockExitRuleEntity::class,
        com.habittracker.data.local.entity.NamuhOrderAttempt::class,
        StockTargetAllocationEntity::class,
        StockSafetyConfigEntity::class,
        StockSellAllocationEntity::class,
        StockAutomationEventEntity::class,
        StockAssetSnapshotEntity::class,
        PensionLotteryDrawEntity::class,
        PensionLotteryGeneratedNumberEntity::class,
        ReminderEntity::class,
        ExchangeRecordEntity::class,
        ExchangeRateEntity::class,
        ExchangeExpenseEntity::class,
    ],
    version = 50,
    exportSchema = true,
)
@TypeConverters(Converters::class)
abstract class HabitTrackerDatabase : RoomDatabase() {
    abstract fun habitDao(): HabitDao
    abstract fun householdPriceDao(): com.habittracker.data.local.entity.HouseholdPriceDao

    companion object {
        const val DB_NAME = "habit-tracker.db"
        const val DB_VERSION = 50

        // builder와 create를 나누면 암호화/복구 계층이 필요에 따라 빌더 설정을 재사용할 수 있다.
        fun builder(context: Context) =
            Room.databaseBuilder(
                context.applicationContext,
                HabitTrackerDatabase::class.java,
                DB_NAME,
            ).addMigrations(*HabitTrackerMigrations.all)
                .addCallback(
                    object : RoomDatabase.Callback() {
                        override fun onCreate(db: SupportSQLiteDatabase) {
                            HabitTrackerMigrations.createLotteryCandidateSummaryTriggers(db)
                            PensionLotterySeedData.insertInto(db)
                        }
                    },
                )

        fun create(context: Context): HabitTrackerDatabase =
            builder(context).build()
    }
}
