package com.habittracker.data.stock.ip

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import java.io.File

internal enum class PublicIpTransport { WIFI, MOBILE, OTHER }

internal data class PublicIpReading(
    val address: String,
    val transport: PublicIpTransport,
    val confirmedAt: Long,
)

internal data class PublicIpPeriod(
    val id: Long,
    val latest: PublicIpReading,
    val firstConfirmedAt: Long,
)

internal class PublicIpHistoryStore(context: Context) : SQLiteOpenHelper(
    context,
    File(context.noBackupFilesDir, "namuh-ip-history.db").absolutePath,
    null,
    1,
) {
    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL(
            """CREATE TABLE ip_period (
                id INTEGER PRIMARY KEY,
                address TEXT NOT NULL,
                transport TEXT NOT NULL,
                first_confirmed_at INTEGER NOT NULL,
                last_confirmed_at INTEGER NOT NULL
            )""".trimIndent(),
        )
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
        error("지원하지 않는 공인 IP 이력 DB 버전 변경 ($oldVersion → $newVersion)")
    }

    fun readPeriods(): List<PublicIpPeriod> = readableDatabase.query(
        "ip_period",
        arrayOf("id", "address", "transport", "first_confirmed_at", "last_confirmed_at"),
        null, null, null, null, "id DESC",
    ).use { cursor ->
        buildList {
            while (cursor.moveToNext()) {
                add(PublicIpPeriod(
                    id = cursor.getLong(0),
                    latest = PublicIpReading(
                        address = cursor.getString(1),
                        transport = PublicIpTransport.valueOf(cursor.getString(2)),
                        confirmedAt = cursor.getLong(4),
                    ),
                    firstConfirmedAt = cursor.getLong(3),
                ))
            }
        }
    }

    fun record(previous: PublicIpPeriod?, reading: PublicIpReading): PublicIpPeriod {
        val db = writableDatabase
        val values = ContentValues().apply { put("transport", reading.transport.name) }
        if (previous != null && previous.latest.address == reading.address) {
            val latest = reading.copy(confirmedAt = maxOf(previous.latest.confirmedAt, reading.confirmedAt))
            if (latest == previous.latest) return previous
            values.put("last_confirmed_at", latest.confirmedAt)
            check(db.update("ip_period", values, "id = ?", arrayOf(previous.id.toString())) == 1) {
                "마지막 공인 IP 이력 행을 갱신하지 못했습니다. id=${previous.id}"
            }
            return previous.copy(latest = latest)
        }
        values.put("address", reading.address)
        values.put("first_confirmed_at", reading.confirmedAt)
        values.put("last_confirmed_at", reading.confirmedAt)
        val id = db.insertOrThrow("ip_period", null, values)
        return PublicIpPeriod(id, reading, reading.confirmedAt)
    }
}
