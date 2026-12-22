package com.habittracker.data.local.entity

import androidx.room.ColumnInfo
import androidx.room.Entity
import androidx.room.Index
import androidx.room.PrimaryKey
import java.time.LocalDateTime

@Entity(
    tableName = "stock_exit_rule",
    indices = [
        Index(value = ["product_code", "enabled"]),
        Index(value = ["buy_order_id"], unique = true),
    ],
)
data class StockExitRuleEntity(
    @PrimaryKey(autoGenerate = true)
    val id: Long = 0,
    @ColumnInfo(name = "product_code")
    val productCode: String,
    @ColumnInfo(name = "product_name")
    val productName: String,
    @ColumnInfo(name = "buy_order_id")
    val buyOrderId: Long? = null,
    @ColumnInfo(name = "rule_type")
    val ruleType: String,
    @ColumnInfo(name = "trigger_value")
    val triggerValue: Double,
    @ColumnInfo(name = "trigger_price")
    val triggerPrice: Long? = null,
    @ColumnInfo(name = "sell_quantity_percent")
    val sellQuantityPercent: Double,
    @ColumnInfo(name = "action_mode")
    val actionMode: String,
    @ColumnInfo(name = "order_division_code")
    val orderDivisionCode: String,
    @ColumnInfo(name = "reference_high_price")
    val referenceHighPrice: Long? = null,
    val enabled: Boolean = true,
    @ColumnInfo(name = "last_triggered_at")
    val lastTriggeredAt: LocalDateTime? = null,
    @ColumnInfo(name = "created_at")
    val createdAt: LocalDateTime = LocalDateTime.now(),
    @ColumnInfo(name = "updated_at")
    val updatedAt: LocalDateTime = LocalDateTime.now(),
    @ColumnInfo(name = "review_basis")
    val reviewBasis: com.habittracker.data.stock.StockReviewBasis? = null,
    @ColumnInfo(name = "review_broker")
    val reviewBroker: com.habittracker.data.stock.StockBroker? = null,
    @ColumnInfo(name = "review_account")
    val reviewAccount: String? = null,
    @ColumnInfo(name = "review_side")
    val reviewSide: com.habittracker.data.stock.KisOrderSide? = null,
    @ColumnInfo(name = "planned_quantity")
    val plannedQuantity: Long? = null,
    @ColumnInfo(name = "review_expires_at")
    val reviewExpiresAt: LocalDateTime? = null,
    @ColumnInfo(name = "review_memo")
    val reviewMemo: String? = null,
)
