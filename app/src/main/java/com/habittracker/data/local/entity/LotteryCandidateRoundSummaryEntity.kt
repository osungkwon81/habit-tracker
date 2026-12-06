package com.habittracker.data.local.entity

import androidx.room.ColumnInfo
import androidx.room.Entity

@Entity(tableName = "lottery_candidate_round_summary", primaryKeys = ["product", "round_no"])
data class LotteryCandidateRoundSummaryEntity(
    val product: String,
    @ColumnInfo(name = "round_no") val roundNo: Int,
    @ColumnInfo(name = "source_key") val sourceKey: String,
    @ColumnInfo(name = "summary_json") val summaryJson: String,
)
