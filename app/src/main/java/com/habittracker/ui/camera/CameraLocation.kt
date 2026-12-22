package com.habittracker.ui.camera

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationManager
import android.os.Build
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import androidx.core.content.ContextCompat
import androidx.core.location.LocationListenerCompat
import java.time.Instant
import java.time.ZoneOffset
import kotlin.math.PI
import kotlin.math.asin
import kotlin.math.cos
import kotlin.math.sin

internal data class PhotoLocation(val fix: Location?)

// NOAA 태양 위치 근사식. UTC와 동경 기준 경도를 사용해 현지 시간대와 서머타임에 독립적으로 계산한다.
internal fun solarElevation(latitude: Double, longitude: Double, instant: Instant = Instant.now()): Double? {
    if (latitude !in -90.0..90.0 || longitude !in -180.0..180.0) return null
    val utc = instant.atOffset(ZoneOffset.UTC)
    val minutes = utc.toLocalTime().toSecondOfDay() / 60.0
    val yearAngle = 2.0 * PI / utc.toLocalDate().lengthOfYear() * (utc.dayOfYear - 1 + minutes / 1440.0 - 0.5)
    val equationMinutes = 229.18 * (
        0.000075 + 0.001868 * cos(yearAngle) - 0.032077 * sin(yearAngle) -
            0.014615 * cos(2 * yearAngle) - 0.040849 * sin(2 * yearAngle)
        )
    val declination = 0.006918 - 0.399912 * cos(yearAngle) + 0.070257 * sin(yearAngle) -
        0.006758 * cos(2 * yearAngle) + 0.000907 * sin(2 * yearAngle) -
        0.002697 * cos(3 * yearAngle) + 0.00148 * sin(3 * yearAngle)
    val hourAngle = Math.toRadians((minutes + equationMinutes) / 4.0 + longitude - 180.0)
    val lat = Math.toRadians(latitude)
    val vertical = sin(lat) * sin(declination) + cos(lat) * cos(declination) * cos(hourAngle)
    return Math.toDegrees(asin(vertical.coerceIn(-1.0, 1.0)))
}

internal class CameraLocation(private val context: Context) : LocationListenerCompat {
    private val manager = context.getSystemService(LocationManager::class.java)
    @Volatile
    private var isListening = false
    @Volatile
    private var latest: Location? = null

    fun hasPermission(): Boolean = hasFinePermission() ||
        ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) ==
        PackageManager.PERMISSION_GRANTED

    @SuppressLint("MissingPermission")
    fun start() {
        val locationManager = manager ?: return
        if (isListening || !hasPermission()) return
        isListening = true
        val available = locationManager.allProviders
        val providers = if (Build.VERSION.SDK_INT >= 31 && LocationManager.FUSED_PROVIDER in available) {
            listOf(LocationManager.FUSED_PROVIDER)
        } else {
            buildList {
                if (hasFinePermission() && LocationManager.GPS_PROVIDER in available) {
                    add(LocationManager.GPS_PROVIDER)
                }
                if (LocationManager.NETWORK_PROVIDER in available) add(LocationManager.NETWORK_PROVIDER)
            }
        }
        for (provider in providers) {
            try {
                locationManager.getLastKnownLocation(provider)?.let(::onLocationChanged)
                locationManager.requestLocationUpdates(provider, 5_000L, 0f, this, Looper.getMainLooper())
            } catch (error: SecurityException) {
                Log.w("CameraLocation", "촬영 위치 권한이 변경됐어요.", error)
            } catch (error: IllegalArgumentException) {
                Log.w("CameraLocation", "촬영 위치 제공자를 사용할 수 없어요.", error)
            }
        }
    }

    fun stop() {
        if (!isListening) return
        isListening = false
        latest = null
        manager?.removeUpdates(this)
    }

    override fun onLocationChanged(location: Location) {
        if (isListening && location.elapsedRealtimeNanos >= (latest?.elapsedRealtimeNanos ?: 0L)) {
            latest = location
        }
    }

    fun snapshot(): PhotoLocation? {
        if (!hasPermission()) return null
        val fix = latest?.takeIf {
            isListening && manager?.isLocationEnabled == true &&
                SystemClock.elapsedRealtimeNanos() - it.elapsedRealtimeNanos in 0L..15_000_000_000L
        }
        return PhotoLocation(fix?.let { Location(it) })
    }

    private fun hasFinePermission(): Boolean =
        ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED
}
