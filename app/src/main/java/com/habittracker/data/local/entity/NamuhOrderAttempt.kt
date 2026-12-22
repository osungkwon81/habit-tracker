package com.habittracker.data.local.entity

import androidx.room.Entity
import androidx.room.PrimaryKey

/** 전송 직전에 보존해 응답 유실이나 프로세스 종료 후 같은 주문을 다시 보내지 않는다. */
@Entity(tableName = "namuh_order_attempt")
data class NamuhOrderAttempt(
    @PrimaryKey val id: String,
    val accountKey: String,
    val day: String,
    val code: String,
    val side: String,
    val quantity: Long,
    val unitPrice: Long,
    val orderNumber: String? = null,
    val resolved: Boolean = false,
)
