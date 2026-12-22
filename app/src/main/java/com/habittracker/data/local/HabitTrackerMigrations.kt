package com.habittracker.data.local

import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase
import com.habittracker.data.lotto.PensionLotterySeedData

object HabitTrackerMigrations {
    private val MIGRATION_2_3 = object : Migration(2, 3) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `lotto_draw` (
                    `round_no` INTEGER NOT NULL,
                    `number1` INTEGER NOT NULL,
                    `number2` INTEGER NOT NULL,
                    `number3` INTEGER NOT NULL,
                    `number4` INTEGER NOT NULL,
                    `number5` INTEGER NOT NULL,
                    `number6` INTEGER NOT NULL,
                    `saved_at` TEXT NOT NULL,
                    PRIMARY KEY(`round_no`)
                )
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_3_5 = object : Migration(3, 5) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                ALTER TABLE `daily_record`
                ADD COLUMN `is_holiday` INTEGER NOT NULL DEFAULT 0
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `lotto_ticket` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `source_label` TEXT NOT NULL,
                    `number1` INTEGER NOT NULL,
                    `number2` INTEGER NOT NULL,
                    `number3` INTEGER NOT NULL,
                    `number4` INTEGER NOT NULL,
                    `number5` INTEGER NOT NULL,
                    `number6` INTEGER NOT NULL,
                    `note` TEXT,
                    `created_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE INDEX IF NOT EXISTS `index_lotto_ticket_created_at`
                ON `lotto_ticket` (`created_at`)
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_5_8 = object : Migration(5, 8) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `memo_note` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `title` TEXT NOT NULL,
                    `content` TEXT NOT NULL,
                    `is_locked` INTEGER NOT NULL,
                    `is_pinned` INTEGER NOT NULL DEFAULT 0,
                    `password_hash` TEXT,
                    `created_at` TEXT NOT NULL,
                    `updated_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `vocabulary_word` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `word` TEXT NOT NULL,
                    `meaning` TEXT NOT NULL,
                    `pronunciation` TEXT,
                    `correct_count` INTEGER NOT NULL DEFAULT 0,
                    `wrong_count` INTEGER NOT NULL DEFAULT 0,
                    `exposure_count` INTEGER NOT NULL DEFAULT 0,
                    `flashcard_study_seconds` INTEGER NOT NULL DEFAULT 0,
                    `test_study_seconds` INTEGER NOT NULL DEFAULT 0,
                    `created_at` TEXT NOT NULL,
                    `updated_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS `index_vocabulary_word_word_meaning`
                ON `vocabulary_word` (`word`, `meaning`)
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_8_9 = object : Migration(8, 9) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `lotto_purchase` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `purchase_date` TEXT NOT NULL,
                    `lotto_type` TEXT NOT NULL,
                    `amount` INTEGER NOT NULL,
                    `memo` TEXT,
                    `created_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE INDEX IF NOT EXISTS `index_lotto_purchase_purchase_date`
                ON `lotto_purchase` (`purchase_date`)
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `lotto_winning` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `round_no` INTEGER NOT NULL,
                    `amount` INTEGER NOT NULL,
                    `memo` TEXT,
                    `created_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE INDEX IF NOT EXISTS `index_lotto_winning_round_no`
                ON `lotto_winning` (`round_no`)
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_9_10 = object : Migration(9, 10) {
        override fun migrate(database: SupportSQLiteDatabase) {
            if (!database.hasColumn(tableName = "memo_note", columnName = "is_pinned")) {
                database.execSQL(
                    """
                    ALTER TABLE `memo_note`
                    ADD COLUMN `is_pinned` INTEGER NOT NULL DEFAULT 0
                    """.trimIndent(),
                )
            }
        }
    }

    private val MIGRATION_10_11 = object : Migration(10, 11) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `plant` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `name` TEXT NOT NULL,
                    `image_uri` TEXT,
                    `memo` TEXT,
                    `watering_interval_days` INTEGER NOT NULL,
                    `last_watered_date` TEXT NOT NULL,
                    `next_watering_date` TEXT NOT NULL,
                    `created_at` TEXT NOT NULL,
                    `updated_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE INDEX IF NOT EXISTS `index_plant_next_watering_date`
                ON `plant` (`next_watering_date`)
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_11_12 = object : Migration(11, 12) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                ALTER TABLE `lotto_ticket`
                ADD COLUMN `is_purchased` INTEGER NOT NULL DEFAULT 0
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_12_13 = object : Migration(12, 13) {
        override fun migrate(database: SupportSQLiteDatabase) {
            if (!database.hasColumn(tableName = "lotto_draw", columnName = "bonus_number")) {
                database.execSQL(
                    """
                    ALTER TABLE `lotto_draw`
                    ADD COLUMN `bonus_number` INTEGER
                    """.trimIndent(),
                )
            }
        }
    }

    private val MIGRATION_13_14 = object : Migration(13, 14) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `card_history` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `use_date` TEXT NOT NULL,
                    `amount` INTEGER NOT NULL,
                    `memo` TEXT,
                    `created_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE INDEX IF NOT EXISTS `index_card_history_use_date`
                ON `card_history` (`use_date`)
                """.trimIndent(),
            )
            if (!database.hasColumn(tableName = "lotto_winning", columnName = "source_label")) {
                database.execSQL(
                    """
                    ALTER TABLE `lotto_winning`
                    ADD COLUMN `source_label` TEXT NOT NULL DEFAULT '기타'
                    """.trimIndent(),
                )
            }
        }
    }

    private val MIGRATION_14_15 = object : Migration(14, 15) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `lotto_winning_stat` (
                    `source_label` TEXT NOT NULL,
                    `rank5_count` INTEGER NOT NULL,
                    `rank4_count` INTEGER NOT NULL,
                    `rank3_count` INTEGER NOT NULL,
                    `rank2_count` INTEGER NOT NULL,
                    `rank1_count` INTEGER NOT NULL,
                    `evaluated_ticket_count` INTEGER NOT NULL DEFAULT 0,
                    `style_pass_count` INTEGER NOT NULL DEFAULT 0,
                    `style_score_total` INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY(`source_label`)
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `lotto_winning_stat_round` (
                    `round_no` INTEGER NOT NULL,
                    `source_label` TEXT NOT NULL,
                    `rank5_count` INTEGER NOT NULL,
                    `rank4_count` INTEGER NOT NULL,
                    `rank3_count` INTEGER NOT NULL,
                    `rank2_count` INTEGER NOT NULL,
                    `rank1_count` INTEGER NOT NULL,
                    `evaluated_ticket_count` INTEGER NOT NULL DEFAULT 0,
                    `style_pass_count` INTEGER NOT NULL DEFAULT 0,
                    `style_score_total` INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY(`round_no`, `source_label`)
                )
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_15_16 = object : Migration(15, 16) {
        override fun migrate(database: SupportSQLiteDatabase) {
            if (!database.hasColumn(tableName = "lotto_winning_stat", columnName = "evaluated_ticket_count")) {
                database.execSQL(
                    """
                    ALTER TABLE `lotto_winning_stat`
                    ADD COLUMN `evaluated_ticket_count` INTEGER NOT NULL DEFAULT 0
                    """.trimIndent(),
                )
            }
            if (!database.hasColumn(tableName = "lotto_winning_stat", columnName = "style_pass_count")) {
                database.execSQL(
                    """
                    ALTER TABLE `lotto_winning_stat`
                    ADD COLUMN `style_pass_count` INTEGER NOT NULL DEFAULT 0
                    """.trimIndent(),
                )
            }
            if (!database.hasColumn(tableName = "lotto_winning_stat", columnName = "style_score_total")) {
                database.execSQL(
                    """
                    ALTER TABLE `lotto_winning_stat`
                    ADD COLUMN `style_score_total` INTEGER NOT NULL DEFAULT 0
                    """.trimIndent(),
                )
            }
            if (!database.hasColumn(tableName = "lotto_winning_stat_round", columnName = "evaluated_ticket_count")) {
                database.execSQL(
                    """
                    ALTER TABLE `lotto_winning_stat_round`
                    ADD COLUMN `evaluated_ticket_count` INTEGER NOT NULL DEFAULT 0
                    """.trimIndent(),
                )
            }
            if (!database.hasColumn(tableName = "lotto_winning_stat_round", columnName = "style_pass_count")) {
                database.execSQL(
                    """
                    ALTER TABLE `lotto_winning_stat_round`
                    ADD COLUMN `style_pass_count` INTEGER NOT NULL DEFAULT 0
                    """.trimIndent(),
                )
            }
            if (!database.hasColumn(tableName = "lotto_winning_stat_round", columnName = "style_score_total")) {
                database.execSQL(
                    """
                    ALTER TABLE `lotto_winning_stat_round`
                    ADD COLUMN `style_score_total` INTEGER NOT NULL DEFAULT 0
                    """.trimIndent(),
                )
            }
            database.execSQL("UPDATE `lotto_winning_stat` SET `rank5_count` = 0, `rank4_count` = 0, `rank3_count` = 0, `rank2_count` = 0, `rank1_count` = 0")
        }
    }

    private val MIGRATION_16_17 = object : Migration(16, 17) {
        override fun migrate(database: SupportSQLiteDatabase) {
            if (!database.hasColumn(tableName = "lotto_ticket", columnName = "generation_version")) {
                database.execSQL(
                    """
                    ALTER TABLE `lotto_ticket`
                    ADD COLUMN `generation_version` TEXT NOT NULL DEFAULT 'legacy'
                    """.trimIndent(),
                )
            }
        }
    }

    private val MIGRATION_17_18 = object : Migration(17, 18) {
        override fun migrate(database: SupportSQLiteDatabase) {
            listOf(
                "analysis_score",
                "data_score",
                "pattern_score",
                "distribution_score",
                "avoidance_score",
                "validation_score",
            ).forEach { columnName ->
                if (!database.hasColumn(tableName = "lotto_ticket", columnName = columnName)) {
                    database.execSQL("ALTER TABLE `lotto_ticket` ADD COLUMN `$columnName` REAL")
                }
            }
            if (!database.hasColumn(tableName = "lotto_ticket", columnName = "generation_mode")) {
                database.execSQL("ALTER TABLE `lotto_ticket` ADD COLUMN `generation_mode` TEXT")
            }
            if (!database.hasColumn(tableName = "lotto_ticket", columnName = "recommendation_rank")) {
                database.execSQL("ALTER TABLE `lotto_ticket` ADD COLUMN `recommendation_rank` INTEGER")
            }

            database.execSQL("DROP TABLE IF EXISTS `lotto_winning_stat`")
            database.execSQL("DROP TABLE IF EXISTS `lotto_winning_stat_round`")
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `lotto_winning_stat` (
                    `source_label` TEXT NOT NULL,
                    `generation_version` TEXT NOT NULL,
                    `rank5_count` INTEGER NOT NULL,
                    `rank4_count` INTEGER NOT NULL,
                    `rank3_count` INTEGER NOT NULL,
                    `rank2_count` INTEGER NOT NULL,
                    `rank1_count` INTEGER NOT NULL,
                    `evaluated_ticket_count` INTEGER NOT NULL,
                    `style_pass_count` INTEGER NOT NULL,
                    `style_score_total` INTEGER NOT NULL,
                    `scored_ticket_count` INTEGER NOT NULL,
                    `analysis_score_total` REAL NOT NULL,
                    `match_count_total` INTEGER NOT NULL,
                    PRIMARY KEY(`source_label`, `generation_version`)
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `lotto_winning_stat_round` (
                    `round_no` INTEGER NOT NULL,
                    `source_label` TEXT NOT NULL,
                    `generation_version` TEXT NOT NULL,
                    `rank5_count` INTEGER NOT NULL,
                    `rank4_count` INTEGER NOT NULL,
                    `rank3_count` INTEGER NOT NULL,
                    `rank2_count` INTEGER NOT NULL,
                    `rank1_count` INTEGER NOT NULL,
                    `evaluated_ticket_count` INTEGER NOT NULL,
                    `style_pass_count` INTEGER NOT NULL,
                    `style_score_total` INTEGER NOT NULL,
                    `scored_ticket_count` INTEGER NOT NULL,
                    `analysis_score_total` REAL NOT NULL,
                    `match_count_total` INTEGER NOT NULL,
                    PRIMARY KEY(`round_no`, `source_label`, `generation_version`)
                )
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_18_19 = object : Migration(18, 19) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `kis_api_config` (
                    `environment` TEXT NOT NULL,
                    `app_key_encrypted` TEXT NOT NULL,
                    `app_secret_encrypted` TEXT NOT NULL,
                    `account_number_encrypted` TEXT NOT NULL,
                    `account_product_code_encrypted` TEXT NOT NULL,
                    `hts_id_encrypted` TEXT,
                    `access_token_encrypted` TEXT,
                    `access_token_expired_at` TEXT,
                    `updated_at` TEXT NOT NULL,
                    PRIMARY KEY(`environment`)
                )
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_19_20 = object : Migration(19, 20) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `stock_order` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `order_number` TEXT NOT NULL,
                    `order_date` TEXT NOT NULL,
                    `order_time` TEXT NOT NULL,
                    `side` TEXT NOT NULL,
                    `product_code` TEXT NOT NULL,
                    `product_name` TEXT NOT NULL,
                    `requested_quantity` INTEGER NOT NULL,
                    `requested_unit_price` INTEGER NOT NULL,
                    `reference_price` INTEGER NOT NULL,
                    `order_division_code` TEXT NOT NULL,
                    `exchange_code` TEXT NOT NULL,
                    `source` TEXT NOT NULL,
                    `status` TEXT NOT NULL,
                    `filled_quantity` INTEGER NOT NULL,
                    `applied_filled_quantity` INTEGER NOT NULL,
                    `filled_average_price` INTEGER,
                    `remaining_quantity` INTEGER NOT NULL,
                    `estimated_realized_profit` INTEGER,
                    `message` TEXT,
                    `created_at` TEXT NOT NULL,
                    `updated_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL("CREATE UNIQUE INDEX IF NOT EXISTS `index_stock_order_order_date_order_number` ON `stock_order` (`order_date`, `order_number`)")
            database.execSQL("CREATE INDEX IF NOT EXISTS `index_stock_order_product_code` ON `stock_order` (`product_code`)")
            database.execSQL("CREATE INDEX IF NOT EXISTS `index_stock_order_status` ON `stock_order` (`status`)")
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `stock_exit_rule` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `product_code` TEXT NOT NULL,
                    `product_name` TEXT NOT NULL,
                    `rule_type` TEXT NOT NULL,
                    `trigger_value` REAL NOT NULL,
                    `sell_quantity_percent` REAL NOT NULL,
                    `action_mode` TEXT NOT NULL,
                    `order_division_code` TEXT NOT NULL,
                    `reference_high_price` INTEGER,
                    `enabled` INTEGER NOT NULL,
                    `last_triggered_at` TEXT,
                    `created_at` TEXT NOT NULL,
                    `updated_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL("CREATE INDEX IF NOT EXISTS `index_stock_exit_rule_product_code_enabled` ON `stock_exit_rule` (`product_code`, `enabled`)")
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `stock_target_allocation` (
                    `product_code` TEXT NOT NULL,
                    `product_name` TEXT NOT NULL,
                    `target_percent` REAL NOT NULL,
                    `enabled` INTEGER NOT NULL,
                    `updated_at` TEXT NOT NULL,
                    PRIMARY KEY(`product_code`)
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `stock_safety_config` (
                    `id` INTEGER NOT NULL,
                    `monitoring_enabled` INTEGER NOT NULL,
                    `automatic_order_enabled` INTEGER NOT NULL,
                    `global_order_blocked` INTEGER NOT NULL,
                    `block_reason` TEXT,
                    `crash_guard_enabled` INTEGER NOT NULL,
                    `crash_benchmark_code` TEXT,
                    `crash_threshold_percent` REAL,
                    `monitor_interval_minutes` INTEGER,
                    `max_order_amount` INTEGER,
                    `daily_buy_limit` INTEGER,
                    `updated_at` TEXT NOT NULL,
                    PRIMARY KEY(`id`)
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `stock_automation_event` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `level` TEXT NOT NULL,
                    `event_type` TEXT NOT NULL,
                    `product_code` TEXT,
                    `message` TEXT NOT NULL,
                    `created_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL("CREATE INDEX IF NOT EXISTS `index_stock_automation_event_created_at` ON `stock_automation_event` (`created_at`)")
        }
    }

    private val MIGRATION_20_21 = object : Migration(20, 21) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                ALTER TABLE `lotto_ticket`
                ADD COLUMN `is_evaluation_target` INTEGER NOT NULL DEFAULT 0
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `lotto_generation_config` (
                    `generation_version` TEXT NOT NULL,
                    `config_json` TEXT NOT NULL,
                    `created_at` TEXT NOT NULL,
                    PRIMARY KEY(`generation_version`)
                )
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_21_22 = object : Migration(21, 22) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE `lotto_generation_config_new` (
                    `generation_version` TEXT NOT NULL,
                    `config_json` TEXT NOT NULL,
                    `config_hash` TEXT NOT NULL,
                    `created_at` TEXT NOT NULL,
                    PRIMARY KEY(`generation_version`)
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                INSERT INTO `lotto_generation_config_new` (
                    `generation_version`,
                    `config_json`,
                    `config_hash`,
                    `created_at`
                )
                SELECT `generation_version`, `config_json`, '', `created_at`
                FROM `lotto_generation_config`
                """.trimIndent(),
            )
            database.execSQL("DROP TABLE `lotto_generation_config`")
            database.execSQL("ALTER TABLE `lotto_generation_config_new` RENAME TO `lotto_generation_config`")
        }
    }

    private val MIGRATION_22_23 = object : Migration(22, 23) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                ALTER TABLE `stock_exit_rule`
                ADD COLUMN `trigger_price` INTEGER
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_23_24 = object : Migration(23, 24) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `stock_sell_allocation` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `sell_order_id` INTEGER NOT NULL,
                    `buy_order_id` INTEGER NOT NULL,
                    `quantity` INTEGER NOT NULL,
                    `buy_unit_price` INTEGER NOT NULL,
                    `sell_unit_price` INTEGER NOT NULL,
                    `realized_profit` INTEGER NOT NULL,
                    `created_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL(
                "CREATE INDEX IF NOT EXISTS `index_stock_sell_allocation_sell_order_id` ON `stock_sell_allocation` (`sell_order_id`)",
            )
            database.execSQL(
                "CREATE INDEX IF NOT EXISTS `index_stock_sell_allocation_buy_order_id` ON `stock_sell_allocation` (`buy_order_id`)",
            )
        }
    }

    private val MIGRATION_24_25 = object : Migration(24, 25) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                ALTER TABLE `stock_order`
                ADD COLUMN `intended_buy_order_id` INTEGER
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_25_26 = object : Migration(25, 26) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                ALTER TABLE `lotto_draw`
                ADD COLUMN `data_source` TEXT NOT NULL DEFAULT 'LEGACY'
                """.trimIndent(),
            )
            database.execSQL(
                """
                ALTER TABLE `lotto_ticket`
                ADD COLUMN `round_no` INTEGER
                """.trimIndent(),
            )
            database.execSQL(
                """
                ALTER TABLE `lotto_ticket`
                ADD COLUMN `set_no` INTEGER
                """.trimIndent(),
            )
            database.execSQL(
                """
                ALTER TABLE `lotto_ticket`
                ADD COLUMN `purchase_confirmed_at` TEXT
                """.trimIndent(),
            )
            database.execSQL(
                """
                ALTER TABLE `lotto_ticket`
                ADD COLUMN `generation_config_hash` TEXT
                """.trimIndent(),
            )
            database.execSQL(
                """
                ALTER TABLE `lotto_ticket`
                ADD COLUMN `history_through_round` INTEGER
                """.trimIndent(),
            )
            database.execSQL(
                """
                ALTER TABLE `lotto_ticket`
                ADD COLUMN `generation_seed` INTEGER
                """.trimIndent(),
            )
            database.execSQL(
                """
                ALTER TABLE `lotto_purchase`
                ADD COLUMN `round_no` INTEGER
                """.trimIndent(),
            )
            database.execSQL(
                """
                ALTER TABLE `lotto_winning`
                ADD COLUMN `lotto_type` TEXT NOT NULL DEFAULT '로또'
                """.trimIndent(),
            )
            database.execSQL(
                """
                UPDATE `lotto_ticket`
                SET `round_no` = CAST(
                    substr(`note`, 7, instr(`note`, '|SET:') - 7)
                    AS INTEGER
                )
                WHERE `note` LIKE 'ROUND:%|SET:%'
                  AND instr(`note`, '|SET:') > 7
                """.trimIndent(),
            )
            database.execSQL(
                """
                UPDATE `lotto_ticket`
                SET `set_no` = CAST(
                    substr(`note`, instr(`note`, '|SET:') + 5)
                    AS INTEGER
                )
                WHERE `note` LIKE 'ROUND:%|SET:%'
                  AND substr(`note`, instr(`note`, '|SET:') + 5) <> ''
                  AND substr(`note`, instr(`note`, '|SET:') + 5) NOT GLOB '*[^0-9]*'
                """.trimIndent(),
            )
            database.execSQL(
                """
                UPDATE `lotto_ticket`
                SET `purchase_confirmed_at` = `created_at`
                WHERE `is_purchased` = 1
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE INDEX IF NOT EXISTS `index_lotto_ticket_round_no_source_label`
                ON `lotto_ticket` (`round_no`, `source_label`)
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS `index_lotto_ticket_round_no_source_label_set_no_recommendation_rank`
                ON `lotto_ticket` (`round_no`, `source_label`, `set_no`, `recommendation_rank`)
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE INDEX IF NOT EXISTS `index_lotto_purchase_round_no`
                ON `lotto_purchase` (`round_no`)
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE TABLE `lotto_generation_config_v26` (
                    `generation_version` TEXT NOT NULL,
                    `config_json` TEXT NOT NULL,
                    `config_hash` TEXT NOT NULL,
                    `created_at` TEXT NOT NULL,
                    PRIMARY KEY(`generation_version`, `config_hash`)
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                INSERT INTO `lotto_generation_config_v26` (
                    `generation_version`,
                    `config_json`,
                    `config_hash`,
                    `created_at`
                )
                SELECT
                    `generation_version`,
                    `config_json`,
                    `config_hash`,
                    `created_at`
                FROM `lotto_generation_config`
                """.trimIndent(),
            )
            database.execSQL("DROP TABLE `lotto_generation_config`")
            database.execSQL(
                "ALTER TABLE `lotto_generation_config_v26` RENAME TO `lotto_generation_config`",
            )
        }
    }

    private val MIGRATION_26_27 = object : Migration(26, 27) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                ALTER TABLE `lotto_draw`
                ADD COLUMN `source_reference` TEXT
                """.trimIndent(),
            )
            database.execSQL(
                """
                ALTER TABLE `lotto_draw`
                ADD COLUMN `source_content_hash` TEXT
                """.trimIndent(),
            )
            database.execSQL(
                """
                ALTER TABLE `lotto_ticket`
                ADD COLUMN `feature_schema_version` INTEGER
                """.trimIndent(),
            )
            database.execSQL(
                """
                ALTER TABLE `lotto_ticket`
                ADD COLUMN `feature_snapshot_json` TEXT
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_27_28 = object : Migration(27, 28) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `pension_lottery_draw` (
                    `round_no` INTEGER NOT NULL,
                    `group_no` INTEGER NOT NULL,
                    `winning_number` TEXT NOT NULL,
                    PRIMARY KEY(`round_no`)
                )
                """.trimIndent(),
            )
            PensionLotterySeedData.insertInto(database)
        }
    }

    private val MIGRATION_28_29 = object : Migration(28, 29) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `pension_lottery_generated_number` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `generation_id` TEXT NOT NULL,
                    `generation_type` TEXT NOT NULL,
                    `group_no` INTEGER NOT NULL,
                    `winning_number` TEXT NOT NULL,
                    `digit_scores` TEXT NOT NULL,
                    `total_score` INTEGER NOT NULL,
                    `score_band` TEXT NOT NULL,
                    `duplicate_label` TEXT NOT NULL,
                    `cold_positions` TEXT NOT NULL,
                    `cold_priority_scores` TEXT NOT NULL,
                    `generated_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE INDEX IF NOT EXISTS `index_pension_lottery_generated_number_generation_id`
                ON `pension_lottery_generated_number` (`generation_id`)
                """.trimIndent(),
            )
            database.execSQL(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS `index_pension_lottery_generated_number_generation_id_generation_type`
                ON `pension_lottery_generated_number` (`generation_id`, `generation_type`)
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_29_30 = object : Migration(29, 30) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `stock_asset_snapshot` (
                    `snapshot_date` TEXT NOT NULL,
                    `purchase_amount` INTEGER NOT NULL,
                    `valuation_amount` INTEGER NOT NULL,
                    `evaluation_profit_loss` INTEGER NOT NULL,
                    `realized_profit_loss` INTEGER NOT NULL,
                    `updated_at` TEXT NOT NULL,
                    PRIMARY KEY(`snapshot_date`)
                )
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_30_31 = object : Migration(30, 31) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                ALTER TABLE `lotto_purchase`
                ADD COLUMN `pension_number` TEXT
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_31_32 = object : Migration(31, 32) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                ALTER TABLE `pension_lottery_draw`
                ADD COLUMN `bonus_number` TEXT
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_32_33 = object : Migration(32, 33) {
        override fun migrate(database: SupportSQLiteDatabase) {
            listOf(
                "rank1_prize_amount",
                "rank2_prize_amount",
                "rank3_prize_amount",
                "rank4_prize_amount",
                "rank5_prize_amount",
            ).forEach { column ->
                database.execSQL("ALTER TABLE `lotto_draw` ADD COLUMN `$column` INTEGER")
            }
        }
    }

    private val MIGRATION_33_34 = object : Migration(33, 34) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `saved_at` TEXT")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `target_round_no` INTEGER")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `analysis_through_round` INTEGER")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `generation_version` TEXT NOT NULL DEFAULT 'legacy'")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `generation_config_hash` TEXT")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `input_data_hash` TEXT")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `generation_seed` INTEGER")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `is_control` INTEGER NOT NULL DEFAULT 0")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `is_evaluation_target` INTEGER NOT NULL DEFAULT 0")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `is_hidden` INTEGER NOT NULL DEFAULT 0")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `evaluated_at` TEXT")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `matched_suffix_length` INTEGER")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `position_match_count` INTEGER")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `is_bonus_match` INTEGER")
            database.execSQL("ALTER TABLE `lotto_purchase` ADD COLUMN `source_generation_number_id` INTEGER")
            database.execSQL("ALTER TABLE `pension_lottery_draw` ADD COLUMN `draw_date` TEXT")
            database.execSQL("ALTER TABLE `pension_lottery_draw` ADD COLUMN `source_reference` TEXT")
            database.execSQL("ALTER TABLE `pension_lottery_draw` ADD COLUMN `source_content_hash` TEXT")
            database.execSQL("ALTER TABLE `pension_lottery_draw` ADD COLUMN `collected_at` TEXT")
        }
    }

    private val MIGRATION_34_35 = object : Migration(34, 35) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `notification_assistant_item` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `source_key` TEXT NOT NULL,
                    `source_package` TEXT NOT NULL,
                    `category` TEXT NOT NULL,
                    `title` TEXT NOT NULL,
                    `source_text` TEXT NOT NULL,
                    `event_at` TEXT,
                    `received_at` TEXT NOT NULL,
                    `status` TEXT NOT NULL
                )
                """.trimIndent(),
            )
            database.execSQL(
                "CREATE UNIQUE INDEX IF NOT EXISTS `index_notification_assistant_item_source_key` ON `notification_assistant_item` (`source_key`)",
            )
        }
    }

    private val MIGRATION_35_36 = object : Migration(35, 36) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL("ALTER TABLE `stock_exit_rule` ADD COLUMN `buy_order_id` INTEGER")
            database.execSQL(
                "CREATE UNIQUE INDEX IF NOT EXISTS `index_stock_exit_rule_buy_order_id` ON `stock_exit_rule` (`buy_order_id`)",
            )
        }
    }

    private val MIGRATION_36_37 = object : Migration(36, 37) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL("ALTER TABLE `notification_assistant_item` ADD COLUMN `amount` INTEGER")
            database.execSQL("ALTER TABLE `notification_assistant_item` ADD COLUMN `merchant` TEXT")
            database.execSQL("ALTER TABLE `notification_assistant_item` ADD COLUMN `product_name` TEXT")
            database.execSQL("ALTER TABLE `notification_assistant_item` ADD COLUMN `reference_id` TEXT")
            database.execSQL("ALTER TABLE `notification_assistant_item` ADD COLUMN `delivery_state` TEXT")
        }
    }

    private val MIGRATION_37_38 = object : Migration(37, 38) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL(
                """
                CREATE TABLE IF NOT EXISTS `reminder` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `title` TEXT NOT NULL,
                    `remind_at` TEXT NOT NULL,
                    `repeat_interval_minutes` INTEGER NOT NULL,
                    `completed_at` TEXT,
                    `created_at` TEXT NOT NULL
                )
                """.trimIndent(),
            )
        }
    }

    private val MIGRATION_38_39 = object : Migration(38, 39) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL("ALTER TABLE `lotto_ticket` ADD COLUMN `input_data_hash` TEXT")
            database.execSQL("ALTER TABLE `lotto_ticket` ADD COLUMN `is_hidden` INTEGER NOT NULL DEFAULT 0")
            database.execSQL("ALTER TABLE `pension_lottery_generated_number` ADD COLUMN `generation_config_json` TEXT")
        }
    }

    private val MIGRATION_39_40 = object : Migration(39, 40) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL("""
                CREATE TABLE IF NOT EXISTS `exchange_record` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `currency` TEXT NOT NULL,
                    `won_amount` TEXT NOT NULL,
                    `applied_rate` TEXT NOT NULL
                )
            """.trimIndent())
            database.execSQL("""
                CREATE TABLE IF NOT EXISTS `exchange_rate` (
                    `currency` TEXT NOT NULL,
                    `quoted_at` TEXT NOT NULL,
                    `quote_round` INTEGER NOT NULL,
                    `rate` TEXT NOT NULL,
                    PRIMARY KEY (`currency`, `quoted_at`, `quote_round`)
                )
            """.trimIndent())
        }
    }

    private val MIGRATION_40_41 = object : Migration(40, 41) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL("""
                CREATE TABLE IF NOT EXISTS `exchange_expense` (
                    `id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                    `currency` TEXT NOT NULL,
                    `foreign_amount` TEXT NOT NULL,
                    `description` TEXT NOT NULL
                )
            """.trimIndent())
        }
    }

    private val MIGRATION_41_42 = object : Migration(41, 42) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL("ALTER TABLE `exchange_expense` ADD COLUMN `expense_date` TEXT")
        }
    }

    private val MIGRATION_42_43 = object : Migration(42, 43) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL("ALTER TABLE `exchange_rate` ADD COLUMN `source` TEXT NOT NULL DEFAULT 'SHINHAN'")
        }
    }

    private val MIGRATION_43_44 = object : Migration(43, 44) {
        override fun migrate(database: SupportSQLiteDatabase) {
            database.execSQL("ALTER TABLE `exchange_record` ADD COLUMN `exchange_date` TEXT")
            database.execSQL("ALTER TABLE `exchange_record` ADD COLUMN `exchange_time` TEXT")
            database.execSQL("ALTER TABLE `exchange_expense` ADD COLUMN `expense_time` TEXT")
            database.execSQL("ALTER TABLE `exchange_expense` ADD COLUMN `payment_method` TEXT")
            database.execSQL("ALTER TABLE `exchange_expense` ADD COLUMN `card_won_amount` TEXT")
        }
    }

    private val MIGRATION_44_45 = object : Migration(44, 45) {
        override fun migrate(db: SupportSQLiteDatabase) {
            db.execSQL("CREATE TABLE IF NOT EXISTS household_product (id TEXT NOT NULL PRIMARY KEY, name TEXT NOT NULL, unit TEXT NOT NULL, defaultSize TEXT NOT NULL, defaultCount INTEGER NOT NULL)")
            db.execSQL("CREATE TABLE IF NOT EXISTS household_purchase (id TEXT NOT NULL PRIMARY KEY, productId TEXT NOT NULL, date TEXT NOT NULL, size TEXT NOT NULL, count INTEGER NOT NULL, unit TEXT NOT NULL, amount INTEGER NOT NULL, shop TEXT NOT NULL, note TEXT NOT NULL, FOREIGN KEY(productId) REFERENCES household_product(id) ON UPDATE NO ACTION ON DELETE CASCADE)")
            db.execSQL("CREATE INDEX IF NOT EXISTS index_household_purchase_productId ON household_purchase(productId)")
        }
    }

    private val MIGRATION_45_46 = object : Migration(45, 46) {
        override fun migrate(db: SupportSQLiteDatabase) {
            db.execSQL("ALTER TABLE household_purchase ADD COLUMN recordedOrder INTEGER NOT NULL DEFAULT 0")
            // 과거 기록의 실제 입력 시각은 추정하지 않는다. 기존 행 순서로 동률만 고정한다.
            db.execSQL("UPDATE household_purchase SET recordedOrder = rowid")
        }
    }

    private val MIGRATION_46_47 = object : Migration(46, 47) {
        override fun migrate(db: SupportSQLiteDatabase) {
            db.execSQL("UPDATE household_product SET unit = '개' WHERE unit IN ('ML', 'G', 'M', 'EACH')")
            db.execSQL("UPDATE household_purchase SET unit = '개' WHERE unit IN ('ML', 'G', 'M', 'EACH')")
        }
    }

    // 과거 당첨번호 정정은 이후 회차의 생성 입력 해시에도 영향을 준다.
    private fun createLottoCandidateSummaryTriggers(db: SupportSQLiteDatabase) {
        val sameNumbers = listOf("number1", "number2", "number3", "number4", "number5", "number6", "bonus_number")
            .joinToString(" AND ") { "$it IS NEW.$it" }
        db.execSQL("""CREATE TRIGGER lotto_candidate_draw_insert BEFORE INSERT ON lotto_draw
            WHEN NOT EXISTS (SELECT 1 FROM lotto_draw WHERE round_no = NEW.round_no AND $sameNumbers)
            BEGIN DELETE FROM lotto_candidate_round_summary WHERE round_no >= NEW.round_no; END""")
        db.execSQL("""CREATE TRIGGER lotto_candidate_draw_update AFTER UPDATE OF round_no, number1, number2, number3, number4, number5, number6, bonus_number ON lotto_draw
            BEGIN DELETE FROM lotto_candidate_round_summary WHERE round_no >= MIN(OLD.round_no, NEW.round_no); END""")
        db.execSQL("""CREATE TRIGGER lotto_candidate_draw_delete AFTER DELETE ON lotto_draw
            BEGIN DELETE FROM lotto_candidate_round_summary WHERE round_no >= OLD.round_no; END""")
    }

    private val MIGRATION_47_48 = object : Migration(47, 48) {
        override fun migrate(db: SupportSQLiteDatabase) {
            db.execSQL("""CREATE TABLE lotto_candidate_round_summary (
                round_no INTEGER NOT NULL PRIMARY KEY, source_key TEXT NOT NULL, summary_json TEXT NOT NULL)""")
            createLottoCandidateSummaryTriggers(db)
        }
    }

    fun createLotteryCandidateSummaryTriggers(db: SupportSQLiteDatabase) {
        fun install(drawTable: String, product: String, columns: List<String>) {
            val sameNumbers = columns.joinToString(" AND ") { "$it IS NEW.$it" }
            val changedNumbers = (listOf("round_no") + columns).joinToString(" OR ") { "OLD.$it IS NOT NEW.$it" }
            val invalidate = "DELETE FROM lottery_candidate_round_summary WHERE product = '$product' AND round_no >= "
            db.execSQL("""CREATE TRIGGER ${drawTable}_summary_insert BEFORE INSERT ON $drawTable
                WHEN NOT EXISTS (SELECT 1 FROM $drawTable WHERE round_no = NEW.round_no AND $sameNumbers)
                BEGIN ${invalidate}NEW.round_no; END""")
            db.execSQL("""CREATE TRIGGER ${drawTable}_summary_update AFTER UPDATE ON $drawTable WHEN $changedNumbers
                BEGIN ${invalidate}MIN(OLD.round_no, NEW.round_no); END""")
            db.execSQL("""CREATE TRIGGER ${drawTable}_summary_delete AFTER DELETE ON $drawTable
                BEGIN ${invalidate}OLD.round_no; END""")
        }
        install("lotto_draw", "LOTTO_645", listOf("number1", "number2", "number3", "number4", "number5", "number6", "bonus_number"))
        install("pension_lottery_draw", "PENSION_720", listOf("group_no", "winning_number", "bonus_number"))
    }

    private val MIGRATION_48_49 = object : Migration(48, 49) {
        override fun migrate(db: SupportSQLiteDatabase) {
            db.execSQL("""CREATE TABLE lottery_candidate_round_summary (
                product TEXT NOT NULL, round_no INTEGER NOT NULL, source_key TEXT NOT NULL, summary_json TEXT NOT NULL,
                PRIMARY KEY(product, round_no))""")
            db.execSQL("""INSERT INTO lottery_candidate_round_summary (product, round_no, source_key, summary_json)
                SELECT 'LOTTO_645', round_no, source_key, summary_json FROM lotto_candidate_round_summary""")
            db.execSQL("DROP TRIGGER IF EXISTS lotto_candidate_draw_insert")
            db.execSQL("DROP TRIGGER IF EXISTS lotto_candidate_draw_update")
            db.execSQL("DROP TRIGGER IF EXISTS lotto_candidate_draw_delete")
            db.execSQL("DROP TABLE lotto_candidate_round_summary")
            createLotteryCandidateSummaryTriggers(db)
        }
    }

    private val MIGRATION_49_50 = object : Migration(49, 50) {
        override fun migrate(db: SupportSQLiteDatabase) {
            for (column in listOf("review_basis", "review_broker", "review_account", "review_side", "review_expires_at", "review_memo")) {
                db.execSQL("ALTER TABLE stock_exit_rule ADD COLUMN `$column` TEXT")
            }
            db.execSQL("ALTER TABLE stock_exit_rule ADD COLUMN planned_quantity INTEGER")
            db.execSQL("""CREATE TABLE namuh_order_attempt (id TEXT NOT NULL PRIMARY KEY, accountKey TEXT NOT NULL,
                day TEXT NOT NULL, code TEXT NOT NULL, side TEXT NOT NULL, quantity INTEGER NOT NULL,
                unitPrice INTEGER NOT NULL, orderNumber TEXT, resolved INTEGER NOT NULL)""")
        }
    }

    val all = arrayOf(
        MIGRATION_2_3,
        MIGRATION_3_5,
        MIGRATION_5_8,
        MIGRATION_8_9,
        MIGRATION_9_10,
        MIGRATION_10_11,
        MIGRATION_11_12,
        MIGRATION_12_13,
        MIGRATION_13_14,
        MIGRATION_14_15,
        MIGRATION_15_16,
        MIGRATION_16_17,
        MIGRATION_17_18,
        MIGRATION_18_19,
        MIGRATION_19_20,
        MIGRATION_20_21,
        MIGRATION_21_22,
        MIGRATION_22_23,
        MIGRATION_23_24,
        MIGRATION_24_25,
        MIGRATION_25_26,
        MIGRATION_26_27,
        MIGRATION_27_28,
        MIGRATION_28_29,
        MIGRATION_29_30,
        MIGRATION_30_31,
        MIGRATION_31_32,
        MIGRATION_32_33,
        MIGRATION_33_34,
        MIGRATION_34_35,
        MIGRATION_35_36,
        MIGRATION_36_37,
        MIGRATION_37_38,
        MIGRATION_38_39,
        MIGRATION_39_40,
        MIGRATION_40_41,
        MIGRATION_41_42,
        MIGRATION_42_43,
        MIGRATION_43_44,
        MIGRATION_44_45,
        MIGRATION_45_46,
        MIGRATION_46_47,
        MIGRATION_47_48,
        MIGRATION_48_49,
        MIGRATION_49_50,
    )
}

private fun SupportSQLiteDatabase.hasColumn(tableName: String, columnName: String): Boolean =
    query("PRAGMA table_info(`$tableName`)").use { cursor ->
        val nameIndex = cursor.getColumnIndex("name")
        while (cursor.moveToNext()) {
            if (nameIndex >= 0 && cursor.getString(nameIndex) == columnName) {
                return@use true
            }
        }
        false
    }
